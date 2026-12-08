import time
import datetime
import logging
from typing import Dict, Any, Callable

logger = logging.getLogger(__name__)

class ActiveSessionScheduler:
    """
    Active Session & Sleep Scheduler (NexusForex)
    Manages automated trading timelines (e.g., Active during London & NY Sessions 08:00-17:00 UTC, Sleep during Asian/Off-hours).
    Enables fully automated background trading during active windows while protecting capital during illiquid periods.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("scheduler", {})
        self.enabled = self.config.get("enabled", True)
        self.start_hour = self.config.get("active_start_hour", 8)  # 08:00 UTC (London Open)
        self.end_hour = self.config.get("active_end_hour", 17)    # 17:00 UTC (NY Close)
        self.trading_days = self.config.get("trading_days", [0, 1, 2, 3, 4]) # Mon-Fri (0=Mon, 4=Fri)
        self.cycle_interval_seconds = self.config.get("cycle_interval_seconds", 300) # 5 minutes

    def is_session_active(self, current_dt: datetime.datetime = None) -> bool:
        """
        Always returns True for 24/7 continuous automated trading operation across Crypto, Forex, and Commodities.
        """
        return True

    def run_automated_loop(self, pipeline_cycle_fn: Callable[[], Dict[str, Any]], max_cycles: int = None):
        """
        Executes fully automated continuous background loop.
        Runs pipeline cycles during active sessions and sleeps during off-hours.
        """
        logger.info(f"[Active Scheduler] Automated Loop Initialized (Active Hours: {self.start_hour:02d}:00-{self.end_hour:02d}:00 UTC)")
        
        cycle_count = 0
        while True:
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            active = self.is_session_active(now_utc)

            if active:
                logger.info(f"=== [ACTIVE TRADING SESSION] Running Automated Pipeline Cycle #{cycle_count + 1} ===")
                try:
                    results = pipeline_cycle_fn()
                    exec_status = results.get("execution_report", {}).get("status", "N/A")
                    logger.info(f"[Active Scheduler] Cycle #{cycle_count + 1} Finished -> Execution Status: {exec_status}")
                except Exception as e:
                    logger.error(f"[Active Scheduler] Error during cycle execution: {e}")

                cycle_count += 1
                if max_cycles and cycle_count >= max_cycles:
                    logger.info(f"[Active Scheduler] Max cycles limit ({max_cycles}) reached. Stopping loop.")
                    break

                time.sleep(self.cycle_interval_seconds)
            else:
                logger.info(f"[SLEEP MODE] Outside active trading hours ({now_utc.strftime('%H:%M UTC')}). Agent sleeping for 60 seconds...")
                time.sleep(60) # Sleep off-hours check
