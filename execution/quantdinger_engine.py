import time
import logging
from typing import Dict, Any
from execution.mt5_gateway import MetaTrader5Gateway

logger = logging.getLogger(__name__)

class QuantDingerExecutionEngine:
    """
    QuantDinger Execution Engine (Forex & Gold Algo Router)
    Specialty: Forex Lot Sizing (Standard 1.0 Lot = 100k units), PIP Slippage Management & Order Routing.
    Supports dual execution: Real MetaTrader 5 (MT5) Direct Broker Gateway or High-Fidelity Paper Simulation.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("execution", {})
        self.engine_name = self.config.get("engine", "QuantDinger")
        self.default_order_type = self.config.get("default_order_type", "LIMIT")
        self.mt5_gateway = MetaTrader5Gateway(config)

        mt5_cfg = self.config.get("mt5", {})
        if mt5_cfg.get("enabled", False) and mt5_cfg.get("account"):
            self.mt5_gateway.configure(
                account_number=mt5_cfg.get("account"),
                password=mt5_cfg.get("password", ""),
                server=mt5_cfg.get("server", ""),
                enabled=True
            )

    def execute_order(self, symbol: str, current_price: float, risk_approval: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes Forex order payload with Pip protection & Standard Lot conversion.
        Routes to live MT5 broker if connected, otherwise runs simulated paper order.
        """
        if not risk_approval.get("approved", False):
            logger.info("[QuantDinger FX Engine] Execution Skipped: Risk approval returned False.")
            return {"status": "SKIPPED", "reason": risk_approval.get("reason")}

        action = risk_approval["action"]
        usd_amount = risk_approval["position_size_usd"]

        # Pip Size (0.0001 for FX, 0.01 for JPY & Gold, 1.0 for BTC)
        if "BTC" in symbol:
            pip_size = 1.0
        elif "JPY" in symbol or "XAU" in symbol:
            pip_size = 0.01
        else:
            pip_size = 0.0001

        # Lot Calculation (1 Standard Lot = $100,000 position value)
        standard_lots = max(0.01, round(usd_amount / 100000.0, 2)) # Micro lot precision (0.01)
        units = standard_lots * 100000.0

        # If MT5 is connected, query live MT5 broker tick price for accurate SL/TP calculation
        if self.mt5_gateway.is_connected:
            try:
                import MetaTrader5 as mt5
                mt5_sym = self.mt5_gateway.format_symbol_for_mt5(symbol)
                mt5.symbol_select(mt5_sym, True)
                sym_info = mt5.symbol_info(mt5_sym)
                if sym_info and sym_info.ask > 0:
                    current_price = sym_info.ask if action == "BUY" else sym_info.bid
            except Exception as e:
                logger.warning(f"[QuantDinger FX Engine] Error fetching live MT5 price tick: {e}")

        # Slippage: 0.5 pips
        slippage = 0.5 * pip_size
        if action == "BUY":
            limit_price = current_price + slippage
            stop_loss = limit_price - (25.0 * pip_size) # 25 pips SL
            take_profit = limit_price + (50.0 * pip_size) # 50 pips TP
        else:
            limit_price = current_price - slippage
            stop_loss = limit_price + (25.0 * pip_size)
            take_profit = limit_price - (50.0 * pip_size)

        order_id = f"QD-FX-{int(time.time()*1000)}"
        
        # Check if MT5 live broker gateway is active
        mt5_res = None
        if self.mt5_gateway.is_connected:
            mt5_res = self.mt5_gateway.execute_live_order(
                symbol=symbol,
                action=action,
                standard_lots=standard_lots,
                limit_price=limit_price,
                stop_loss_price=stop_loss,
                take_profit_price=take_profit
            )

        is_live_mt5 = mt5_res and mt5_res.get("status") == "FILLED_LIVE_MT5"
        execution_status = "FILLED_LIVE_MT5" if is_live_mt5 else "FILLED"
        routing_algo = "MT5_LIVE_BROKER_GATEWAY" if is_live_mt5 else "VWAP_FX_ROUTER"

        execution_log = {
            "order_id": order_id,
            "engine": self.engine_name,
            "framework_origin": "QuantDinger FX & MT5 Gateway",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
            "symbol": symbol,
            "action": action,
            "order_type": self.default_order_type,
            "routing_algo": routing_algo,
            "standard_lots": float(standard_lots),
            "units": float(units),
            "limit_price": float(limit_price),
            "stop_loss_price": float(stop_loss),
            "take_profit_price": float(take_profit),
            "stop_loss_pips": 25.0,
            "take_profit_pips": 50.0,
            "executed_value_usd": float(usd_amount),
            "status": execution_status,
            "mt5_ticket": mt5_res.get("ticket") if is_live_mt5 else None,
            "mt5_details": mt5_res if is_live_mt5 else None
        }

        if is_live_mt5:
            logger.info(f"[QuantDinger FX Engine] LIVE MT5 Order FILLED #{order_id} (Ticket #{mt5_res.get('ticket')}): {action} {standard_lots} Lots {symbol} @ {limit_price:.5f}")
        else:
            logger.info(f"[QuantDinger FX Engine] Simulated Order FILLED #{order_id}: {action} {standard_lots} Lots {symbol} @ {limit_price:.5f} (SL: {stop_loss:.5f}, TP: {take_profit:.5f})")

        return execution_log
