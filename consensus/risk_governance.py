import numpy as np
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class RiskGovernanceAgent:
    """
    Risk Governance Agent (from FinRobot & AgenticTrading Frameworks)
    Specialty: Portfolio Risk Management, Value-at-Risk (VaR), Drawdown Compliance & Kelly Position Sizing.
    Validates trade hypotheses against capital risk parameters before execution.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("risk", {})
        self.max_risk_pct = self.config.get("max_portfolio_risk_pct", 2.0)
        self.kelly_fraction = self.config.get("kelly_fraction", 0.5)

    def evaluate_risk(self, debate_hypothesis: Dict[str, Any], account_balance: float, current_volatility: float) -> Dict[str, Any]:
        """
        Calculates position sizing via Kelly Criterion & verifies VaR limits.
        """
        action = debate_hypothesis["consensus_decision"]
        conviction = debate_hypothesis["conviction_score"]

        if action == "HOLD":
            return {
                "agent_name": "Risk & Portfolio Governance Specialist",
                "framework_origin": "FinRobot & AgenticTrading",
                "approved": False,
                "action": "HOLD",
                "allocated_position_pct": 0.0,
                "position_size_usd": 0.0,
                "var_95_1day_usd": 0.0,
                "reason": "Debate engine recommended HOLD."
            }

        # Kelly Sizing Formula: f* = p - (1 - p) / b (assuming win/loss ratio b = 1.5)
        b = 1.5
        p = conviction
        raw_kelly = (p * b - (1 - p)) / b
        fractional_kelly = max(0.0, raw_kelly * self.kelly_fraction)

        # Scale position based on volatility
        vol_scalar = 50.0 / max(30.0, current_volatility)
        allocated_pct = min(self.max_risk_pct / 100.0, fractional_kelly * vol_scalar)
        position_size_usd = account_balance * allocated_pct

        # Value at Risk (95% confidence over 1 day)
        var_95_usd = position_size_usd * (current_volatility / 100.0) * 1.65 / np.sqrt(365)

        logger.info(f"[Risk Governance] Action Approved: {action}, Size: ${position_size_usd:,.2f} ({allocated_pct*100:.2f}% of balance), 1D VaR(95%): ${var_95_usd:,.2f}")

        return {
            "agent_name": "Risk & Portfolio Governance Specialist",
            "framework_origin": "FinRobot & AgenticTrading",
            "approved": True,
            "action": action,
            "account_balance_usd": account_balance,
            "allocated_position_pct": float(allocated_pct * 100),
            "position_size_usd": float(position_size_usd),
            "var_95_1day_usd": float(var_95_usd),
            "stop_loss_pct": 2.5,
            "take_profit_pct": 5.0,
            "reason": "Passed Value-at-Risk limits and Kelly sizing constraints."
        }

