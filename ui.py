"""
Lightweight Flask UI for the Trading Bot.
Run: python ui.py
Open: http://localhost:5000
"""

from __future__ import annotations
import os
import sys
from flask import Flask, request, jsonify, render_template_string

sys.path.insert(0, os.path.dirname(__file__))
from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.orders import OrderManager
from bot.logging_config import setup_logging, get_logger

setup_logging("DEBUG")
logger = get_logger("ui")
app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>FUTURE — Trading Terminal</title>
<link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Barlow:wght@300;400;600;700&display=swap" rel="stylesheet"/>
<style>
  :root {
    --bg: #080c10;
    --panel: #0d1117;
    --border: #1c2a1e;
    --green: #00ff88;
    --red: #ff3a5c;
    --dim: #3a4a3e;
    --text: #c8d8c8;
    --muted: #4a6a4e;
    --glow: 0 0 20px rgba(0,255,136,0.15);
  }
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Barlow', sans-serif;
    font-weight: 300;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 2rem;
    background-image:
      radial-gradient(ellipse at 20% 50%, rgba(0,255,136,0.03) 0%, transparent 60%),
      repeating-linear-gradient(0deg, transparent, transparent 40px, rgba(0,255,136,0.015) 40px, rgba(0,255,136,0.015) 41px),
      repeating-linear-gradient(90deg, transparent, transparent 40px, rgba(0,255,136,0.015) 40px, rgba(0,255,136,0.015) 41px);
  }
  header {
    text-align: center;
    margin-bottom: 2.5rem;
  }
  header .logo {
    font-family: 'Share Tech Mono', monospace;
    font-size: 2.2rem;
    color: var(--green);
    letter-spacing: 0.3em;
    text-shadow: 0 0 30px rgba(0,255,136,0.5);
  }
  header .sub {
    font-size: 0.75rem;
    letter-spacing: 0.25em;
    color: var(--muted);
    margin-top: 0.3rem;
    text-transform: uppercase;
  }

  .terminal {
    width: 100%;
    max-width: 520px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 4px;
    overflow: hidden;
    box-shadow: var(--glow), 0 40px 80px rgba(0,0,0,0.6);
  }
  .terminal-bar {
    background: #0a1010;
    padding: 0.6rem 1rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    border-bottom: 1px solid var(--border);
  }
  .dot { width:10px; height:10px; border-radius:50%; }
  .dot.r { background:#ff3a5c44; border: 1px solid #ff3a5c88; }
  .dot.y { background:#ffaa0044; border: 1px solid #ffaa0088; }
  .dot.g { background:#00ff8844; border: 1px solid #00ff8888; }
  .terminal-title {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.7rem;
    color: var(--muted);
    margin-left: auto;
    letter-spacing: 0.1em;
  }

  .form-body { padding: 1.8rem; }

  .field { margin-bottom: 1.2rem; }
  label {
    display: block;
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 0.4rem;
  }
  input, select {
    width: 100%;
    background: #060a08;
    border: 1px solid var(--dim);
    border-radius: 3px;
    color: var(--green);
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.9rem;
    padding: 0.6rem 0.8rem;
    outline: none;
    transition: border-color 0.2s, box-shadow 0.2s;
  }
  input:focus, select:focus {
    border-color: var(--green);
    box-shadow: 0 0 0 2px rgba(0,255,136,0.08);
  }
  select option { background: #0d1117; }

  .row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }

  .side-toggle {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.5rem;
  }
  .side-btn {
    padding: 0.6rem;
    border: 1px solid var(--dim);
    border-radius: 3px;
    background: transparent;
    color: var(--muted);
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.85rem;
    letter-spacing: 0.15em;
    cursor: pointer;
    transition: all 0.15s;
    text-align: center;
  }
  .side-btn.buy.active  { border-color: var(--green); color: var(--green); background: rgba(0,255,136,0.06); box-shadow: 0 0 12px rgba(0,255,136,0.1); }
  .side-btn.sell.active { border-color: var(--red);   color: var(--red);   background: rgba(255,58,92,0.06);  box-shadow: 0 0 12px rgba(255,58,92,0.1); }
  .side-btn:hover { opacity: 0.85; }

  #price-field { transition: opacity 0.2s; }
  #price-field.hidden { opacity: 0.3; pointer-events: none; }
  #stop-field { transition: opacity 0.2s; }
  #stop-field.hidden { opacity: 0.3; pointer-events: none; }

  .divider { height:1px; background: var(--border); margin: 1.4rem 0; }

  .creds { margin-bottom: 1.2rem; }
  .creds-toggle {
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    color: var(--muted);
    text-transform: uppercase;
    cursor: pointer;
    user-select: none;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .creds-toggle::before { content: '▶'; font-size: 0.55rem; transition: transform 0.2s; }
  .creds-toggle.open::before { transform: rotate(90deg); }
  .creds-body { display: none; margin-top: 0.8rem; }
  .creds-body.open { display: block; }

  .submit-btn {
    width: 100%;
    padding: 0.85rem;
    background: transparent;
    border: 1px solid var(--green);
    color: var(--green);
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.9rem;
    letter-spacing: 0.3em;
    cursor: pointer;
    border-radius: 3px;
    transition: all 0.2s;
    text-transform: uppercase;
    position: relative;
    overflow: hidden;
  }
  .submit-btn:hover {
    background: rgba(0,255,136,0.08);
    box-shadow: 0 0 20px rgba(0,255,136,0.2);
  }
  .submit-btn:active { transform: scale(0.99); }
  .submit-btn.loading { opacity: 0.6; pointer-events: none; }
  .submit-btn.sell-mode { border-color: var(--red); color: var(--red); }
  .submit-btn.sell-mode:hover { background: rgba(255,58,92,0.08); box-shadow: 0 0 20px rgba(255,58,92,0.2); }

  #result {
    margin-top: 1.4rem;
    padding: 1rem;
    border-radius: 3px;
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.78rem;
    line-height: 1.8;
    white-space: pre-wrap;
    display: none;
    border: 1px solid;
    animation: fadeIn 0.3s ease;
  }
  #result.success { border-color: rgba(0,255,136,0.3); background: rgba(0,255,136,0.04); color: var(--green); }
  #result.error   { border-color: rgba(255,58,92,0.3);  background: rgba(255,58,92,0.04);  color: var(--red); }

  @keyframes fadeIn { from { opacity:0; transform:translateY(4px); } to { opacity:1; transform:none; } }

  .ticker {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.65rem;
    color: var(--muted);
    text-align: center;
    margin-top: 1.5rem;
    letter-spacing: 0.1em;
  }
  .ticker span { color: var(--green); }
</style>
</head>
<body>

<header>
  <div class="logo">FUTURE</div>
  <div class="sub">Binance Futures Testnet &nbsp;·&nbsp; USDT-M</div>
</header>

<div class="terminal">
  <div class="terminal-bar">
    <div class="dot r"></div><div class="dot y"></div><div class="dot g"></div>
    <div class="terminal-title">ORDER TERMINAL v1.0</div>
  </div>

  <div class="form-body">

    <!-- Credentials -->
    <div class="creds">
      <div class="creds-toggle" id="credsToggle">API Credentials</div>
      <div class="creds-body" id="credsBody">
        <div class="field" style="margin-top:0.8rem">
          <label>API Key</label>
          <input type="password" id="apiKey" placeholder="Testnet API key"/>
        </div>
        <div class="field">
          <label>API Secret</label>
          <input type="password" id="apiSecret" placeholder="Testnet API secret"/>
        </div>
      </div>
    </div>

    <div class="divider"></div>

    <!-- Side -->
    <div class="field">
      <label>Side</label>
      <div class="side-toggle">
        <div class="side-btn buy active" id="buyBtn" onclick="setSide('BUY')">BUY</div>
        <div class="side-btn sell" id="sellBtn" onclick="setSide('SELL')">SELL</div>
      </div>
    </div>

    <!-- Symbol + Type -->
    <div class="row">
      <div class="field">
        <label>Symbol</label>
        <input type="text" id="symbol" value="BTCUSDT" placeholder="BTCUSDT"/>
      </div>
      <div class="field">
        <label>Order Type</label>
        <select id="orderType" onchange="onTypeChange()">
          <option value="MARKET">MARKET</option>
          <option value="LIMIT">LIMIT</option>
          <option value="STOP_MARKET">STOP_MARKET</option>
          <option value="STOP">STOP (Limit)</option>
        </select>
      </div>
    </div>

    <!-- Qty + Price -->
    <div class="row">
      <div class="field">
        <label>Quantity</label>
        <input type="number" id="qty" placeholder="0.001" step="0.001"/>
      </div>
      <div class="field hidden" id="price-field">
        <label>Limit Price</label>
        <input type="number" id="price" placeholder="90000"/>
      </div>
    </div>

    <!-- Stop Price -->
    <div class="field hidden" id="stop-field">
      <label>Stop Price</label>
      <input type="number" id="stopPrice" placeholder="85000"/>
    </div>

    <!-- Submit -->
    <button class="submit-btn" id="submitBtn" onclick="placeOrder()">
      EXECUTE ORDER
    </button>

    <!-- Result -->
    <div id="result"></div>

  </div>
</div>

<div class="ticker">testnet &nbsp;·&nbsp; <span>LIVE</span> &nbsp;·&nbsp; no real funds at risk</div>

<script>
  let currentSide = 'BUY';

  // Creds toggle
  document.getElementById('credsToggle').onclick = function() {
    this.classList.toggle('open');
    document.getElementById('credsBody').classList.toggle('open');
  };
  // Open by default
  document.getElementById('credsToggle').classList.add('open');
  document.getElementById('credsBody').classList.add('open');

  function setSide(s) {
    currentSide = s;
    document.getElementById('buyBtn').classList.toggle('active', s === 'BUY');
    document.getElementById('sellBtn').classList.toggle('active', s === 'SELL');
    const btn = document.getElementById('submitBtn');
    btn.classList.toggle('sell-mode', s === 'SELL');
    btn.textContent = s === 'BUY' ? 'EXECUTE BUY' : 'EXECUTE SELL';
  }

  function onTypeChange() {
    const t = document.getElementById('orderType').value;
    document.getElementById('price-field').classList.toggle('hidden', t !== 'LIMIT' && t !== 'STOP');
    document.getElementById('stop-field').classList.toggle('hidden', t !== 'STOP_MARKET' && t !== 'STOP');
  }

  async function placeOrder() {
    const btn = document.getElementById('submitBtn');
    const result = document.getElementById('result');
    result.style.display = 'none';
    btn.classList.add('loading');
    btn.textContent = 'EXECUTING...';

    const payload = {
      api_key:    document.getElementById('apiKey').value.trim(),
      api_secret: document.getElementById('apiSecret').value.trim(),
      symbol:     document.getElementById('symbol').value.trim(),
      side:       currentSide,
      order_type: document.getElementById('orderType').value,
      qty:        document.getElementById('qty').value,
      price:      document.getElementById('price').value || null,
      stop_price: document.getElementById('stopPrice').value || null,
    };

    try {
      const resp = await fetch('/api/order', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await resp.json();

      const reqSummary = 
        `ORDER REQUEST SUMMARY\n` +
        `─────────────────────────\n` +
        `SYMBOL     : ${payload.symbol}\n` +
        `SIDE       : ${payload.side}\n` +
        `TYPE       : ${payload.order_type}\n` +
        `QTY        : ${payload.qty}\n` +
        (payload.price ? `LMT PRICE  : ${payload.price}\n` : '') +
        (payload.stop_price ? `STOP PRICE : ${payload.stop_price}\n` : '');

      result.style.display = 'block';
      if (data.success) {
        result.className = 'success';
        result.innerText =
          reqSummary + `\n` +
          `ORDER RESPONSE DETAILS\n` +
          `─────────────────────────\n` +
          `ORDER ID   : ${data.order_id}\n` +
          `STATUS     : ${data.status}\n` +
          `EXEC QTY   : ${data.executed_qty}\n` +
          (data.avg_price && parseFloat(data.avg_price) > 0 ? `AVG PRICE  : ${data.avg_price}\n` : '') +
          `\n` +
          `[SUCCESS: ORDER PLACED]`;
      } else {
        result.className = 'error';
        result.innerText = 
          reqSummary + `\n` +
          `[FAILURE: ORDER FAILED]\n` +
          `ERROR      : ${data.error}`;
      }
    } catch(e) {
      result.style.display = 'block';
      result.className = 'error';
      result.innerText = `[NETWORK ERROR]\n${e.message}`;
    }

    btn.classList.remove('loading');
    setSide(currentSide);
  }
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/order", methods=["POST"])
def api_order():
    data = request.json or {}
    
    # Log incoming request, excluding sensitive secrets
    safe_data = {k: v for k, v in data.items() if 'secret' not in k.lower()}
    logger.info("Incoming order request: %s", safe_data)

    api_key    = data.get("api_key", "").strip()
    api_secret = data.get("api_secret", "").strip()

    if not api_key or not api_secret:
        msg = "API key and secret are required."
        logger.warning("Invalid input: %s", msg)
        return jsonify({"success": False, "error": msg})

    try:
        client  = BinanceFuturesClient(api_key, api_secret)
        manager = OrderManager(client)
        result  = manager.place(
            symbol     = data.get("symbol", ""),
            side       = data.get("side", ""),
            order_type = data.get("order_type", ""),
            quantity   = data.get("qty", 0),
            price      = data.get("price") or None,
            stop_price = data.get("stop_price") or None,
        )
        
        if result.success:
            logger.info("Order successful. Order ID: %s", result.order_id)
        else:
            logger.error("Order failed: %s", result.error)
            
    except BinanceAPIError as exc:
        logger.error("Binance API error: %s", exc)
        return jsonify({"success": False, "error": str(exc)})
    except (ConnectionError, TimeoutError) as exc:
        logger.error("Network failure: %s", exc)
        return jsonify({"success": False, "error": f"Network error: {exc}"})
    except ValueError as exc:
        logger.warning("Invalid input: %s", exc)
        return jsonify({"success": False, "error": str(exc)})
    except Exception as exc:
        logger.exception("Unexpected error during order placement")
        return jsonify({"success": False, "error": str(exc)})

    return jsonify({
        "success":      result.success,
        "order_id":     result.order_id,
        "symbol":       result.symbol,
        "side":         result.side,
        "order_type":   result.order_type,
        "status":       result.status,
        "orig_qty":     result.orig_qty,
        "executed_qty": result.executed_qty,
        "avg_price":    result.avg_price,
        "price":        result.price,
        "error":        result.error,
    })


if __name__ == "__main__":
    print("\n  FUTURE Trading Terminal")
    print("  Open http://localhost:5000\n")
    app.run(debug=False, port=5000)
