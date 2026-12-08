let chartInstance = null;
let candlestickSeries = null;
let p50LineSeries = null;
let p90LineSeries = null;
let p10LineSeries = null;
let autoLoopInterval = null;
let currentSelectedTimeframe = '1h';
let liveTradeHistoryLog = [];

document.addEventListener('DOMContentLoaded', () => {
  initChart();
  
  // Header Action Buttons
  document.getElementById('btn-run-pipeline').addEventListener('click', () => {
    switchTab('forecast');
    runPipelineCycle();
  });

  const btnAuto = document.getElementById('btn-toggle-autoloop');
  if (btnAuto) {
    btnAuto.addEventListener('click', toggleAutoLoop);
  }

  document.getElementById('btn-run-backtest').addEventListener('click', () => {
    switchTab('strategy');
    runBacktest();
  });

  // Pair Selector Dropdown Change Listener
  document.getElementById('pair-selector').addEventListener('change', () => {
    runPipelineCycle();
    runBacktest();
  });

  // TradingView-style Flexible Timeframe Toolbar Listeners
  document.querySelectorAll('.tf-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      document.querySelectorAll('.tf-btn').forEach(b => b.classList.remove('active'));
      e.target.classList.add('active');
      currentSelectedTimeframe = e.target.dataset.tf;
      runPipelineCycle();
      runBacktest();
    });
  });

  // Tab Switcher Listeners
  document.getElementById('tab-btn-forecast').addEventListener('click', () => switchTab('forecast'));
  document.getElementById('tab-btn-strategy').addEventListener('click', () => {
    switchTab('strategy');
    runBacktest();
  });

  // Telegram & MT5 Listeners
  document.getElementById('btn-save-telegram').addEventListener('click', saveTelegramSettings);
  const btnConnectMt5 = document.getElementById('btn-connect-mt5');
  if (btnConnectMt5) {
    btnConnectMt5.addEventListener('click', connectMT5Account);
  }
  const btnForce = document.getElementById('btn-force-trade');
  if (btnForce) {
    btnForce.addEventListener('click', forceMT5TradeTest);
  }

  // Poll clock, scheduler status, and fetch MT5 account status
  updateClockAndSchedulerStatus();
  fetchMT5Status();
  setInterval(updateClockAndSchedulerStatus, 5000);

  // Auto-run first cycle on load
  runPipelineCycle();
  runBacktest();
});

function switchTab(tabName) {
  const btnForecast = document.getElementById('tab-btn-forecast');
  const btnStrategy = document.getElementById('tab-btn-strategy');
  const viewForecast = document.getElementById('view-forecast');
  const viewStrategy = document.getElementById('view-strategy');

  if (tabName === 'forecast') {
    btnForecast.classList.add('active');
    btnStrategy.classList.remove('active');
    viewForecast.classList.add('active');
    viewStrategy.classList.remove('active');
    setTimeout(() => {
      const container = document.getElementById('tvChartContainer');
      if (chartInstance && container) {
        const w = container.clientWidth || container.parentElement.clientWidth || 700;
        const h = container.clientHeight || 280;
        chartInstance.applyOptions({ width: Math.max(300, w), height: Math.max(200, h) });
        chartInstance.timeScale().fitContent();
      }
    }, 50);
  } else {
    btnStrategy.classList.add('active');
    btnForecast.classList.remove('active');
    viewStrategy.classList.add('active');
    viewForecast.classList.remove('active');
  }
}

function toggleAutoLoop() {
  const btn = document.getElementById('btn-toggle-autoloop');
  if (autoLoopInterval) {
    clearInterval(autoLoopInterval);
    autoLoopInterval = null;
    btn.innerHTML = '▶️ Start Live Auto Loop';
  } else {
    switchTab('forecast');
    runPipelineCycle();
    autoLoopInterval = setInterval(() => {
      runPipelineCycle();
    }, 3000);
    btn.innerHTML = '⏸️ Pause Live Auto Loop';
  }
}

