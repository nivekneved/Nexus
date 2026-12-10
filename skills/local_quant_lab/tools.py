"""Skill 6: local_quant_lab — Non-Custodial Local Market Screener, Backtester & Hard Risk Guardrail."""

from __future__ import annotations

import math
from typing import Any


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
    for sym in symbols:
        df = yf.download(sym, period=period, progress=False, auto_adjust=True)
        if df is None or df.empty or len(df) < 50:
            results.append({"ticker": sym, "error": "Insufficient data"})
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


TOOLS = {
    "screen_market": screen_market,
    "backtest_sma_crossover": backtest_sma_crossover,
    "calculate_position_size": calculate_position_size,
}
