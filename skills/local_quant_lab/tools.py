"""Skill 6: local_quant_lab — Non-Custodial Local Market Screener, Backtester & Hard Risk Guardrail."""

from __future__ import annotations

import hashlib
import hmac
import math
import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode


def calculate_position_size(
    account_equity_usd: float,
    entry_price: float,
    stop_loss_price: float,
    risk_pct: float = 1.0,
    paper_validated: bool = False,
) -> dict[str, Any]:
    """Hard Risk & Position-Sizing Guardrail: enforces max 2% portfolio risk per trade and mandatory paper validation."""
    equity = float(account_equity_usd)
    entry = float(entry_price)
    stop = float(stop_loss_price)
    rpct = float(risk_pct)

    if equity <= 0 or entry <= 0 or stop <= 0:
        raise ValueError("Equity, entry_price, and stop_loss_price must all be positive.")
    if abs(entry - stop) < 1e-6:
        raise ValueError("entry_price and stop_loss_price cannot be equal.")

    capped = rpct > 2.0
    effective_risk_pct = min(rpct, 2.0)
    max_dollar_risk = round(equity * (effective_risk_pct / 100.0), 2)
    risk_per_share = abs(entry - stop)
    direction = "LONG" if entry > stop else "SHORT"
    shares = int(math.floor(max_dollar_risk / risk_per_share))
    position_value = round(shares * entry, 2)
    target_2r = round(entry + (2.0 * risk_per_share if direction == "LONG" else -2.0 * risk_per_share), 4)
    target_3r = round(entry + (3.0 * risk_per_share if direction == "LONG" else -3.0 * risk_per_share), 4)

    warnings: list[str] = []
    if capped:
        warnings.append(f"Requested risk {rpct}% exceeded hard guardrail (2.0% max) — automatically clamped to 2.0%.")
    if not paper_validated:
        warnings.append("PAPER-TRADING GATE ACTIVE: Strategy has not completed mandatory paper-trading validation. DO NOT deploy real capital yet.")

    return {
        "mode": "NON_CUSTODIAL_ANALYTICS_ONLY",
        "direction": direction,
        "account_equity_usd": equity,
        "effective_risk_pct": effective_risk_pct,
        "max_dollar_risk_usd": max_dollar_risk,
        "entry_price": entry,
        "stop_loss_price": stop,
        "risk_per_share": round(risk_per_share, 4),
        "recommended_shares": shares,
        "position_value_usd": position_value,
        "portfolio_allocation_pct": round((position_value / equity) * 100.0, 2),
        "targets": {"2R": target_2r, "3R": target_3r},
        "live_capital_approved": bool(paper_validated and not capped and shares > 0),
        "warnings": warnings,
    }


def screen_market(tickers: str = "SPY,QQQ,NVDA,MSFT,GLD", period: str = "6mo") -> dict[str, Any]:
    """Screen equities/ETFs locally via yfinance + pandas + ta (SMA20/50, RSI14, ATR14)."""
    import pandas as pd
    import ta
    import yfinance as yf

    symbols = [s.strip().upper() for s in tickers.split(",") if s.strip()]
    results: list[dict[str, Any]] = []

    # Simple offline fallback cache for market data
    cache_dir = Path(__file__).parent / "cache"
    cache_dir.mkdir(exist_ok=True)

    for sym in symbols:
        cache_file = cache_dir / f"{sym}_{period}.pkl"
        try:
            df = yf.download(sym, period=period, progress=False, auto_adjust=True)
            if df is not None and not df.empty:
                df.to_pickle(cache_file)
        except Exception:
            if cache_file.exists():
                df = pd.read_pickle(cache_file)
            else:
                df = None

        if df is None or df.empty or len(df) < 50:
            results.append({"ticker": sym, "error": "Insufficient data (network down and no cache)"})
            continue
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        close = df["Close"].squeeze()
        high = df["High"].squeeze()
        low = df["Low"].squeeze()

        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1]
        rsi14 = ta.momentum.RSIIndicator(close, window=14).rsi().iloc[-1]
        atr14 = ta.volatility.AverageTrueRange(high, low, close, window=14).average_true_range().iloc[-1]
        last = float(close.iloc[-1])
        trend = "BULLISH" if (last > sma20 and sma20 > sma50) else ("BEARISH" if last < sma50 else "NEUTRAL")
        results.append({
            "ticker": sym,
            "last_close": round(last, 2),
            "sma20": round(float(sma20), 2),
            "sma50": round(float(sma50), 2),
            "rsi14": round(float(rsi14), 2),
            "atr14": round(float(atr14), 2),
            "trend": trend,
            "suggested_stop_2atr": round(last - 2.0 * float(atr14), 2),
        })
    return {"mode": "NON_CUSTODIAL_LOCAL_SCREENER", "period": period, "results": results}


