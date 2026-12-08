# NexusForex Multi-Agent Quantitative Trading Engine

Modular quantitative research and execution architecture combining multi-horizon forecasting concepts, FinGPT/FinRobot/Technical analyst debate loops, VaR (95%) & Kelly Criterion risk sizing, and MetaTrader 5 / exchange routing.

## Modules
- `tsfm_ensemble/`: Chronos, TimesFM, Lag-Llama, Moirai, Kronos, and UniTS ensemble adapters
- `llm_agents/` & `consensus/`: Bull vs. Bear adversarial debate orchestrator and risk-parity optimizer
- `execution/`: `QuantDingerEngine` & `mt5_gateway` execution routing
- `web/`: Interactive TradingView-style charting & live order console (`python web_server.py`)

## Run Tests
```bash
python -m unittest discover -s tests
```
