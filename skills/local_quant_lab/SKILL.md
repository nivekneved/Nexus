# Skill 6: `local_quant_lab` — In-House Market & Stock Research Engine (Strictly Non-Custodial)

Private, local quantitative stock/ETF/macro research on Windows 11 using `yfinance`, `pandas`, and `ta` — with mandatory capital preservation guardrails.

> **STRICT GUARDRAIL:** Analytical decision-support ONLY. Never executes live orders automatically. Every strategy requires paper-trading validation and obeys the 1%–2% max risk per trade rule.

## Tools
1. `screen_market(tickers="SPY,QQQ,NVDA,MSFT,GLD", period="6mo")` — Downloads real market data via `yfinance`, computes SMA20/SMA50, RSI(14), ATR(14), and momentum score locally.
2. `backtest_sma_crossover(ticker="SPY", fast_window=20, slow_window=50, period="2y", slippage_bps=5.0)` — Runs a deterministic historical backtest reporting CAGR, Sharpe ratio, max drawdown, win rate, and trade count (net of slippage).
3. `calculate_position_size(account_equity_usd, entry_price, stop_loss_price, risk_pct=1.0, paper_validated=False)` — Enforces max 2.0% risk per trade, calculates exact share count, R-multiples, and blocks live deployment if `paper_validated` is False.
