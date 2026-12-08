import os
import time
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PerformanceReportGenerator:
    """
    Performance Report Generator
    Generates quantitative tearsheets and executive HTML summaries for NexusQuant strategy executions.
    """

    def __init__(self, output_dir: str = None):
        if not output_dir:
            output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reports")
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_html_report(self, backtest_results: Dict[str, Any], portfolio_results: Dict[str, Any] = None) -> str:
        """
        Generates a standalone HTML executive tearsheet report.
        """
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
        filename = f"NexusQuant_Tearsheet_{int(time.time())}.html"
        filepath = os.path.join(self.output_dir, filename)

        weights_html = ""
        if portfolio_results and "weights" in portfolio_results:
            for asset, w in portfolio_results["weights"].items():
                weights_html += f"<tr><td>{asset}</td><td>{(w*100):.1f}%</td><td>${portfolio_results['allocated_usd'][asset]:,.2f}</td></tr>"

        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>NexusQuant Executive Performance Tearsheet</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #0F172A; color: #F8FAFC; margin: 0; padding: 30px; }}
        .header {{ border-bottom: 2px solid #334155; padding-bottom: 15px; margin-bottom: 25px; }}
        h1 {{ color: #38BDF8; font-size: 26px; margin: 0 0 5px 0; }}
        .meta {{ color: #94A3B8; font-size: 13px; }}
        .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin-bottom: 25px; }}
        .card {{ background: #1E293B; border: 1px solid #334155; border-radius: 10px; padding: 18px; }}
        .card .title {{ font-size: 12px; color: #94A3B8; text-transform: uppercase; }}
        .card .val {{ font-size: 22px; font-weight: bold; margin-top: 5px; color: #38BDF8; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; background: #1E293B; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px 16px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ background: #0F172A; color: #94A3B8; font-size: 12px; text-transform: uppercase; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>⚡ NexusQuant Executive Performance Tearsheet</h1>
        <div class="meta">Generated: {timestamp} | Unified TSFM & Multi-Agent Architecture</div>
    </div>

    <div class="grid">
        <div class="card">
            <div class="title">Initial Capital</div>
            <div class="val">${backtest_results.get('initial_capital', 100000):,.2f}</div>
        </div>
        <div class="card">
            <div class="title">Ending Equity</div>
            <div class="val">${backtest_results.get('final_equity', 100000):,.2f}</div>
        </div>
        <div class="card">
            <div class="title">Total Strategy Return</div>
            <div class="val">+{backtest_results.get('total_return_pct', 0.0):.2f}%</div>
        </div>
        <div class="card">
            <div class="title">Sharpe Ratio</div>
            <div class="val">{backtest_results.get('sharpe_ratio', 0.0):.2f}</div>
        </div>
    </div>

    <h3>📊 Portfolio Allocation Weights</h3>
    <table>
        <thead>
            <tr><th>Asset Symbol</th><th>Optimal Weight</th><th>Allocated USD</th></tr>
        </thead>
        <tbody>
            {weights_html if weights_html else "<tr><td colspan='3'>Single Asset Execution (BTC/USD)</td></tr>"}
        </tbody>
    </table>
</body>
</html>
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"[Report Generator] Tearsheet generated at: {filepath}")
        return filepath