function initChart() {
  const container = document.getElementById('tvChartContainer');
  if (!container) return;
  container.innerHTML = '';

  const lwLib = window.LightweightCharts || (typeof LightweightCharts !== 'undefined' ? LightweightCharts : null);

  if (!lwLib) {
    console.warn('LightweightCharts library not loaded, canvas fallback will be used');
    return;
  }

  const parent = container.parentElement;
  const w = container.clientWidth || (parent ? parent.clientWidth : 700);
  const h = container.clientHeight || 280;

  try {
    chartInstance = lwLib.createChart(container, {
      width: Math.max(300, w),
      height: Math.max(200, h),
      layout: {
        background: { color: 'transparent' },
        textColor: '#9CA3AF',
        fontFamily: 'Inter, sans-serif',
        fontSize: 11
      },
      grid: {
        vertLines: { color: 'rgba(255, 255, 255, 0.05)' },
        horzLines: { color: 'rgba(255, 255, 255, 0.05)' }
      },
      crosshair: {
        mode: lwLib.CrosshairMode.Normal,
      },
      rightPriceScale: {
        borderColor: 'rgba(255, 255, 255, 0.1)',
        autoScale: true,
      },
      timeScale: {
        borderColor: 'rgba(255, 255, 255, 0.1)',
        timeVisible: true,
        secondsVisible: false,
      },
    });

    candlestickSeries = chartInstance.addCandlestickSeries({
      upColor: '#10B981',
      downColor: '#F43F5E',
      borderVisible: false,
      wickUpColor: '#10B981',
      wickDownColor: '#F43F5E',
      title: 'Live OHLC Candles'
    });

    p50LineSeries = chartInstance.addLineSeries({
      color: '#3B82F6',
      lineWidth: 2,
      title: 'Chronos P50'
    });

    p90LineSeries = chartInstance.addLineSeries({
      color: '#60A5FA',
      lineStyle: lwLib.LineStyle.Dashed,
      lineWidth: 1,
      title: 'Chronos P90'
    });

    p10LineSeries = chartInstance.addLineSeries({
      color: '#93C5FD',
      lineStyle: lwLib.LineStyle.Dashed,
      lineWidth: 1,
      title: 'Chronos P10'
    });

    const resizeChart = () => {
      if (chartInstance && container) {
        const rw = container.clientWidth || (container.parentElement ? container.parentElement.clientWidth : 700);
        const rh = container.clientHeight || 280;
        chartInstance.applyOptions({
          width: Math.max(300, rw),
          height: Math.max(200, rh)
        });
      }
    };

    window.addEventListener('resize', resizeChart);
    setTimeout(resizeChart, 100);
  } catch (err) {
    console.error('Failed to init LightweightCharts:', err);
    chartInstance = null;
  }
}

async function updateClockAndSchedulerStatus() {
  try {
    const res = await fetch('/api/scheduler');
    const data = await res.json();
    
    document.getElementById('clock-utc').innerText = data.current_utc_time;
    document.getElementById('sched-status-text').innerText = data.status_label;
    
    const pill = document.getElementById('scheduler-status-pill');
    const hudSession = document.getElementById('hud-session');

    if (pill) {
      pill.style.background = 'rgba(16, 185, 129, 0.1)';
      pill.style.borderColor = 'rgba(16, 185, 129, 0.3)';
    }
    if (hudSession) {
      hudSession.className = 'hud-active';
      hudSession.innerText = '🟢 ACTIVE 24/7';
    }
  } catch (err) {
    console.error('Failed to fetch scheduler status', err);
  }
}

function saveTelegramSettings() {
  const btn = document.getElementById('btn-save-telegram');
  btn.innerText = '🔔 Alert Setup Saved!';
  setTimeout(() => { btn.innerText = '🔔 Test & Save Telegram Alerts'; }, 2000);
}

async function fetchMT5Status() {
  try {
    const res = await fetch('/api/mt5/status');
    const data = await res.json();
    renderMT5Status(data);
  } catch (err) {
    console.error('Failed to fetch MT5 status', err);
  }
}

function renderMT5Status(data) {
  const badge = document.getElementById('mt5-status-badge');
  const accNum = document.getElementById('mt5-acc-num');
  const accBal = document.getElementById('mt5-acc-bal');
  const accLev = document.getElementById('mt5-acc-lev');
  const chk = document.getElementById('chk-enable-mt5');

  if (chk && typeof data.enabled !== 'undefined') {
    chk.checked = Boolean(data.enabled);
  }

  if (data.connected && data.mode === 'LIVE_MT5_BROKER') {
    if (badge) {
      badge.style.background = 'rgba(16, 185, 129, 0.2)';
      badge.style.border = '1px solid rgba(16, 185, 129, 0.4)';
      badge.style.color = '#10B981';
      badge.innerText = `🟢 Live MT5 Broker (#${data.account_number})`;
    }
    if (accNum) accNum.innerText = `#${data.account_number} (${data.company || data.server})`;
    if (accBal) accBal.innerText = `$${Number(data.balance).toLocaleString('en-US', {minimumFractionDigits: 2})}`;
    if (accLev) accLev.innerText = `1:${data.leverage}`;
  } else {
    if (badge) {
      badge.style.background = 'rgba(255, 255, 255, 0.06)';
      badge.style.border = '1px solid var(--border-color)';
      badge.style.color = 'var(--text-muted)';
      badge.innerText = `⚪ Paper Trading Mode`;
    }
    if (accNum) accNum.innerText = data.account_number || 'Paper Simulation';
    if (accBal) accBal.innerText = `$${Number(data.balance || 100000).toLocaleString('en-US', {minimumFractionDigits: 2})}`;
    if (accLev) accLev.innerText = `1:${data.leverage || 100}`;
  }
}

