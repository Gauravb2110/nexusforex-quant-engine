import logging
from typing import Dict, Any, List
from .chronos_agent import ChronosAgent
from .timesfm_agent import TimesFMAgent
from .lagllama_agent import LagLlamaAgent
from .moirai_agent import MoiraiAgent
from .units_agent import UniTSAgent
from .kronos_agent import KronosAgent

logger = logging.getLogger(__name__)

class TSFMEnsembleAggregator:
    """
    TSFM Ensemble Aggregator
    Coordinates the 6 Time-Series Foundation Models:
    1. Kronos (K-Line Candlestick Tokenizer)
    2. Chronos (Tokenized Probabilistic Distribution)
    3. TimesFM (Patch Trend Projection)
    4. Lag-Llama (Volatility & Tail Risk)
    5. MOIRAI (Cross-Asset Multivariate Correlation)
    6. UniTS (Multi-Task Regime & Anomaly Classifier)
    """

    def __init__(self, config: Dict[str, Any]):
        self.chronos = ChronosAgent(config)
        self.timesfm = TimesFMAgent(config)
        self.lag_llama = LagLlamaAgent(config)
        self.moirai = MoiraiAgent(config)
        self.units = UniTSAgent(config)
        self.kronos = KronosAgent(config)

    def execute_ensemble(self, price_history: List[float], market_matrix: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Executes parallel TSFM inference across all 6 foundation models and aggregates consensus scores.
        """
        chronos_out = self.chronos.analyze(price_history)
        timesfm_out = self.timesfm.analyze(price_history)
        lagllama_out = self.lag_llama.analyze(price_history)
        moirai_out = self.moirai.analyze(market_matrix)
        units_out = self.units.analyze(price_history)
        kronos_out = self.kronos.analyze(price_history)

        # Quantitative Signal Weighting across 6 TSFM Models
        signals = [
            chronos_out["signal"],
            timesfm_out["signal"],
            moirai_out["signal"],
            units_out["signal"],
            kronos_out["signal"]
        ]
        buy_votes = signals.count("BUY")
        sell_votes = signals.count("SELL")

        if buy_votes >= 3:
            ensemble_signal = "STRONG_BUY"
            consensus_confidence = 0.88
        elif buy_votes == 2 and sell_votes == 0:
            ensemble_signal = "MODERATE_BUY"
            consensus_confidence = 0.68
        elif sell_votes >= 3:
            ensemble_signal = "STRONG_SELL"
            consensus_confidence = 0.82
        elif sell_votes == 2 and buy_votes == 0:
            ensemble_signal = "MODERATE_SELL"
            consensus_confidence = 0.65
        else:
            ensemble_signal = "NEUTRAL_HOLD"
            consensus_confidence = 0.50

        logger.info(f"[TSFM Ensemble] Consensus Signal across 6 Models: {ensemble_signal} (Confidence: {consensus_confidence*100:.1f}%)")

        return {
            "ensemble_signal": ensemble_signal,
            "consensus_confidence": consensus_confidence,
            "models_summary": {
                "kronos": kronos_out,
                "chronos": chronos_out,
                "timesfm": timesfm_out,
                "lag_llama": lagllama_out,
                "moirai": moirai_out,
                "units": units_out,
            }
        }
