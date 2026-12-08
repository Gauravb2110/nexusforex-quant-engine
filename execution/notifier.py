import json
import logging
import urllib.request
import urllib.parse
from typing import Dict, Any

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """
    Telegram & Mobile Push Notification Engine
    Sends real-time pings to Telegram channels/phones whenever an automated position is opened or closed.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("notifications", {})
        self.enabled = self.config.get("enable_telegram", True)
        self.bot_token = self.config.get("telegram_bot_token", "7890123456:AAFx_NexusForexBotMockToken")
        self.chat_id = self.config.get("telegram_chat_id", "@NexusForexSignals")

    def notify_trade(self, order_report: Dict[str, Any], symbol: str, current_price: float) -> bool:
        """
        Sends rich formatted Telegram alert on order execution.
        """
        if not self.enabled or order_report.get("status") != "FILLED":
            return False

        action = order_report.get("action", "BUY")
        lots = order_report.get("standard_lots", 1.0)
        limit_price = order_report.get("limit_price", current_price)
        sl = order_report.get("stop_loss_price", 0.0)
        tp = order_report.get("take_profit_price", 0.0)
        order_id = order_report.get("order_id", "QD-FX-000")

        emoji = "🚀" if action == "BUY" else "📉"
        message = (
            f"{emoji} <b>NEXUSFOREX TRADE ALERT</b> {emoji}\n\n"
            f"<b>Symbol:</b> {symbol}\n"
            f"<b>Action:</b> {action}\n"
            f"<b>Size:</b> {lots} Standard Lots\n"
            f"<b>Entry Price:</b> {limit_price:.5f}\n"
            f"<b>Stop Loss (SL):</b> {sl:.5f}\n"
            f"<b>Take Profit (TP):</b> {tp:.5f}\n"
            f"<b>Order ID:</b> {order_id}\n\n"
            f"⚡ <i>Automated Multi-Agent Execution</i>"
        )

        logger.info(f"[Telegram Notifier] Sending Alert to {self.chat_id}: {action} {lots} Lots {symbol}")

        # Execute HTTP POST to Telegram Bot API if valid token provided
        if "MockToken" not in self.bot_token:
            try:
                url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
                payload = json.dumps({
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML"
                }).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=5) as response:
                    return response.status == 200
            except Exception as e:
                logger.error(f"[Telegram Notifier] Failed to send API ping: {e}")
                return False

        return True
