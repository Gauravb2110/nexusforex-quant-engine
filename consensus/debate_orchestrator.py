import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class DebateOrchestrator:
    """
    Debate Orchestrator (from TradingAgents & AgenticTrading Frameworks)
    Specialty: Adversarial Bull vs. Bear Persona Debate & Signal Synthesis.
    Ingests TSFM quantitative outputs and LLM specialist signals, conducts a structured debate round,
    resolves conflicts, and generates a unified trade hypothesis.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def conduct_debate(self, tsfm_summary: Dict[str, Any], sentiment_summary: Dict[str, Any],
                       fundamental_summary: Dict[str, Any], technical_summary: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes a 3-stage adversarial consensus debate:
        Stage 1: Bull Case Generation
        Stage 2: Bear Case Counter-Arguments
        Stage 3: Synthesis & Final Trade Hypothesis Formulation
        """
        # Collect signals
        tsfm_sig = tsfm_summary.get("ensemble_signal", "HOLD")
        sent_sig = sentiment_summary.get("signal", "HOLD")
        fund_sig = fundamental_summary.get("signal", "HOLD")
        tech_sig = technical_summary.get("signal", "HOLD")

        all_signals = [tsfm_sig, sent_sig, fund_sig, tech_sig]
        
        # Bull Case Arguments
        bull_reasons = []
        if tsfm_sig in ["STRONG_BUY", "MODERATE_BUY"]:
            bull_reasons.append(f"TSFM Ensemble models predict positive upside ({tsfm_summary['models_summary']['chronos']['expected_return_pct']:.2f}% expected return).")
        if sent_sig == "BUY":
            bull_reasons.append(f"FinGPT news sentiment is bullish ({sentiment_summary['sentiment_label']}).")
        if fund_sig == "BUY":
            bull_reasons.append(f"FinRobot macro environment is supportive ({fundamental_summary['macro_environment']}).")
        if tech_sig == "BUY":
            bull_reasons.append(f"Technical factors show favorable setup (RSI: {technical_summary['rsi_14']:.1f}).")

        # Bear Case Arguments
        bear_reasons = []
        if tsfm_summary['models_summary']['lag_llama']['risk_warning']:
            bear_reasons.append("Lag-Llama warns of elevated volatility risk.")
        if tsfm_summary['models_summary']['units']['anomaly_detected']:
            bear_reasons.append("UniTS flagged a potential market anomaly/crash risk.")
        if sent_sig == "SELL":
            bear_reasons.append("FinGPT detected negative sentiment in media feeds.")
        if tech_sig == "SELL":
            bear_reasons.append("Technical indicators suggest overbought exhaustion.")

        # Stage 3: Consensus Synthesis
        buy_weight = sum(1 for s in [tsfm_sig, sent_sig, fund_sig, tech_sig] if "BUY" in s)
        sell_weight = sum(1 for s in [tsfm_sig, sent_sig, fund_sig, tech_sig] if "SELL" in s)

        if buy_weight >= 3 and len(bear_reasons) <= 1:
            decision = "BUY"
            conviction_score = 0.88
            summary_rationale = "Overwhelming bullish alignment across TSFM models and fundamental/sentiment agents."
        elif buy_weight >= 2 and sell_weight == 0:
            decision = "BUY"
            conviction_score = 0.72
            summary_rationale = "Moderate bullish alignment with clean risk parameters."
        elif sell_weight >= 2:
            decision = "SELL"
            conviction_score = 0.80
            summary_rationale = "Bearish sentiment or TSFM downside warning dominates market structure."
        else:
            decision = "HOLD"
            conviction_score = 0.50
            summary_rationale = "Conflicting agent signals; risk parameters recommend remaining in cash/neutral."

        logger.info(f"[Debate Orchestrator] Debate Concluded -> Action: {decision}, Conviction: {conviction_score*100:.1f}%")

        return {
            "orchestrator_name": "Multi-Agent Debate Engine",
            "framework_origin": "TradingAgents & AgenticTrading",
            "stage_1_bull_arguments": bull_reasons,
            "stage_2_bear_arguments": bear_reasons,
            "consensus_decision": decision,
            "conviction_score": conviction_score,
            "rationale": summary_rationale
        }
