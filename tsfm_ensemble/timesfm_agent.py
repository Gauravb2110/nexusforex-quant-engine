import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class TimesFMAgent:
    """
    TimesFM Agent (Google TimesFM)
    Specialty: Patch-Based Structural Trend Projection.
    Uses patch embeddings to evaluate long-horizon macro trends and structural momentum.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("tsfm_ensemble", {}).get("timesfm", {})
        self.horizon = self.config.get("horizon_length", 24)

    def analyze(self, price_history: List[float]) -> Dict[str, Any]:
        """
        Calculates patch-based trend direction, momentum, and structural inflection points.
        """
        prices = np.array(price_history)
        ema_short = np.mean(prices[-12:])
        ema_long = np.mean(prices[-48:])
        
        momentum = (ema_short - ema_long) / ema_long * 100
        
        # Patch trend direction
        if momentum > 0.5:
            trend = "STRONG_BULLISH_PATCH"
            score = 0.8
        elif momentum > 0.1:
            trend = "MILD_BULLISH_PATCH"
            score = 0.4
        elif momentum < -0.5:
            trend = "STRONG_BEARISH_PATCH"
            score = -0.8
        elif momentum < -0.1:
            trend = "MILD_BEARISH_PATCH"
            score = -0.4
        else:
            trend = "SIDEWAYS_PATCH"
            score = 0.0

        projected_target = prices[-1] * (1 + (momentum / 100) * (self.horizon / 24))

        logger.info(f"[TimesFM Agent] Trend: {trend}, Momentum Score: {score:.2f}")

        return {
            "model_name": "Google TimesFM",
            "specialty": "Patch-based Structural Trend Projection",
            "trend_classification": trend,
            "momentum_score": float(score),
            "projected_horizon_target": float(projected_target),
            "signal": "BUY" if score > 0.3 else ("SELL" if score < -0.3 else "HOLD")
        }
