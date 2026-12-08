"""
Consensus & Governance Package (NexusQuant)
Houses the Adversarial Debate Orchestrator and Risk Governance Agent.
"""

from .debate_orchestrator import DebateOrchestrator
from .risk_governance import RiskGovernanceAgent
from .portfolio_optimizer import NexusPortfolioOptimizer

__all__ = [
    "DebateOrchestrator",
    "RiskGovernanceAgent",
    "NexusPortfolioOptimizer",
]
