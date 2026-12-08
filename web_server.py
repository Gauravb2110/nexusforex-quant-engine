import os
import sys
import json
import yaml
import numpy as np
import logging
import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Dict, Any
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.orchestrator import NexusQuantOrchestrator
from core.backtester import NexusQuantBacktester
from core.scheduler import ActiveSessionScheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("NexusForexWebServer")

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "settings.yaml")
orchestrator = NexusQuantOrchestrator(CONFIG_PATH)
backtester = NexusQuantBacktester(orchestrator)
scheduler = ActiveSessionScheduler(orchestrator.config)

class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        elif isinstance(obj, (np.integer, int)):
            return int(obj)
        elif isinstance(obj, (np.floating, float)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

class NexusForexHTTPRequestHandler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        parsed_url = urlparse(self.path)
        clean_path = parsed_url.path
        query_params = parse_qs(parsed_url.query)

        if clean_path.startswith("/api/pipeline_cycle"):
            symbol = query_params.get("symbol", ["EUR/USD"])[0]
            timeframe = query_params.get("timeframe", ["1h"])[0]
            self._handle_pipeline_cycle(symbol, timeframe)
        elif clean_path.startswith("/api/backtest"):
            symbol = query_params.get("symbol", ["EUR/USD"])[0]
            timeframe = query_params.get("timeframe", ["1h"])[0]
            self._handle_backtest(symbol, timeframe)
        elif clean_path.startswith("/api/scheduler"):
            self._handle_get_scheduler()
        elif clean_path.startswith("/api/mt5/status"):
            self._handle_get_mt5_status()
        elif clean_path.startswith("/api/force_trade"):
            symbol = query_params.get("symbol", ["EUR/USD"])[0]
            action = query_params.get("action", ["BUY"])[0]
            self._handle_force_trade(symbol, action)
        else:
            self._serve_static_file(clean_path)

    def do_POST(self):
        parsed_url = urlparse(self.path)
        clean_path = parsed_url.path
        if clean_path.startswith("/api/scheduler"):
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            body = json.loads(post_data.decode('utf-8'))
            self._handle_update_scheduler(body)
        elif clean_path.startswith("/api/mt5/connect"):
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            body = json.loads(post_data.decode('utf-8'))
            self._handle_update_mt5_config(body)
        else:
            self.send_error(404, "Not Found")

    def _serve_static_file(self, clean_path="/"):
        # Use clean_path (already stripped of query string) to build the file path
        target = clean_path
        if target == "/" or target == "":
            target = "/web/index.html"
        elif not target.startswith("/web/"):
            target = "/web" + target

        file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), target.lstrip("/"))
        if os.path.exists(file_path) and os.path.isfile(file_path):
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            if file_path.endswith(".html"):
                self.send_header("Content-Type", "text/html; charset=utf-8")
            elif file_path.endswith(".css"):
                self.send_header("Content-Type", "text/css; charset=utf-8")
            elif file_path.endswith(".js"):
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        else:
            self.send_error(404, "File Not Found")

    def _handle_get_scheduler(self):
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        
        response_data = {
            "enabled": False,
            "mode": "24/7_always_active",
            "current_utc_time": now_utc.strftime("%H:%M:%S UTC"),
            "current_weekday": now_utc.strftime("%A"),
            "is_active_session": True,
            "status_label": "🟢 24/7 CONTINUOUS TRADING MODE ACTIVE"
        }
        self.send_json(response_data)

    def _handle_update_scheduler(self, data: Dict[str, Any]):
        if "active_start_hour" in data:
            scheduler.start_hour = int(data["active_start_hour"])
            orchestrator.config.setdefault("scheduler", {})["active_start_hour"] = scheduler.start_hour
        if "active_end_hour" in data:
            scheduler.end_hour = int(data["active_end_hour"])
            orchestrator.config.setdefault("scheduler", {})["active_end_hour"] = scheduler.end_hour
        if "enabled" in data:
            scheduler.enabled = bool(data["enabled"])
            orchestrator.config.setdefault("scheduler", {})["enabled"] = scheduler.enabled

        try:
            with open(CONFIG_PATH, 'w') as f:
                yaml.dump(orchestrator.config, f)
        except Exception as e:
            logger.error(f"Failed to save settings.yaml: {e}")

        self._handle_get_scheduler()

    def _handle_get_mt5_status(self):
        status = orchestrator.execution_engine.mt5_gateway.get_account_status()
        self.send_json(status)

    def _handle_update_mt5_config(self, data: Dict[str, Any]):
        acc = data.get("account", 0)
        pwd = data.get("password", "")
        srv = data.get("server", "")
        enabled = data.get("enabled", True)

        res = orchestrator.execution_engine.mt5_gateway.configure(
            account_number=acc,
            password=pwd,
            server=srv,
            enabled=enabled
        )

        orchestrator.config.setdefault("execution", {})["mt5"] = {
            "account": acc,
            "server": srv,
            "enabled": enabled
        }
        try:
            with open(CONFIG_PATH, 'w') as f:
                yaml.dump(orchestrator.config, f)
        except Exception as e:
            logger.error(f"Failed to save settings.yaml: {e}")

        self.send_json(res)

    def _handle_force_trade(self, symbol: str, action: str = "BUY"):
        base_prices = {
            "EUR/USD": 1.0850, "GBP/USD": 1.2950, "USD/JPY": 148.50,
            "USD/CHF": 0.8520, "USD/CAD": 1.3540, "AUD/USD": 0.6720,
            "NZD/USD": 0.6150, "XAU/USD": 2510.00, "BTC/USD": 64500.00
        }
        current_price = base_prices.get(symbol, 1.0850)
        risk_approval = {
            "approved": True,
            "action": action,
            "position_size_usd": 1500.0,
            "reason": "Force live MT5 order execution test requested by user."
        }
        exec_report = orchestrator.execution_engine.execute_order(symbol, current_price, risk_approval)
        self.send_json(exec_report)

    def _handle_pipeline_cycle(self, symbol: str, timeframe: str = "1h"):
        np.random.seed(int(np.random.randint(1, 1000)))
        
        base_prices = {
            "EUR/USD": 1.0850, "GBP/USD": 1.2950, "USD/JPY": 148.50,
            "USD/CHF": 0.8520, "USD/CAD": 1.3540, "AUD/USD": 0.6720,
            "NZD/USD": 0.6150, "XAU/USD": 2510.00, "BTC/USD": 64500.00
        }
        base_price = base_prices.get(symbol, 1.0850)
        price_steps = 100
        volatility = 0.012 if "BTC" in symbol else (0.006 if "XAU" in symbol else (0.004 if "JPY" in symbol else 0.0025))
        returns = np.random.normal(0.0001, volatility, price_steps)
        price_history = list(base_price * np.cumprod(1 + returns))

        market_matrix = {
            symbol: price_history,
            "GBP/USD": list(1.2950 * np.cumprod(1 + np.random.normal(0.0001, 0.003, price_steps))),
            "USD/JPY": list(148.50 * np.cumprod(1 + np.random.normal(-0.0001, 0.004, price_steps))),
            "DXY": list(102.40 * np.cumprod(1 + np.random.normal(-0.0001, 0.002, price_steps)))
        }

        news_headlines = [
            f"Central bank monetary policy outlook drives volatility across {symbol} on {timeframe.upper()} chart",
            "US Dollar Index (DXY) reacts to latest inflation & labor market data",
            f"Technical breakouts identified on {symbol} {timeframe.upper()} chart framework"
        ]

        macro_data = {"FEDFUNDS": 4.50, "ECBRATE": 3.25, "BOERATE": 4.75, "BOJRATE": 0.25, "CPI": 2.7, "DXY": 102.40}

        results = orchestrator.run_pipeline_cycle(
            symbol=symbol,
            price_history=price_history,
            market_matrix=market_matrix,
            news_headlines=news_headlines,
            macro_data=macro_data,
            account_balance_usd=100000.0
        )

        tf_seconds = {
            "1m": 60, "5m": 300, "15m": 900, "1h": 3600,
            "4h": 14400, "12h": 43200, "1d": 86400, "1w": 604800
        }.get(timeframe.lower(), 3600)

        now_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        recent_prices = price_history[-50:]
        ohlc_bars = []
        is_high_precision = "JPY" not in symbol and "XAU" not in symbol and "BTC" not in symbol
        dec_places = 5 if is_high_precision else 2

        for i in range(len(recent_prices)):
            t = now_ts - (len(recent_prices) - 1 - i) * tf_seconds
            p_prev = recent_prices[i-1] if i > 0 else recent_prices[i] * 0.999
            p_curr = recent_prices[i]
            op = float(p_prev)
            cl = float(p_curr)
            spread = abs(cl - op)
            hi = float(max(op, cl) + spread * np.random.uniform(0.2, 0.6) + (base_price * 0.0003))
            lo = float(min(op, cl) - spread * np.random.uniform(0.2, 0.6) - (base_price * 0.0003))
            ohlc_bars.append({
                "time": t,
                "open": round(op, dec_places),
                "high": round(hi, dec_places),
                "low": round(lo, dec_places),
                "close": round(cl, dec_places)
            })

        results["timeframe"] = timeframe
        results["price_history"] = [float(p) for p in price_history[-15:]]
        results["ohlc_history"] = ohlc_bars
        results["scheduler_status"] = {
            "is_active": True,
            "mode": "24/7_always_active",
            "status_label": "🟢 24/7 CONTINUOUS TRADING MODE ACTIVE"
        }

        self.send_json(results)

    def _handle_backtest(self, symbol: str, timeframe: str = "1h"):
        np.random.seed(42)
        base_price = 64500.00 if "BTC" in symbol else (2510.00 if "XAU" in symbol else (148.50 if "JPY" in symbol else 1.0850))
        price_steps = 150
        volatility = 0.012 if "BTC" in symbol else 0.003
        returns = np.random.normal(0.0001, volatility, price_steps)
        price_history = list(base_price * np.cumprod(1 + returns))

        market_matrix = {
            symbol: price_history,
            "DXY": list(102.4 * np.cumprod(1 + np.random.normal(0.0003, 0.002, price_steps)))
        }

        results = backtester.run_backtest(market_matrix, initial_capital=100000.0, window_size=40)
        self.send_json(results)

    def send_json(self, data: Any):
        json_bytes = json.dumps(data, cls=NumpyEncoder, indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(json_bytes)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json_bytes)

def start_server(port: int = 8080):
    server_address = ("", port)
    httpd = HTTPServer(server_address, NexusForexHTTPRequestHandler)
    print(f"[NexusForex Server] Forex Dashboard running at http://localhost:{port}", flush=True)
    httpd.serve_forever()

if __name__ == "__main__":
    start_server()
