import os
import sys
import logging
import numpy as np

# Configure rich logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.orchestrator import NexusQuantOrchestrator

def main():
    print("=" * 80)
    print(" NEXUSFOREX: UNIFIED FOREX & GOLD ALGO TRADING ENGINE ".center(80, "="))
    print(" Supported FX Pairs: EUR/USD, GBP/USD, USD/JPY, USD/CHF, USD/CAD, AUD/USD, NZD/USD, XAU/USD ")
    print(" Integrating: Chronos, TimesFM, Lag-Llama, MOIRAI, UniTS ")
    print("              TradingAgents, FinRobot, FinGPT, QuantDinger, AgenticTrading ")
    print("=" * 80)

    config_path = os.path.join(os.path.dirname(__file__), "config", "settings.yaml")
    orchestrator = NexusQuantOrchestrator(config_path)

    # Generate realistic FX price history for EUR/USD (e.g. 1.0850)
    np.random.seed(42)
    base_price = 1.0850
    price_steps = 100
    returns = np.random.normal(0.0001, 0.0030, price_steps) # Realistic FX hourly returns
    price_history = list(base_price * np.cumprod(1 + returns))

    market_matrix = {
        "EUR/USD": price_history,
        "GBP/USD": list(1.2950 * np.cumprod(1 + np.random.normal(0.0001, 0.0035, price_steps))),
        "USD/JPY": list(148.50 * np.cumprod(1 + np.random.normal(-0.0001, 0.0040, price_steps))),
        "XAU/USD": list(2510.00 * np.cumprod(1 + np.random.normal(0.0003, 0.0060, price_steps))),
        "DXY": list(102.40 * np.cumprod(1 + np.random.normal(-0.0001, 0.0025, price_steps)))
    }

    news_headlines = [
        "ECB signals potential rate pause amid European economic cooling",
        "US Non-Farm Payrolls (NFP) report beats expectations, strengthening Dollar sentiment",
        "Gold (XAU/USD) hits new local high on central bank reserve accumulation",
        "Forex volatility expands during London/New York session overlap"
    ]

    macro_data = {
        "FEDFUNDS": 4.50,
        "ECBRATE": 3.25,
        "BOERATE": 4.75,
        "BOJRATE": 0.25,
        "CPI": 2.7,
        "NFP": 215000,
        "DXY": 102.40
    }

    # Run unified Forex pipeline cycle for EUR/USD
    target_symbol = "EUR/USD"
    results = orchestrator.run_pipeline_cycle(
        symbol=target_symbol,
        price_history=price_history,
        market_matrix=market_matrix,
        news_headlines=news_headlines,
        macro_data=macro_data,
        account_balance_usd=100000.0
    )

    print("\n" + "=" * 80)
    print(" FOREX ALGO PIPELINE EXECUTION SUMMARY & AGENT REPORT ".center(80, "="))
    print("=" * 80)

    print(f"\nTarget Pair: {results['symbol']}")
    print(f"Current FX Rate: {results['current_price']:.5f}")

    print("\n1. TSFM ENSEMBLE OUTPUTS:")
    for model_key, out in results['tsfm_ensemble']['models_summary'].items():
        print(f"  - [{out['model_name']}] Specialty: {out['specialty']}")
        print(f"    Signal: {out['signal']}")

    print(f"\n  ==> TSFM Aggregated Consensus Signal: {results['tsfm_ensemble']['ensemble_signal']} (Confidence: {results['tsfm_ensemble']['consensus_confidence']*100:.1f}%)")

    print("\n2. LLM FOREX DOMAIN AGENT ANALYTICS:")
    print(f"  - [{results['llm_sentiment']['agent_name']}] (from {results['llm_sentiment']['framework_origin']})")
    print(f"    Sentiment Score: {results['llm_sentiment']['sentiment_score']:.2f} ({results['llm_sentiment']['sentiment_label']})")

    print(f"  - [{results['llm_fundamental']['agent_name']}] (from {results['llm_fundamental']['framework_origin']})")
    print(f"    Yield Diff Stance: {results['llm_fundamental']['macro_environment']} (Rate Diff: {results['llm_fundamental']['rate_differential_pct']:+.2f}%)")

    print(f"  - [{results['llm_technical']['agent_name']}] (from {results['llm_technical']['framework_origin']})")
    print(f"    RSI(14): {results['llm_technical']['rsi_14']:.1f} | MACD: {results['llm_technical']['macd_pips']:.1f} pips | ATR: {results['llm_technical']['atr_pips']:.1f} pips")

    print("\n3. CONSENSUS & DEBATE SYNTHESIS:")
    print(f"  - Framework Origin: {results['consensus_hypothesis']['framework_origin']}")
    print(f"  - Bull Case Arguments: {results['consensus_hypothesis']['stage_1_bull_arguments']}")
    print(f"  - Consensus Trade Decision: {results['consensus_hypothesis']['consensus_decision']} (Conviction: {results['consensus_hypothesis']['conviction_score']*100:.1f}%)")
    print(f"  - Rationale: {results['consensus_hypothesis']['rationale']}")

    print("\n4. RISK GOVERNANCE & FOREX LOT SIZING:")
    print(f"  - Framework Origin: {results['risk_approval']['framework_origin']}")
    print(f"  - Approval Status: {results['risk_approval']['approved']}")
    print(f"  - Allocated USD: ${results['risk_approval']['position_size_usd']:,.2f} ({results['risk_approval']['allocated_position_pct']:.2f}% of capital)")
    print(f"  - 1-Day 95% VaR: ${results['risk_approval']['var_95_1day_usd']:,.2f}")

    print("\n5. QUANTDINGER FOREX ORDER EXECUTION REPORT:")
    exec_rep = results['execution_report']
    if exec_rep.get('status') == 'FILLED':
        print(f"  - Order ID: {exec_rep['order_id']}")
        print(f"  - Action: {exec_rep['action']} {exec_rep['standard_lots']} Standard Lots ({exec_rep['symbol']}) @ {exec_rep['limit_price']:.5f}")
        print(f"  - Routing Algo: {exec_rep['routing_algo']}")
        print(f"  - Stop Loss: {exec_rep['stop_loss_price']:.5f} ({exec_rep['stop_loss_pips']} pips) | Take Profit: {exec_rep['take_profit_price']:.5f} ({exec_rep['take_profit_pips']} pips)")
        print(f"  - Execution Status: {exec_rep['status']}")
    else:
        print(f"  - Status: {exec_rep.get('status')}")
        print(f"  - Reason: {exec_rep.get('reason')}")

    print("\n" + "=" * 80)
    print(" NEXUSFOREX PIPELINE CYCLE COMPLETED SUCCESSFULLY ".center(80, "="))
    print("=" * 80)

if __name__ == "__main__":
    main()