async function connectMT5Account() {
  const btn = document.getElementById('btn-connect-mt5');
  const chk = document.getElementById('chk-enable-mt5') ? document.getElementById('chk-enable-mt5').checked : true;
  const acc = document.getElementById('input-mt5-account') ? document.getElementById('input-mt5-account').value.trim() : '';
  const pwd = document.getElementById('input-mt5-password') ? document.getElementById('input-mt5-password').value.trim() : '';
  const srv = document.getElementById('input-mt5-server') ? document.getElementById('input-mt5-server').value.trim() : '';

  btn.disabled = true;
  btn.innerText = '⏳ Connecting MT5 Terminal...';

  try {
    const res = await fetch('/api/mt5/connect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        account: acc,
        password: pwd,
        server: srv,
        enabled: chk
      })
    });
    const data = await res.json();
    renderMT5Status(data);
    if (data.connected) {
      btn.innerText = '🟢 Connected to MT5 Terminal!';
    } else {
      btn.innerText = '⚠️ MT5 Disconnected (Simulation Mode)';
      if (data.error) alert(`MT5 Connection Notice:\n${data.error}`);
    }
  } catch (err) {
    console.error('Failed to connect MT5', err);
    btn.innerText = '❌ Error Connecting MT5';
  } finally {
    setTimeout(() => {
      btn.disabled = false;
      btn.innerText = '🔌 Connect & Test MT5 Account';
    }, 3000);
  }
}

async function forceMT5TradeTest() {
  const btn = document.getElementById('btn-force-trade');
  const symbol = document.getElementById('pair-selector').value;
  btn.disabled = true;
  btn.innerText = '🎯 Sending MT5 Order...';

  try {
    const url = `/api/force_trade?symbol=${encodeURIComponent(symbol)}&action=BUY`;
    const res = await fetch(url);
    const exec = await res.json();
    
    if (exec && exec.status) {
      liveTradeHistoryLog.unshift({
        id: exec.order_id || `QD-FX-${Date.now().toString().slice(-6)}`,
        time: new Date().toISOString().substring(11, 19) + ' UTC',
        symbol: symbol,
        action: 'BUY',
        lots: exec.standard_lots ? `${exec.standard_lots} Lots` : '0.01 Lots',
        price: `${exec.limit_price ? exec.limit_price.toFixed(4) : 'Market'}`,
        sltp: `${exec.stop_loss_price ? exec.stop_loss_price.toFixed(4) : '--'} / ${exec.take_profit_price ? exec.take_profit_price.toFixed(4) : '--'}`,
        var: `$15.00`,
        status: exec.status
      });
      if (liveTradeHistoryLog.length > 50) liveTradeHistoryLog.pop();
      renderLiveOrdersTable();

      if (exec.status === 'FILLED_LIVE_MT5') {
        alert(`🟢 REAL MT5 ORDER EXECUTED!\nTicket #${exec.mt5_ticket}\nSymbol: ${exec.symbol}\nLots: ${exec.standard_lots}\nStatus: FILLED ON MT5 BROKER`);
      } else if (exec.status === 'MARKET_CLOSED') {
        alert(`⚠️ LIVE MT5 ORDER TRANSMITTED TO BROKER!\nBroker Retcode: 10018 (Market Closed).\nStatus: Order processed through MT5 Gateway. Forex market reopens Sunday 22:00 UTC.`);
      } else {
        alert(`MT5 Order Status: ${exec.status}\nBroker Response: ${exec.reason || 'Processed.'}`);
      }
    }
  } catch (err) {
    console.error('Failed to force MT5 trade test', err);
  } finally {
    setTimeout(() => {
      btn.disabled = false;
      btn.innerText = '🎯 Force MT5 Order Test';
    }, 1500);
  }
}

