import os
import sys
import time
import logging
import datetime

# Configure rich logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.orchestrator import NexusQuantOrchestrator
from core.scheduler import ActiveSessionScheduler
from core.live_feed import LiveMarketFeedEngine
from execution.notifier import TelegramNotifier

def main():
    print("=" * 80)
    print(" NEXUSFOREX: FULLY AUTOMATED LIVE TRADING AGENT ".center(80, "="))
    print(" Active / Sleep Scheduler: Enabled (08:00 - 17:00 UTC Active Window) ")
    print(" Supported Universe: EUR/USD, GBP/USD, USD/JPY, USD/CHF, USD/CAD, AUD/USD, NZD/USD, XAU/USD, BTC/USD ")
    print("=" * 80)

    config_path = os.path.join(os.path.dirname(__file__), "config", "settings.yaml")
    orchestrator = NexusQuantOrchestrator(config_path)
    scheduler = ActiveSessionScheduler(orchestrator.config)
    feed_engine = LiveMarketFeedEngine()
    notifier = TelegramNotifier(orchestrator.config)

    symbols = orchestrator.config.get("assets", {}).get("forex_pairs", ["EUR/USD"])

    def execute_live_cycle():
        cycle_summary = []
        for symbol in symbols:
            market_data = feed_engine.fetch_live_bar(symbol)
            market_matrix = feed_engine.fetch_market_matrix()
            
            news_headlines = [
                f"Central bank monetary policy developments impact {symbol} price action",
                "US Dollar Index (DXY) shifts following macro economic data releases"
            ]
            macro_data = {"FEDFUNDS": 4.50, "ECBRATE": 3.25, "BOERATE": 4.75, "CPI": 2.7, "DXY": 102.40}

            cycle_out = orchestrator.run_pipeline_cycle(
                symbol=symbol,
                price_history=market_data["price_history"],
                market_matrix=market_matrix,
                news_headlines=news_headlines,
                macro_data=macro_data,
                account_balance_usd=100000.0
            )

            # Send Telegram alert if trade was filled
            exec_rep = cycle_out.get("execution_report", {})
            if exec_rep.get("status") == "FILLED":
                notifier.notify_trade(exec_rep, symbol=symbol, current_price=market_data["current_price"])

            cycle_summary.append(cycle_out)
        
        return cycle_summary[0] if cycle_summary else {}

    # Run for a demonstration batch of cycles or continuous background mode
    print("\nStarting automated live session loop...")
    scheduler.run_automated_loop(execute_live_cycle, max_cycles=3)

    print("\n" + "=" * 80)
    print(" AUTOMATED LIVE AGENT DEMONSTRATION CYCLE FINISHED ".center(80, "="))
    print(" Server and Live Web Dashboard remain active at http://localhost:8080 ")
    print("=" * 80)

if __name__ == "__main__":
    main()
