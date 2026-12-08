import os
import sys
import unittest
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.orchestrator import NexusQuantOrchestrator
from tsfm_ensemble import ChronosAgent, TimesFMAgent, LagLlamaAgent, MoiraiAgent, UniTSAgent
from llm_agents import FinGPTSentimentAgent, FinRobotFundamentalAgent, TechnicalAnalystAgent
from consensus import DebateOrchestrator, RiskGovernanceAgent
from execution import QuantDingerExecutionEngine

class TestNexusQuantArchitecture(unittest.TestCase):

    def setUp(self):
        self.config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml"))
        self.orchestrator = NexusQuantOrchestrator(self.config_path)

        np.random.seed(123)
        self.price_history = list(50000.0 * np.cumprod(1 + np.random.normal(0.001, 0.01, 60)))
        self.market_matrix = {"BTC/USD": self.price_history, "SPY": [500.0] * 60}
        self.news_headlines = ["Bitcoin institutional buying pushes price higher"]
        self.macro_data = {"FEDFUNDS": 4.5, "CPI": 2.5, "UNRATE": 3.8}

    def test_tsfm_ensemble_components(self):
        chronos = ChronosAgent(self.orchestrator.config)
        out_c = chronos.analyze(self.price_history)
        self.assertIn("p50_target", out_c)

        timesfm = TimesFMAgent(self.orchestrator.config)
        out_t = timesfm.analyze(self.price_history)
        self.assertIn("trend_classification", out_t)

        lagllama = LagLlamaAgent(self.orchestrator.config)
        out_l = lagllama.analyze(self.price_history)
        self.assertIn("annualized_volatility_pct", out_l)

        moirai = MoiraiAgent(self.orchestrator.config)
        out_m = moirai.analyze(self.market_matrix)
        self.assertIn("cross_asset_correlation", out_m)

        units = UniTSAgent(self.orchestrator.config)
        out_u = units.analyze(self.price_history)
        self.assertIn("classified_regime", out_u)

        from tsfm_ensemble import KronosAgent
        kronos = KronosAgent(self.orchestrator.config)
        out_k = kronos.analyze(self.price_history)
        self.assertIn("candlestick_pattern_token", out_k)

    def test_llm_agents(self):
        fingpt = FinGPTSentimentAgent(self.orchestrator.config)
        out_sent = fingpt.analyze_news(self.news_headlines)
        self.assertGreater(out_sent["sentiment_score"], 0)

        finrobot = FinRobotFundamentalAgent(self.orchestrator.config)
        out_fund = finrobot.analyze_macro(self.macro_data)
        self.assertIn("macro_environment", out_fund)

        technical = TechnicalAnalystAgent(self.orchestrator.config)
        out_tech = technical.analyze(self.price_history)
        self.assertIn("rsi_14", out_tech)

    def test_full_pipeline_run(self):
        results = self.orchestrator.run_pipeline_cycle(
            symbol="BTC/USD",
            price_history=self.price_history,
            market_matrix=self.market_matrix,
            news_headlines=self.news_headlines,
            macro_data=self.macro_data,
            account_balance_usd=100000.0
        )
        self.assertEqual(results["symbol"], "BTC/USD")
        self.assertIn("tsfm_ensemble", results)
        self.assertIn("consensus_hypothesis", results)
        self.assertIn("risk_approval", results)
        self.assertIn("execution_report", results)

    def test_portfolio_optimizer_and_report(self):
        from consensus import NexusPortfolioOptimizer
        from core import PerformanceReportGenerator

        optimizer = NexusPortfolioOptimizer(self.orchestrator.config)
        expected_rets = {"BTC/USD": 2.5, "SPY": 0.8}
        opt_out = optimizer.optimize_portfolio(["BTC/USD", "SPY"], expected_rets, self.market_matrix)
        self.assertIn("weights", opt_out)
        self.assertIn("BTC/USD", opt_out["weights"])

        reporter = PerformanceReportGenerator()
        backtest_dummy = {"initial_capital": 100000, "final_equity": 115000, "total_return_pct": 15.0, "sharpe_ratio": 1.8}
        report_path = reporter.generate_html_report(backtest_dummy, opt_out)
        self.assertTrue(os.path.exists(report_path))

    def test_active_session_scheduler(self):
        from core import ActiveSessionScheduler
        import datetime

        scheduler = ActiveSessionScheduler(self.orchestrator.config)
        
        # Test Active Time (e.g. 10:00 UTC Tuesday) -> True
        active_dt = datetime.datetime(2026, 9, 8, 10, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertTrue(scheduler.is_session_active(active_dt))

        # Test 24/7 Continuous Mode (e.g. 22:00 UTC Tuesday) -> True
        sleep_dt = datetime.datetime(2026, 9, 8, 22, 0, 0, tzinfo=datetime.timezone.utc)
        self.assertTrue(scheduler.is_session_active(sleep_dt))

    def test_llm_gateway(self):
        from core import LLMDeploymentGateway

        gateway = LLMDeploymentGateway(self.orchestrator.config)
        resp = gateway.generate_completion("System prompt", "Bullish thesis analysis")
        self.assertIn("Bullish", resp)

if __name__ == "__main__":
    unittest.main()