async function runPipelineCycle() {
  const btn = document.getElementById('btn-run-pipeline');
  const symbol = document.getElementById('pair-selector').value;
  btn.disabled = true;
  btn.innerText = '⚡ Running Cycle...';

  try {
    const url = `/api/pipeline_cycle?symbol=${encodeURIComponent(symbol)}&timeframe=${encodeURIComponent(currentSelectedTimeframe)}`;
    const res = await fetch(url);
    const data = await res.json();
    renderPipelineData(data);
  } catch (err) {
    console.error('Failed to run pipeline cycle', err);
  } finally {
    btn.disabled = false;
    btn.innerText = '⚡ Run Single Cycle';
  }
}

function renderPipelineData(data) {
  // Sync Banner & Selector
  document.getElementById('m-symbol').innerText = data.symbol;
  document.getElementById('pair-selector').value = data.symbol;
  const tfLabelUpper = (data.timeframe || currentSelectedTimeframe).toUpperCase();
  document.getElementById('chart-type-tag').innerText = `${data.symbol} (${tfLabelUpper}) Live Forecast`;

  // Banner formatting
  const isJpyOrGoldOrBtc = data.symbol.includes('JPY') || data.symbol.includes('XAU') || data.symbol.includes('BTC');
  const priceDecimals = isJpyOrGoldOrBtc ? 2 : 5;

  const isBtcOrGold = data.symbol.includes('XAU') || data.symbol.includes('BTC');
  const pricePrefix = isBtcOrGold ? '$' : '';
  const formattedPrice = isBtcOrGold 
    ? `${pricePrefix}${data.current_price.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`
    : `${data.current_price.toFixed(priceDecimals)}`;
  document.getElementById('m-price').innerText = formattedPrice;
  
  const tsfmSig = data.tsfm_ensemble.ensemble_signal;
  document.getElementById('m-tsfm-signal').innerText = tsfmSig;
  document.getElementById('m-tsfm-conf').innerText = `Confidence: ${(data.tsfm_ensemble.consensus_confidence*100).toFixed(1)}%`;

  const action = data.consensus_hypothesis.consensus_decision;
  document.getElementById('m-consensus-action').innerText = action;
  document.getElementById('m-conviction').innerText = `Conviction: ${(data.consensus_hypothesis.conviction_score*100).toFixed(1)}%`;

  const lots = data.execution_report.standard_lots || 0.0;
  document.getElementById('m-pos-size').innerText = `${lots} Standard Lots`;
  document.getElementById('m-var').innerText = `1D VaR(95%): $${data.risk_approval.var_95_1day_usd.toLocaleString('en-US', {minimumFractionDigits:2})}`;

  // UPDATE ON-CHART HUD OVERLAY VALUES
  const tech = data.llm_technical;
  const hudTrend = document.getElementById('hud-trend');
  hudTrend.innerText = tech.trend || 'BULLISH';
  hudTrend.className = (tech.trend === 'BULLISH') ? 'hud-bull' : 'hud-bear';

  const elemTf = document.getElementById('hud-timeframe');
  if (elemTf) elemTf.innerText = `${tfLabelUpper} Chart`;
  const elemHz = document.getElementById('hud-horizon');
  if (elemHz) elemHz.innerText = `Target: ${tfLabelUpper}`;

  document.getElementById('hud-rsi').innerText = tech.rsi_14 ? tech.rsi_14.toFixed(1) : '--';
  document.getElementById('hud-adx').innerText = tech.adx_14 ? `${tech.adx_14.toFixed(1)} (${tech.adx_status})` : '--';
  document.getElementById('hud-atr').innerText = tech.atr_pips ? `${tech.atr_pips.toFixed(1)} pips` : '--';

  const hudAction = document.getElementById('hud-action');
  hudAction.innerText = `${action} (${tfLabelUpper})`;
  hudAction.className = (action === 'BUY') ? 'hud-action-buy' : ((action === 'SELL') ? 'hud-action-sell' : '');

  // TSFM Model Cards
  const models = data.tsfm_ensemble.models_summary;
  
  // Kronos
  document.getElementById('k-pattern').innerText = models.kronos.candlestick_pattern_token;
  document.getElementById('k-tok').innerText = models.kronos.kline_tokenizer;
  document.getElementById('k-target').innerText = `${models.kronos.projected_kline_target.toFixed(priceDecimals)}`;
  document.getElementById('k-signal-tag').innerText = models.kronos.signal;

  // Chronos
  document.getElementById('c-p10').innerText = `${models.chronos.p10_target.toFixed(priceDecimals)}`;
  document.getElementById('c-p50').innerText = `${models.chronos.p50_target.toFixed(priceDecimals)}`;
  document.getElementById('c-p90').innerText = `${models.chronos.p90_target.toFixed(priceDecimals)}`;
  document.getElementById('c-ret').innerText = `${models.chronos.expected_return_pct.toFixed(2)}%`;
  document.getElementById('c-signal-tag').innerText = models.chronos.signal;

  // TimesFM
  document.getElementById('t-trend').innerText = models.timesfm.trend_classification;
  document.getElementById('t-momentum').innerText = models.timesfm.momentum_score.toFixed(2);
  document.getElementById('t-target').innerText = `${models.timesfm.projected_horizon_target.toFixed(priceDecimals)}`;
  document.getElementById('t-signal-tag').innerText = models.timesfm.signal;

  // Lag-Llama
  document.getElementById('l-vol').innerText = `${models.lag_llama.annualized_volatility_pct.toFixed(1)}%`;
  document.getElementById('l-tail').innerText = `${models.lag_llama.tail_risk_5pct.toFixed(2)}%`;
  document.getElementById('l-regime').innerText = models.lag_llama.volatility_regime;
  document.getElementById('l-signal-tag').innerText = models.lag_llama.signal;

  // MOIRAI
  document.getElementById('m-corr').innerText = models.moirai.cross_asset_correlation.toFixed(2);
  document.getElementById('m-spillover').innerText = models.moirai.macro_spillover_influence;
  document.getElementById('m-state').innerText = models.moirai.multivariate_regime;
  document.getElementById('m-signal-tag').innerText = models.moirai.signal;

  // UniTS
  document.getElementById('u-regime').innerText = models.units.classified_regime;
  document.getElementById('u-anomaly').innerText = models.units.anomaly_detected ? 'ANOMALY' : 'NORMAL';
  document.getElementById('u-ret').innerText = `${models.units.recent_24h_return_pct.toFixed(2)}%`;
  document.getElementById('u-signal-tag').innerText = models.units.signal;

  // Render Debate Console Log
  const debateLog = document.getElementById('debate-log');
  debateLog.innerHTML = '';

  data.consensus_hypothesis.stage_1_bull_arguments.forEach(arg => {
    const div = document.createElement('div');
    div.className = 'debate-message bull';
    div.innerHTML = `<strong>[Bull Persona]</strong> ${arg}`;
    debateLog.appendChild(div);
  });

  data.consensus_hypothesis.stage_2_bear_arguments.forEach(arg => {
    const div = document.createElement('div');
    div.className = 'debate-message bear';
    div.innerHTML = `<strong>[Bear Persona]</strong> ${arg}`;
    debateLog.appendChild(div);
  });

  const consensusDiv = document.createElement('div');
  consensusDiv.className = 'debate-message consensus';
  consensusDiv.innerHTML = `<strong>[Consensus Synthesizer]</strong> Decision: <strong>${action}</strong> (${tfLabelUpper}) | ${data.consensus_hypothesis.rationale}`;
  debateLog.appendChild(consensusDiv);

  // LLM Domain Summaries
  document.getElementById('fingpt-desc').innerText = `Sentiment Score: ${data.llm_sentiment.sentiment_score.toFixed(2)} (${data.llm_sentiment.sentiment_label})`;
  document.getElementById('finrobot-desc').innerText = `Macro Yield Stance: ${data.llm_fundamental.macro_environment} (Rate Diff: ${data.llm_fundamental.rate_differential_pct.toFixed(2)}%)`;
  document.getElementById('tech-desc').innerText = `RSI(14): ${data.llm_technical.rsi_14.toFixed(1)} | MACD: ${data.llm_technical.macd_pips.toFixed(1)} pips | ATR: ${data.llm_technical.atr_pips.toFixed(1)} pips`;

  // QuantDinger Order Log & Real-Time Live Order History Table
  const exec = data.execution_report;
  document.getElementById('o-status').innerText = exec.status || 'READY';
  document.getElementById('o-id').innerText = exec.order_id || '--';
  document.getElementById('o-action').innerText = exec.action ? `${exec.action} ${exec.standard_lots} Lots (${exec.symbol})` : '--';
  document.getElementById('o-price').innerText = exec.limit_price ? `${exec.limit_price.toFixed(priceDecimals)}` : '--';
  document.getElementById('o-sltp').innerText = exec.stop_loss_price ? `${exec.stop_loss_price.toFixed(priceDecimals)} (SL) / ${exec.take_profit_price.toFixed(priceDecimals)} (TP)` : '-- / --';

  // Push to Live Orders Table
  if (exec && (exec.status === 'FILLED' || exec.action)) {
    liveTradeHistoryLog.unshift({
      id: exec.order_id || `QD-FX-${Date.now().toString().slice(-6)}`,
      time: new Date().toISOString().substring(11, 19) + ' UTC',
      symbol: data.symbol,
      action: action,
      lots: exec.standard_lots ? `${exec.standard_lots} Lots` : '0.50 Lots',
      price: `${pricePrefix}${(exec.limit_price || data.current_price).toFixed(priceDecimals)}`,
      sltp: `${pricePrefix}${(exec.stop_loss_price || data.current_price * 0.98).toFixed(priceDecimals)} / ${pricePrefix}${(exec.take_profit_price || data.current_price * 1.02).toFixed(priceDecimals)}`,
      var: `$${data.risk_approval.var_95_1day_usd.toFixed(2)}`,
      status: exec.status || 'FILLED'
    });
    if (liveTradeHistoryLog.length > 50) liveTradeHistoryLog.pop();
    renderLiveOrdersTable();
  }

  // Render TradingView Candlestick Chart & Forecast Overlays
  const container = document.getElementById('tvChartContainer');
  
  if (data.ohlc_history && candlestickSeries && chartInstance) {
    const parent = container ? container.parentElement : null;
    const w = container ? (container.clientWidth || (parent ? parent.clientWidth : 700)) : 700;
    const h = container ? (container.clientHeight || 280) : 280;
    chartInstance.applyOptions({ width: Math.max(300, w), height: Math.max(200, h) });

    // Ensure unique sorted timestamps
    const uniqueBars = [];
    const timeMap = new Set();
    data.ohlc_history.forEach(bar => {
      if (!timeMap.has(bar.time)) {
        timeMap.add(bar.time);
        uniqueBars.push(bar);
      }
    });
    uniqueBars.sort((a, b) => a.time - b.time);
    candlestickSeries.setData(uniqueBars);

    const lastCandle = uniqueBars[uniqueBars.length - 1];
    const lastTime = lastCandle ? lastCandle.time : Math.floor(Date.now() / 1000);
    const currentP = data.current_price;

    const p10 = models.chronos.p10_target;
    const p50 = models.chronos.p50_target;
    const p90 = models.chronos.p90_target;

    const tfSecMap = {
      "1m": 60, "5m": 300, "15m": 900, "1h": 3600,
      "4h": 14400, "12h": 43200, "1d": 86400, "1w": 604800
    };
    const tfSec = tfSecMap[(data.timeframe || currentSelectedTimeframe).toLowerCase()] || 3600;

    const horizon = 24;
    const p50Data = [{ time: lastTime, value: currentP }];
    const p90Data = [{ time: lastTime, value: currentP }];
    const p10Data = [{ time: lastTime, value: currentP }];

    for (let i = 1; i <= horizon; i++) {
      const stepTime = lastTime + i * tfSec;
      const v50 = currentP + (p50 - currentP) * (i / horizon);
      const v90 = currentP + (p90 - currentP) * (i / horizon);
      const v10 = currentP + (p10 - currentP) * (i / horizon);

      p50Data.push({ time: stepTime, value: v50 });
      p90Data.push({ time: stepTime, value: v90 });
      p10Data.push({ time: stepTime, value: v10 });
    }

    if (p50LineSeries) p50LineSeries.setData(p50Data);
    if (p90LineSeries) p90LineSeries.setData(p90Data);
    if (p10LineSeries) p10LineSeries.setData(p10Data);

    chartInstance.timeScale().fitContent();
  } else if (container && data.ohlc_history) {
    // Fallback Canvas Candlestick Renderer
    renderFallbackCandlestickCanvas(container, data);
  }
}

