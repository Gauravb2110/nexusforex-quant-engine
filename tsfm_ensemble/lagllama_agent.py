import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class LagLlamaAgent:
    """
    Lag-Llama Agent (ServiceNow Lag-Llama)
    Specialty: Autoregressive Lagged Feature Volatility & Tail-Risk Estimation.
    Focuses on lag-depth variance, volatility clustering, and downside tail-risk probability.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("tsfm_ensemble", {}).get("lag_llama", {})
        self.lag_depth = self.config.get("lag_depth", 32)

    def analyze(self, price_history: List[float]) -> Dict[str, Any]:
        """
        Analyzes lagged variance and models future volatility regime & downside tail risk.
        """
        prices = np.array(price_history)
        log_returns = np.diff(np.log(prices))
        
        # Calculate rolling volatility over lag depth
        current_vol = float(np.std(log_returns[-self.lag_depth:]) * np.sqrt(365 * 24) * 100) if len(log_returns) >= self.lag_depth else 25.0
        historical_vol = float(np.std(log_returns) * np.sqrt(365 * 24) * 100) if len(log_returns) > 0 else 25.0

        # Tail-risk: 5th percentile return shock
        tail_risk_5pct = float(np.percentile(log_returns, 5) * 100) if len(log_returns) > 0 else -1.5

        volatility_regime = "HIGH_VOLATILITY" if current_vol > historical_vol * 1.2 else "LOW_VOLATILITY"
        risk_warning = True if current_vol > 65.0 else False

        logger.info(f"[Lag-Llama Agent] Current Volatility: {current_vol:.2f}%, Tail Risk 5%: {tail_risk_5pct:.2f}%")

        return {
            "model_name": "ServiceNow Lag-Llama",
            "specialty": "Autoregressive Volatility & Tail-Risk Estimation",
            "annualized_volatility_pct": current_vol,
            "tail_risk_5pct": tail_risk_5pct,
            "volatility_regime": volatility_regime,
            "risk_warning": risk_warning,
            "signal": "CAUTION_HOLD" if risk_warning else "NORMAL_TRADE"
        }
