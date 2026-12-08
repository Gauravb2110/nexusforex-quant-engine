import yaml
import logging
from typing import Dict, Any, List
from tsfm_ensemble import TSFMEnsembleAggregator
from llm_agents import FinGPTSentimentAgent, FinRobotFundamentalAgent, TechnicalAnalystAgent
from consensus import DebateOrchestrator, RiskGovernanceAgent
from execution import QuantDingerExecutionEngine

logger = logging.getLogger(__name__)

class NexusQuantOrchestrator:
    """
    NexusQuant Central Pipeline Orchestrator
    Unifies all 10 specialized components into a single executable quantitative pipeline.
    """

    def __init__(self, config_path: str):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # 1. Initialize TSFM Ensemble (Chronos, TimesFM, Lag-Llama, MOIRAI, UniTS)
        self.tsfm_ensemble = TSFMEnsembleAggregator(self.config)

        # 2. Initialize LLM Domain Agents (FinGPT, FinRobot, Technical Factors)
        self.fingpt_agent = FinGPTSentimentAgent(self.config)
        self.finrobot_agent = FinRobotFundamentalAgent(self.config)
        self.technical_agent = TechnicalAnalystAgent(self.config)

        # 3. Initialize Consensus & Risk Engines (TradingAgents, AgenticTrading)
        self.debate_engine = DebateOrchestrator(self.config)
        self.risk_engine = RiskGovernanceAgent(self.config)

        # 4. Initialize Execution Engine (QuantDinger)
        self.execution_engine = QuantDingerExecutionEngine(self.config)

    def run_pipeline_cycle(self, symbol: str, price_history: List[float],
                           market_matrix: Dict[str, List[float]],
                           news_headlines: List[str],
                           macro_data: Dict[str, float],
                           account_balance_usd: float = 100000.0) -> Dict[str, Any]:
        """
        Executes a complete end-to-end multi-agent quantitative pipeline cycle.
        """
        logger.info(f"=== [NexusQuant Pipeline] Running Cycle for {symbol} ===")
        current_price = price_history[-1]

        # Step 1: TSFM Ensemble Quantitative Predictions
        tsfm_results = self.tsfm_ensemble.execute_ensemble(price_history, market_matrix)

        # Step 2: LLM Domain Specialist Analytics
        sentiment_results = self.fingpt_agent.analyze_news(news_headlines)
        fundamental_results = self.finrobot_agent.analyze_macro(macro_data, symbol=symbol)
        technical_results = self.technical_agent.analyze(price_history, symbol=symbol)

        # Step 3: Adversarial Bull vs. Bear Consensus Debate
        debate_hypothesis = self.debate_engine.conduct_debate(
            tsfm_summary=tsfm_results,
            sentiment_summary=sentiment_results,
            fundamental_summary=fundamental_results,
            technical_summary=technical_results
        )

        # Step 4: Risk Governance & Kelly Position Sizing
        current_vol = tsfm_results["models_summary"]["lag_llama"]["annualized_volatility_pct"]
        risk_approval = self.risk_engine.evaluate_risk(
            debate_hypothesis=debate_hypothesis,
            account_balance=account_balance_usd,
            current_volatility=current_vol
        )

        # Step 5: QuantDinger Execution Order Routing
        execution_report = self.execution_engine.execute_order(
            symbol=symbol,
            current_price=current_price,
            risk_approval=risk_approval
        )

        return {
            "symbol": symbol,
            "current_price": current_price,
            "tsfm_ensemble": tsfm_results,
            "llm_sentiment": sentiment_results,
            "llm_fundamental": fundamental_results,
            "llm_technical": technical_results,
            "consensus_hypothesis": debate_hypothesis,
            "risk_approval": risk_approval,
            "execution_report": execution_report
        }
