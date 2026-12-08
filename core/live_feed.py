import time
import numpy as np
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class LiveMarketFeedEngine:
    """
    NexusForex Live Market Feed Engine
    Simulates real-time tick-by-tick FX, Gold, and Crypto market price streams,
    order-book depth updates, and financial news headline events.
    """

    def __init__(self):
        self.base_prices = {
            "EUR/USD": 1.0850,
            "GBP/USD": 1.2950,
            "USD/JPY": 148.50,
            "USD/CHF": 0.8520,
            "USD/CAD": 1.3540,
            "AUD/USD": 0.6720,
            "NZD/USD": 0.6150,
            "XAU/USD": 2510.00,
            "BTC/USD": 64500.00
        }
        self.histories: Dict[str, List[float]] = {}
        self._init_histories()

    def _init_histories(self, n_bars: int = 100):
        np.random.seed(42)
        for symbol, base_p in self.base_prices.items():
            vol = 0.012 if "BTC" in symbol else (0.006 if "XAU" in symbol else (0.004 if "JPY" in symbol else 0.0025))
            returns = np.random.normal(0.0001, vol, n_bars)
            self.histories[symbol] = list(base_p * np.cumprod(1 + returns))

    def fetch_live_bar(self, symbol: str) -> Dict[str, Any]:
        """
        Appends a new simulated live price tick and returns updated market state.
        """
        if symbol not in self.histories:
            self.histories[symbol] = [self.base_prices.get(symbol, 1.0850)] * 100

        current_p = self.histories[symbol][-1]
        vol = 0.012 if "BTC" in symbol else (0.006 if "XAU" in symbol else (0.004 if "JPY" in symbol else 0.0025))
        new_return = np.random.normal(0.00015, vol)
        new_p = current_p * (1 + new_return)
        
        self.histories[symbol].append(new_p)
        if len(self.histories[symbol]) > 200:
            self.histories[symbol].pop(0)

        # Order book depth
        bid_vol = round(float(np.random.uniform(30.0, 70.0)), 2)
        ask_vol = round(float(np.random.uniform(25.0, 60.0)), 2)

        return {
            "symbol": symbol,
            "current_price": new_p,
            "price_history": self.histories[symbol],
            "order_book": {"bid_volume": bid_vol, "ask_volume": ask_vol}
        }

    def fetch_market_matrix(self) -> Dict[str, List[float]]:
        return self.histories