def backtest_sma_crossover(
    ticker: str = "SPY",
    fast_window: int = 20,
    slow_window: int = 50,
    period: str = "2y",
    slippage_bps: float = 5.0,
) -> dict[str, Any]:
    """Backtest a long-only SMA crossover strategy locally and report Sharpe, Max Drawdown, Win Rate, and Slippage."""
    import numpy as np
    import pandas as pd
    import yfinance as yf

    df = yf.download(ticker.upper(), period=period, progress=False, auto_adjust=True)
    if df is None or df.empty or len(df) <= slow_window + 5:
        raise ValueError(f"Insufficient historical data for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    close = df["Close"].squeeze().astype(float)
    fast = close.rolling(int(fast_window)).mean()
    slow = close.rolling(int(slow_window)).mean()
    signal = (fast > slow).astype(int)
    pos = signal.shift(1).fillna(0)
    trades = pos.diff().abs().fillna(0)

    daily_ret = close.pct_change().fillna(0.0)
    slip = (float(slippage_bps) / 10000.0) * trades
    strat_ret = pos * daily_ret - slip

    equity_curve = (1.0 + strat_ret).cumprod()
    bh_curve = (1.0 + daily_ret).cumprod()
    peak = equity_curve.cummax()
    drawdown = (equity_curve / peak) - 1.0
    max_dd_pct = round(float(drawdown.min()) * 100.0, 2)

    std = float(strat_ret.std())
    sharpe = round((float(strat_ret.mean()) / std) * math.sqrt(252), 2) if std > 1e-9 else 0.0
    active_days = strat_ret[pos > 0]
    win_rate_pct = round(float((active_days > 0).mean()) * 100.0, 2) if len(active_days) else 0.0

    return {
        "mode": "NON_CUSTODIAL_BACKTEST_ONLY",
        "ticker": ticker.upper(),
        "fast_window": int(fast_window),
        "slow_window": int(slow_window),
        "period": period,
        "slippage_bps": float(slippage_bps),
        "strategy_total_return_pct": round((float(equity_curve.iloc[-1]) - 1.0) * 100.0, 2),
        "buy_and_hold_return_pct": round((float(bh_curve.iloc[-1]) - 1.0) * 100.0, 2),
        "sharpe_ratio": sharpe,
        "max_drawdown_pct": max_dd_pct,
        "active_day_win_rate_pct": win_rate_pct,
        "signal_flips": int(trades.sum()),
        "next_step": "Validate on paper trading for >= 20 trades before allocating any real capital.",
    }


def _sign_binance_query(params: dict[str, Any], secret: str) -> str:
    """Create HMAC-SHA256 signed query string for strictly READ-ONLY Binance GET endpoints."""
    qs = urlencode(params)
    sig = hmac.new(secret.encode("utf-8"), qs.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{qs}&signature={sig}"


def get_binance_portfolio(usd_to_mur: float = 46.0) -> dict[str, Any]:
    """Strictly READ-ONLY Binance Spot Portfolio Tracker (GET /api/v3/account + public prices + openOrders). Zero trade/withdrawal endpoints."""
    import httpx

    api_key = (os.getenv("BINANCE_API_KEY") or "").strip()
    api_secret = (os.getenv("BINANCE_API_SECRET") or "").strip()
    base_url = (os.getenv("BINANCE_BASE_URL") or "https://api.binance.com").rstrip("/")

    if not api_key or not api_secret:
        return {
            "ok": False,
            "configured": False,
            "mode": "READ_ONLY_NON_CUSTODIAL",
            "message": "Binance Read-Only API keys not configured yet. Add BINANCE_API_KEY and BINANCE_API_SECRET (with ONLY 'Enable Reading' checked) to aiDeven/.env.",
            "holdings": [],
            "total_usdt": 0.0,
            "total_mur": 0.0,
        }

    headers = {"X-MBX-APIKEY": api_key}
    ts = int(time.time() * 1000)
    acct_qs = _sign_binance_query({"timestamp": ts, "recvWindow": 10000}, api_secret)

    try:
        with httpx.Client(timeout=15.0) as client:
            r_acct = client.get(f"{base_url}/api/v3/account?{acct_qs}", headers=headers)
            if r_acct.status_code != 200:
                return {
                    "ok": False,
                    "configured": True,
                    "mode": "READ_ONLY_NON_CUSTODIAL",
                    "error": f"Binance HTTP {r_acct.status_code}: {r_acct.text[:220]}",
                }
            acct = r_acct.json()

            # Public 24h prices (no auth needed)
            r_px = client.get(f"{base_url}/api/v3/ticker/24hr")
            px_map: dict[str, tuple[float, float]] = {}
            if r_px.status_code == 200:
                for row in r_px.json():
                    sym = str(row.get("symbol") or "")
                    try:
                        px_map[sym] = (float(row.get("lastPrice") or 0.0), float(row.get("priceChangePercent") or 0.0))
                    except ValueError:
                        continue

            # Open Spot Orders (strictly GET)
            ord_qs = _sign_binance_query({"timestamp": int(time.time() * 1000), "recvWindow": 10000}, api_secret)
            r_ord = client.get(f"{base_url}/api/v3/openOrders?{ord_qs}", headers=headers)
            open_orders = r_ord.json() if r_ord.status_code == 200 and isinstance(r_ord.json(), list) else []
    except Exception as exc:
        return {"ok": False, "configured": True, "mode": "READ_ONLY_NON_CUSTODIAL", "error": str(exc)}

    stables = {"USDT", "USDC", "FDUSD", "BUSD", "TUSD", "DAI", "USD"}
    holdings: list[dict[str, Any]] = []
    total_usdt = 0.0

    for bal in acct.get("balances", []):
        asset = str(bal.get("asset") or "").upper()
        free = float(bal.get("free") or 0.0)
        locked = float(bal.get("locked") or 0.0)
        qty = free + locked
        if qty <= 0:
            continue
        if asset in stables:
            price, chg = 1.0, 0.0
        elif f"{asset}USDT" in px_map:
            price, chg = px_map[f"{asset}USDT"]
        elif f"{asset}USDC" in px_map:
            price, chg = px_map[f"{asset}USDC"]
        elif f"{asset}BTC" in px_map and "BTCUSDT" in px_map:
            btc_p, chg = px_map[f"{asset}BTC"]
            price = btc_p * px_map["BTCUSDT"][0]
        else:
            price, chg = 0.0, 0.0

        val_usdt = qty * price
        if val_usdt < 0.01 and qty < 1e-6:
            continue
        total_usdt += val_usdt
        holdings.append(
            {
                "asset": asset,
                "free": round(free, 8),
                "locked": round(locked, 8),
                "total": round(qty, 8),
                "price_usdt": round(price, 6),
                "change_24h_pct": round(chg, 2),
                "value_usdt": round(val_usdt, 2),
            }
        )

    holdings.sort(key=lambda x: x["value_usdt"], reverse=True)
    for h in holdings:
        h["allocation_pct"] = round((h["value_usdt"] / total_usdt) * 100.0, 2) if total_usdt > 0 else 0.0

    return {
        "ok": True,
        "configured": True,
        "mode": "READ_ONLY_NON_CUSTODIAL",
        "can_trade_flag": bool(acct.get("canTrade", False)),
        "can_withdraw_flag": bool(acct.get("canWithdraw", False)),
        "security_warning": (
            "WARNING: Trading or Withdrawal permission is enabled on this Binance API key. Please disable both in Binance API Management and keep ONLY 'Enable Reading' checked."
            if (acct.get("canTrade") or acct.get("canWithdraw"))
            else "SAFE: Read-Only API permissions verified."
        ),
        "total_usdt": round(total_usdt, 2),
        "total_mur": round(total_usdt * float(usd_to_mur), 2),
        "assets_count": len(holdings),
        "holdings": holdings[:25],
        "open_orders_count": len(open_orders),
        "open_orders": [
            {
                "symbol": o.get("symbol"),
                "side": o.get("side"),
                "type": o.get("type"),
                "price": o.get("price"),
                "origQty": o.get("origQty"),
                "status": o.get("status"),
            }
            for o in open_orders[:15]
        ],
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S MUT"),
    }


TOOLS = {
    "screen_market": screen_market,
    "backtest_sma_crossover": backtest_sma_crossover,
    "calculate_position_size": calculate_position_size,
    "get_binance_portfolio": get_binance_portfolio,
}
