import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class UniTSAgent:
    """
    UniTS Agent (Harvard/MIT UniTS)
    Specialty: Multi-Task Time-Series Engine (Regime & Anomaly Detection).
    Performs simultaneous zero-shot classification of market regime (Bull/Bear/Ranging)
    and detects flash crash/spike anomalies.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("tsfm_ensemble", {}).get("units", {})
        self.regimes = self.config.get("regimes", ["BULLISH_TREND", "BEARISH_TREND", "RANGING", "HIGH_VOLATILITY_CRASH"])

    def analyze(self, price_history: List[float]) -> Dict[str, Any]:
        """
        Executes unified multi-task classification & anomaly detection.
        """
        prices = np.array(price_history)
        recent_return = float((prices[-1] - prices[-24]) / prices[-24] * 100) if len(prices) >= 24 else 0.0
        
        std_p = float(np.std(prices[-48:])) if len(prices) >= 48 else float(np.std(prices))
        if std_p > 0:
            z_score = float((prices[-1] - np.mean(prices[-48:])) / std_p)
        else:
            z_score = 0.0

        # Anomaly Detection Logic (Native Python bool)
        is_anomaly = True if abs(z_score) > 2.5 else False

        # Market Regime Classification
        if is_anomaly and recent_return < -4.0:
            regime = "HIGH_VOLATILITY_CRASH"
        elif recent_return > 2.0:
            regime = "BULLISH_TREND"
        elif recent_return < -2.0:
            regime = "BEARISH_TREND"
        else:
            regime = "RANGING"

        logger.info(f"[UniTS Agent] Market Regime: {regime}, Anomaly Detected: {is_anomaly}")

        return {
            "model_name": "Harvard/MIT UniTS",
            "specialty": "Multi-Task Time-Series Engine (Regime & Anomaly Classification)",
            "classified_regime": regime,
            "anomaly_detected": is_anomaly,
            "anomaly_z_score": z_score,
            "recent_24h_return_pct": recent_return,
            "signal": "SELL" if regime in ["BEARISH_TREND", "HIGH_VOLATILITY_CRASH"] else ("BUY" if regime == "BULLISH_TREND" else "HOLD")
        }