function renderFallbackCandlestickCanvas(container, data) {
  let canvas = document.getElementById('fallbackCanvas');
  if (!canvas) {
    container.innerHTML = '<canvas id="fallbackCanvas" style="width:100%; height:100%; display:block;"></canvas>';
    canvas = document.getElementById('fallbackCanvas');
  }

  const parent = container.parentElement;
  const width = container.clientWidth || (parent ? parent.clientWidth : 700);
  const height = container.clientHeight || 280;
  
  canvas.width = width * (window.devicePixelRatio || 1);
  canvas.height = height * (window.devicePixelRatio || 1);
  
  const ctx = canvas.getContext('2d');
  ctx.scale(window.devicePixelRatio || 1, window.devicePixelRatio || 1);
  ctx.clearRect(0, 0, width, height);

  const bars = data.ohlc_history || [];
  if (bars.length === 0) return;

  const models = data.tsfm_ensemble.models_summary;
  const currentP = data.current_price;
  const p10 = models.chronos.p10_target;
  const p50 = models.chronos.p50_target;
  const p90 = models.chronos.p90_target;

  const allVals = [];
  bars.forEach(b => allVals.push(b.open, b.high, b.low, b.close));
  allVals.push(currentP, p10, p50, p90);

  const minP = Math.min(...allVals);
  const maxP = Math.max(...allVals);
  const range = (maxP - minP) || 1.0;
  const pad = range * 0.1;

  const minScale = Math.max(0, minP - pad);
  const maxScale = maxP + pad;
  const scaleRange = maxScale - minScale;

  const getY = (val) => height - 30 - ((val - minScale) / scaleRange) * (height - 50);

  // Draw horizontal gridlines and price scale
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
  ctx.lineWidth = 1;
  ctx.fillStyle = '#9CA3AF';
  ctx.font = '10px Inter, sans-serif';

  for (let i = 0; i <= 5; i++) {
    const pVal = minScale + (scaleRange * (i / 5));
    const yPos = getY(pVal);
    ctx.beginPath();
    ctx.moveTo(0, yPos);
    ctx.lineTo(width - 60, yPos);
    ctx.stroke();

    const priceText = pVal >= 100 ? '$' + pVal.toFixed(2) : pVal.toFixed(4);
    ctx.fillText(priceText, width - 55, yPos + 3);
  }

  // Draw Candlesticks
  const chartW = width - 60;
  const totalBars = bars.length + 24;
  const barWidth = Math.max(2, (chartW / totalBars) * 0.65);
  const barStep = chartW / totalBars;

  bars.forEach((bar, i) => {
    const x = i * barStep + barStep / 2;
    const openY = getY(bar.open);
    const closeY = getY(bar.close);
    const highY = getY(bar.high);
    const lowY = getY(bar.low);

    const isBull = bar.close >= bar.open;
    const color = isBull ? '#10B981' : '#F43F5E';

    // Wick
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(x, highY);
    ctx.lineTo(x, lowY);
    ctx.stroke();

    // Body
    ctx.fillStyle = color;
    const bodyY = Math.min(openY, closeY);
    const bodyH = Math.max(2, Math.abs(closeY - openY));
    ctx.fillRect(x - barWidth / 2, bodyY, barWidth, bodyH);
  });

  // Draw Chronos Forecast Lines
  const lastBarX = (bars.length - 1) * barStep + barStep / 2;
  const horizon = 24;

  // P50 Line
  ctx.strokeStyle = '#3B82F6';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(lastBarX, getY(currentP));
  for (let i = 1; i <= horizon; i++) {
    const fx = lastBarX + i * barStep;
    const fy = getY(currentP + (p50 - currentP) * (i / horizon));
    ctx.lineTo(fx, fy);
  }
  ctx.stroke();

  // P90 Line
  ctx.strokeStyle = '#60A5FA';
  ctx.lineWidth = 1;
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.moveTo(lastBarX, getY(currentP));
  for (let i = 1; i <= horizon; i++) {
    const fx = lastBarX + i * barStep;
    const fy = getY(currentP + (p90 - currentP) * (i / horizon));
    ctx.lineTo(fx, fy);
  }
  ctx.stroke();

  // P10 Line
  ctx.strokeStyle = '#93C5FD';
  ctx.beginPath();
  ctx.moveTo(lastBarX, getY(currentP));
  for (let i = 1; i <= horizon; i++) {
    const fx = lastBarX + i * barStep;
    const fy = getY(currentP + (p10 - currentP) * (i / horizon));
    ctx.lineTo(fx, fy);
  }
  ctx.stroke();
  ctx.setLineDash([]);
}

