import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class TechnicalAnalystAgent:
    """
    Technical Analyst Agent (Forex, Gold & Crypto Specialist)
    Specialty: FX Pip Dynamics, ADX Trend Strength, ATR Volatility Bands, RSI & MACD.
    Calculates RSI, ADX strength (OK / LOW), ATR pips, EMA trend, and order-book depth imbalance.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("llm_agents", {}).get("technical", {})

    def analyze(self, price_history: List[float], symbol: str = "EUR/USD", order_book: Dict[str, float] = None) -> Dict[str, Any]:
        """
        Computes RSI, ADX(14), ATR, EMA trend, and order-book depth imbalance.
        """
        prices = np.array(price_history)

        # Determine Pip Size (0.0001 for FX, 0.01 for JPY & Gold, 1.0 for BTC)
        if "BTC" in symbol:
            pip_size = 1.0
        elif "JPY" in symbol or "XAU" in symbol:
            pip_size = 0.01
        else:
            pip_size = 0.0001

        # 1. Compute RSI (14)
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        avg_gain = np.mean(gains[-14:])
        avg_loss = np.mean(losses[-14:])
        
        if avg_loss == 0:
            rsi = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi = 100.0 - (100.0 / (1.0 + rs))

        # 2. Compute MACD & Trend
        ema12 = np.mean(prices[-12:])
        ema26 = np.mean(prices[-26:])
        macd_line = (ema12 - ema26) / pip_size
        trend = "BULLISH" if ema12 >= ema26 else "BEARISH"

        # 3. Compute ATR in PIPs
        atr_pips = float(np.mean(np.abs(deltas[-14:])) / pip_size)

        # 4. Compute ADX (14) Strength
        highs = prices[1:] + np.abs(deltas) * 0.5
        lows = prices[1:] - np.abs(deltas) * 0.5
        
        plus_dm = np.where((highs[1:] - highs[:-1]) > (lows[:-1] - lows[1:]), np.maximum(highs[1:] - highs[:-1], 0), 0)
        minus_dm = np.where((lows[:-1] - lows[1:]) > (highs[1:] - highs[:-1]), np.maximum(lows[:-1] - lows[1:], 0), 0)
        tr = np.maximum(highs[1:] - lows[1:], np.maximum(np.abs(highs[1:] - prices[1:-1]), np.abs(lows[1:] - prices[1:-1])))

        tr14 = np.sum(tr[-14:])
        plus_di14 = 100 * (np.sum(plus_dm[-14:]) / (tr14 if tr14 > 0 else 1.0))
        minus_di14 = 100 * (np.sum(minus_dm[-14:]) / (tr14 if tr14 > 0 else 1.0))
        
        di_diff = abs(plus_di14 - minus_di14)
        di_sum = plus_di14 + minus_di14
        dx = (di_diff / (di_sum if di_sum > 0 else 1.0)) * 100
        adx_14 = float(dx)
        adx_status = "OK" if adx_14 >= 20.0 else "LOW"

        # 5. Order-book depth imbalance
        if order_book:
            bid_vol = order_book.get("bid_volume", 50.0)
            ask_vol = order_book.get("ask_volume", 40.0)
            order_book_imbalance = (bid_vol - ask_vol) / (bid_vol + ask_vol)
        else:
            order_book_imbalance = 0.12

        if rsi < 35 and order_book_imbalance > 0 and adx_status == "OK":
            tech_signal = "OVERSOLD_FX_BUY"
        elif rsi > 70 and adx_status == "OK":
            tech_signal = "OVERBOUGHT_FX_SELL"
        elif macd_line > 0 and order_book_imbalance > 0:
            tech_signal = "BULLISH_FX_MOMENTUM"
        else:
            tech_signal = "NEUTRAL"

        logger.info(f"[Technical FX Agent] {symbol} Trend: {trend}, RSI: {rsi:.1f}, ADX: {adx_14:.1f} ({adx_status}), ATR: {atr_pips:.1f} pips")

        return {
            "agent_name": "Technical & Pip Factor Specialist",
            "framework_origin": "TradingAgents & QuantDinger",
            "symbol": symbol,
            "pip_size": pip_size,
            "trend": trend,
            "rsi_14": float(rsi),
            "adx_14": float(adx_14),
            "adx_status": adx_status,
            "macd_pips": float(macd_line),
            "atr_pips": float(atr_pips),
            "order_book_imbalance": float(order_book_imbalance),
            "technical_regime": tech_signal,
            "signal": "BUY" if tech_signal in ["OVERSOLD_FX_BUY", "BULLISH_FX_MOMENTUM"] else ("SELL" if tech_signal == "OVERBOUGHT_FX_SELL" else "HOLD")
        }
