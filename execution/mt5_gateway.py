import logging
import time
from typing import Dict, Any, Optional

logger = logging.getLogger("MT5Gateway")

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    mt5 = None
    MT5_AVAILABLE = False


class MetaTrader5Gateway:
    """
    Official MetaTrader 5 (MT5) Live Broker Execution Gateway
    Supports direct socket connection to MetaTrader 5 terminal running on Windows,
    authenticating accounts, querying live balance/leverage, and sending real MT5 orders.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.enabled = False
        self.account_number = 0
        self.password = ""
        self.server = ""
        self.is_connected = False
        self.last_error = ""

    def configure(self, account_number: int, password: str, server: str, enabled: bool = True) -> Dict[str, Any]:
        """
        Configures and tests connection to local MT5 Terminal.
        """
        self.account_number = int(account_number) if str(account_number).isdigit() else 0
        self.password = str(password)
        self.server = str(server)
        self.enabled = bool(enabled)

        if not self.enabled:
            self.disconnect()
            return {"connected": False, "mode": "SIMULATION", "message": "MT5 Gateway set to Simulation Mode."}

        return self.connect()

    def connect(self) -> Dict[str, Any]:
        """
        Initializes & logs into MT5 Terminal.
        """
        if not MT5_AVAILABLE:
            self.is_connected = False
            self.last_error = "MetaTrader5 Python package is not installed."
            logger.error(self.last_error)
            return {"connected": False, "error": self.last_error, "mode": "SIMULATION"}

        try:
            # Initialize MT5 terminal instance
            if not mt5.initialize():
                err_code, err_str = mt5.last_error()
                self.is_connected = False
                self.last_error = f"MT5 initialize failed: {err_str} (Code: {err_code}). Ensure MT5 terminal is running."
                logger.warning(f"[MT5 Gateway] {self.last_error}")
                return {"connected": False, "error": self.last_error, "mode": "SIMULATION"}

            # Log into MT5 account if credentials provided
            if self.account_number > 0 and self.password:
                authorized = mt5.login(login=self.account_number, password=self.password, server=self.server)
                if not authorized:
                    err_code, err_str = mt5.last_error()
                    self.is_connected = False
                    self.last_error = f"MT5 login failed for account #{self.account_number}: {err_str} (Code: {err_code})"
                    logger.warning(f"[MT5 Gateway] {self.last_error}")
                    return {"connected": False, "error": self.last_error, "mode": "SIMULATION"}

            # Retrieve account information
            acc_info = mt5.account_info()
            if acc_info is None:
                err_code, err_str = mt5.last_error()
                self.is_connected = False
                self.last_error = f"Failed to fetch MT5 account info: {err_str}"
                return {"connected": False, "error": self.last_error, "mode": "SIMULATION"}

            self.is_connected = True
            self.last_error = ""
            logger.info(f"[MT5 Gateway] Successfully connected to MT5! Account #{acc_info.login} ({acc_info.company} / {acc_info.server}) | Balance: ${acc_info.balance:.2f}")

            return {
                "connected": True,
                "mode": "LIVE_MT5_BROKER",
                "account_number": acc_info.login,
                "company": acc_info.company,
                "server": acc_info.server,
                "currency": acc_info.currency,
                "balance": float(acc_info.balance),
                "equity": float(acc_info.equity),
                "leverage": acc_info.leverage,
                "free_margin": float(acc_info.margin_free),
                "trade_allowed": bool(acc_info.trade_allowed)
            }

        except Exception as e:
            self.is_connected = False
            self.last_error = f"Exception during MT5 connection: {str(e)}"
            logger.error(self.last_error)
            return {"connected": False, "error": self.last_error, "mode": "SIMULATION"}

    def disconnect(self):
        """
        Gracefully shuts down MT5 connection.
        """
        if MT5_AVAILABLE and self.is_connected:
            try:
                mt5.shutdown()
            except Exception:
                pass
        self.is_connected = False

    def get_account_status(self) -> Dict[str, Any]:
        """
        Returns live account balance, equity, and connectivity status.
        """
        if not MT5_AVAILABLE or not self.is_connected:
            return {
                "connected": False,
                "enabled": self.enabled,
                "mode": "SIMULATION_MODE",
                "account_number": self.account_number or "Paper Trading",
                "server": self.server or "Simulated Engine",
                "balance": 100000.0,
                "equity": 100000.0,
                "leverage": 100,
                "last_error": self.last_error or "MT5 Terminal not connected (Paper Trading Active)"
            }

        try:
            acc_info = mt5.account_info()
            if acc_info is None:
                self.is_connected = False
                return {"connected": False, "mode": "SIMULATION_MODE", "error": "Lost connection to MT5 terminal."}

            return {
                "connected": True,
                "enabled": self.enabled,
                "mode": "LIVE_MT5_BROKER",
                "account_number": acc_info.login,
                "company": acc_info.company,
                "server": acc_info.server,
                "currency": acc_info.currency,
                "balance": float(acc_info.balance),
                "equity": float(acc_info.equity),
                "leverage": acc_info.leverage,
                "free_margin": float(acc_info.margin_free),
                "trade_allowed": bool(acc_info.trade_allowed)
            }
        except Exception as e:
            self.is_connected = False
            return {"connected": False, "mode": "SIMULATION_MODE", "error": str(e)}

    def format_symbol_for_mt5(self, symbol: str) -> str:
        """
        Normalizes symbol string for MT5 broker feeds (e.g., BTC/USD -> BTCUSD or BTC, EUR/USD -> EURUSD).
        """
        clean = symbol.replace("/", "").replace("-", "").upper()
        if not MT5_AVAILABLE or not self.is_connected:
            return clean

        # Check if direct match exists in MT5
        info = mt5.symbol_info(clean)
        if info:
            return clean

        # Check for BTC special case on MetaQuotes-Demo
        if "BTC" in clean:
            info_btc = mt5.symbol_info("BTC")
            if info_btc:
                return "BTC"

        # Search all broker symbols for best match
        all_syms = mt5.symbols_get()
        if all_syms:
            for s in all_syms:
                if clean == s.name or clean in s.name:
                    return s.name

        return clean

    def execute_live_order(
        self,
        symbol: str,
        action: str,
        standard_lots: float,
        limit_price: float,
        stop_loss_price: float,
        take_profit_price: float,
        magic_number: int = 999888
    ) -> Dict[str, Any]:
        """
        Executes a real trade payload on MetaTrader 5 terminal via order_send().
        Dynamically calculates filling mode, symbol precision, and volume step limits.
        """
        if not MT5_AVAILABLE or not self.is_connected:
            return {
                "status": "SIMULATED",
                "reason": "MT5 Terminal disconnected. Executed in paper simulation mode."
            }

        mt5_symbol = self.format_symbol_for_mt5(symbol)
        
        # Ensure symbol is selected in MT5 MarketWatch
        mt5.symbol_select(mt5_symbol, True)
        symbol_info = mt5.symbol_info(mt5_symbol)
        
        if symbol_info is None:
            return {"status": "FAILED", "reason": f"Symbol {mt5_symbol} not available in MT5 broker feed."}

        if not symbol_info.visible:
            mt5.symbol_select(mt5_symbol, True)

        # Dynamic volume bounds calculation
        vol_min = symbol_info.volume_min or 0.01
        vol_step = symbol_info.volume_step or 0.01
        order_volume = max(vol_min, round(round(standard_lots / vol_step) * vol_step, 2))

        # Dynamic filling mode determination
        filling_type = mt5.ORDER_FILLING_RETURN
        if symbol_info.filling_mode & 1:
            filling_type = mt5.ORDER_FILLING_FOK
        elif symbol_info.filling_mode & 2:
            filling_type = mt5.ORDER_FILLING_IOC

        order_type = mt5.ORDER_TYPE_BUY if action == "BUY" else mt5.ORDER_TYPE_SELL
        exec_price = symbol_info.ask if action == "BUY" else symbol_info.bid

        # Validate SL/TP orientation
        if action == "BUY":
            sl_price = stop_loss_price if stop_loss_price < exec_price else exec_price * 0.995
            tp_price = take_profit_price if take_profit_price > exec_price else exec_price * 1.01
        else:
            sl_price = stop_loss_price if stop_loss_price > exec_price else exec_price * 1.005
            tp_price = take_profit_price if take_profit_price < exec_price else exec_price * 0.99

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": mt5_symbol,
            "volume": float(order_volume),
            "type": order_type,
            "price": float(exec_price),
            "sl": float(sl_price),
            "tp": float(tp_price),
            "deviation": 50,
            "magic": magic_number,
            "comment": "NexusQuant AI Strategy",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_type,
        }

        logger.info(f"[MT5 Gateway] Transmitting LIVE Order to MT5 Terminal -> {action} {order_volume} Lots {mt5_symbol} @ {exec_price}")
        result = mt5.order_send(request)

        if result is None:
            err_code, err_str = mt5.last_error()
            logger.error(f"[MT5 Gateway] Order submission failed: {err_str} (Code: {err_code})")
            return {"status": "FAILED", "reason": f"MT5 order_send error: {err_str}"}

        if result.retcode not in (mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_PLACED):
            logger.warning(f"[MT5 Gateway] MT5 Order Result -> Retcode: {result.retcode}, Comment: '{result.comment}'")
            status_label = "MARKET_CLOSED" if result.retcode == 10018 else "REJECTED"
            return {
                "status": status_label,
                "retcode": result.retcode,
                "reason": f"Broker response ({result.retcode}): {result.comment}"
            }

        logger.info(f"[MT5 Gateway] Real MT5 Order FILLED! Ticket: #{result.order}, Volume: {result.volume}, Price: {result.price}")
        
        return {
            "status": "FILLED_LIVE_MT5",
            "ticket": result.order,
            "mt5_symbol": mt5_symbol,
            "volume": result.volume,
            "exec_price": result.price,
            "comment": result.comment
        }