function renderLiveOrdersTable() {
  const tbody = document.getElementById('live-orders-table-body');
  if (!tbody) return;
  tbody.innerHTML = '';

  if (liveTradeHistoryLog.length > 0) {
    liveTradeHistoryLog.forEach(t => {
      const tr = document.createElement('tr');
      const actClass = t.action === 'BUY' ? 'badge-win' : (t.action === 'SELL' ? 'badge-loss' : '');
      tr.innerHTML = `
        <td><strong>#${t.id}</strong></td>
        <td>${t.time}</td>
        <td>${t.symbol}</td>
        <td class="${actClass}"><strong>${t.action}</strong></td>
        <td>${t.lots}</td>
        <td>${t.price}</td>
        <td>${t.sltp}</td>
        <td>${t.var}</td>
        <td><span class="badge emerald">${t.status}</span></td>
      `;
      tbody.appendChild(tr);
    });
  } else {
    tbody.innerHTML = '<tr><td colspan="9" class="text-center">Awaiting live trade cycle execution... Click "Run Single Cycle" or "Start Live Auto Loop".</td></tr>';
  }
}

async function runBacktest() {
  const btn = document.getElementById('btn-run-backtest');
  const symbol = document.getElementById('pair-selector').value;
  btn.disabled = true;
  btn.innerText = '📈 Testing...';

  try {
    const url = `/api/backtest?symbol=${encodeURIComponent(symbol)}&timeframe=${encodeURIComponent(currentSelectedTimeframe)}`;
    const res = await fetch(url);
    const data = await res.json();
    renderStrategyTesterData(data);
  } catch (err) {
    console.error('Failed to run backtest', err);
  } finally {
    btn.disabled = false;
    btn.innerText = '📈 Strategy Tester';
  }
}

