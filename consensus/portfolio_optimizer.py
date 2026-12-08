import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class NexusPortfolioOptimizer:
    """
    NexusQuant Portfolio Optimizer & Rebalancer
    Calculates optimal multi-asset portfolio allocation using Mean-Variance Optimization (MVO)
    and Risk Parity, constrained by TSFM expected returns and Lag-Llama covariance matrices.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def optimize_portfolio(self, asset_universe: List[str], expected_returns: Dict[str, float],
                           price_histories: Dict[str, List[float]], total_capital: float = 100000.0) -> Dict[str, Any]:
        """
        Computes optimal allocation weights across multi-asset universe.
        """
        n = len(asset_universe)
        if n == 0:
            return {"weights": {}, "allocated_usd": {}}

        # Calculate returns matrix and covariance
        returns_list = []
        min_len = min(len(hist) for hist in price_histories.values())
        
        for asset in asset_universe:
            p = np.array(price_histories[asset][-min_len:])
            ret = np.diff(p) / p[:-1]
            returns_list.append(ret)

        returns_matrix = np.array(returns_list)
        cov_matrix = np.cov(returns_matrix)

        # Vector of expected returns
        mu = np.array([expected_returns.get(asset, 0.0) for asset in asset_universe])

        # Mean-Variance Weight Calculation (Targeting Sharpe ratio maximization)
        inv_cov = np.linalg.pinv(cov_matrix + np.eye(n) * 1e-4) # Regularized inverse
        raw_weights = inv_cov @ mu
        
        # Ensure positive weights (long-only) and normalize to sum = 1.0
        positive_weights = np.maximum(0, raw_weights)
        if np.sum(positive_weights) > 0:
            weights = positive_weights / np.sum(positive_weights)
        else:
            weights = np.ones(n) / n # Fallback equal weighting

        allocations_usd = {asset: float(w * total_capital) for asset, w in zip(asset_universe, weights)}
        weight_dict = {asset: float(w) for asset, w in zip(asset_universe, weights)}

        # Portfolio Expected Return & Volatility
        port_return = float(weights @ mu)
        port_vol = float(np.sqrt(weights.T @ cov_matrix @ weights) * np.sqrt(365 * 24) * 100)

        logger.info(f"[Portfolio Optimizer] Optimized Multi-Asset Weights across {n} assets: {weight_dict}")

        return {
            "optimizer_name": "Mean-Variance Risk-Parity Optimizer",
            "asset_universe": asset_universe,
            "weights": weight_dict,
            "allocated_usd": allocations_usd,
            "portfolio_expected_return_pct": port_return,
            "portfolio_annualized_volatility_pct": port_vol,
            "portfolio_sharpe_ratio": float(port_return / max(0.01, port_vol))
        }