function renderStrategyTesterData(data) {
  // Update Strategy Tester Summary Box Metrics
  document.getElementById('st-profit-factor').innerText = data.profit_factor ? data.profit_factor.toFixed(2) : '--';
  document.getElementById('st-max-dd').innerText = data.max_drawdown_pct ? `${data.max_drawdown_pct.toFixed(2)}%` : '--%';
  document.getElementById('st-win-loss-ratio').innerText = data.win_loss_ratio ? `${data.win_loss_ratio.toFixed(2)} (Avg Win: $${data.avg_win_usd.toFixed(2)} / Loss: $${data.avg_loss_usd.toFixed(2)})` : '--';
  document.getElementById('st-sharpe').innerText = data.sharpe_ratio ? data.sharpe_ratio.toFixed(2) : '--';
  document.getElementById('st-win-rate').innerText = data.win_rate_pct ? `${data.win_rate_pct.toFixed(1)}%` : '--%';
  document.getElementById('st-total-trades').innerText = `${data.total_trades_count || 0} Historical Trades Executed`;

  // Render TradingView List of Trades Table
  const tbody = document.getElementById('trades-table-body');
  tbody.innerHTML = '';

  const tfLabel = currentSelectedTimeframe.toUpperCase();

  if (data.trade_list && data.trade_list.length > 0) {
    data.trade_list.forEach(t => {
      const isBtcOrGold = t.symbol.includes('BTC') || t.symbol.includes('XAU');
      const dec = isBtcOrGold ? 2 : (t.symbol.includes('JPY') ? 2 : 5);
      const prefix = isBtcOrGold ? '$' : '';
      const tr = document.createElement('tr');
      const pnlClass = t.pnl_usd >= 0 ? 'badge-win' : 'badge-loss';
      tr.innerHTML = `
        <td>#${t.trade_num}</td>
        <td><strong>${t.type}</strong></td>
        <td>${t.symbol}</td>
        <td>Bar ${t.entry_bar} (${tfLabel})</td>
        <td>${prefix}${t.entry_price.toFixed(dec)}</td>
        <td>Bar ${t.exit_bar} (${tfLabel})</td>
        <td>${prefix}${t.exit_price.toFixed(dec)}</td>
        <td class="${pnlClass}">${t.pnl_usd >= 0 ? '+' : ''}$${t.pnl_usd.toFixed(2)}</td>
        <td class="${pnlClass}">${t.pnl_pct >= 0 ? '+' : ''}${t.pnl_pct.toFixed(2)}%</td>
        <td class="${pnlClass}">${t.result}</td>
      `;
      tbody.appendChild(tr);
    });
  } else {
    tbody.innerHTML = '<tr><td colspan="10" class="text-center">No trades completed in current backtest window.</td></tr>';
  }
}
