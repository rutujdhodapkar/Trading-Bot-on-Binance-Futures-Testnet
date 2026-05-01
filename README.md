# Trading Bot — Binance Futures Testnet (USDT-M)

A clean, production-structured Python CLI for placing orders on Binance Futures Testnet.
Zero fluff. Structured logging. Proper error handling. Runs in one command.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, dispatch, error norm)
│   ├── orders.py          # Order orchestration + OrderResult dataclass
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Rotating file + console logger setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   ├── market_order.log   # Sample MARKET order log
│   └── limit_order.log    # Sample LIMIT order log
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / unzip the project

```bash
cd trading_bot
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / register
3. Navigate to **API Management** → generate a new key pair
4. Copy the **API Key** and **Secret Key**
Note: I havve used demo key, (i prefer you to also use your demo key and not to use real key)

### 5. Set credentials

**Option A — environment variables (recommended):**

```bash
export BINANCE_API_KEY="your_api_key"
export BINANCE_API_SECRET="your_secret_key"
```

**Option B — `.env` file in project root:**

```
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_secret_key
```

**Option C — interactive prompt** (enter when asked on first run)

---

## How to Run

### Interactive CLI Menu (New!)

Just run `cli.py` with no arguments to launch the interactive wizard. It features guided prompts, input validation loops, and confirmations!

```bash
python cli.py
```

### Web UI

You can also place orders via the built-in Flask Web UI!

```bash
python ui.py
# Then open http://localhost:5000 in your browser
```

### CLI Command Mode

If you prefer one-liners, you can still use the traditional `argparse` commands:

**Place a MARKET order:**

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

### Place a LIMIT order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 90000
```

**Place a STOP (Stop-Limit) order:**

```bash
python cli.py place --symbol BTCUSDT --side SELL --type STOP --qty 0.001 --price 89000 --stop-price 85000
```

**Place a STOP_MARKET order:**

```bash
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 85000
```

### Check account balances

```bash
python cli.py account
```

### Help

```bash
python cli.py --help
python cli.py place --help
```

---

## Sample Output

```
  ███████╗██╗   ██╗████████╗██╗   ██╗██████╗ ███████╗
  ...
         Binance Futures Testnet  |  USDT-M

  ┌─ Order Request Summary ─────────────────────────────┐
  │  Symbol     : BTCUSDT
  │  Side       : BUY
  │  Type       : MARKET
  │  Quantity   : 0.001
  └─────────────────────────────────────────────────────┘

  ────────────────────────────────────────────────────
    Order Placed Successfully
  ────────────────────────────────────────────────────
    Order ID      : 4151832710
    Client OID    : web_kLx4mN9pQrZb2TyVsWuX
    Symbol        : BTCUSDT
    Side          : BUY
    Type          : MARKET
    Status        : FILLED
    Orig Qty      : 0.001
    Executed Qty  : 0.001
    Avg Price     : 67843.20
  ────────────────────────────────────────────────────
```

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log` (rotating, 5 MB max, 3 backups).

Log format:
```
2025-06-10T14:22:01 | INFO     | trading_bot.orders | Placing order symbol=BTCUSDT side=BUY ...
2025-06-10T14:22:02 | DEBUG    | trading_bot.client | ← HTTP 200  body={...}
```

Sample logs are in `logs/market_order.log` and `logs/limit_order.log`.

---

## Assumptions

- All orders are placed on **Binance Futures Testnet** (`https://testnet.binancefuture.com`)
- Default `timeInForce` for LIMIT orders is `GTC` (Good Till Cancelled)
- Quantity and price precision must match the symbol's trading rules (Binance will return an API error if not)
- No position sizing logic — raw quantity passed directly to the API
- Credentials are never stored in code; loaded from env or prompt

---

## Order Types Supported

We support four order types natively:
1. `MARKET` - Executes immediately at the best available price.
2. `LIMIT` - Executes at your specified limit price or better.
3. `STOP_MARKET` - Becomes a market order once the stop price is hit.
4. `STOP` (Stop-Limit) - Becomes a limit order once the stop price is hit.

---

## Tech Stack

| Layer | Tech |
|---|---|
| Language | Python 3.8+ |
| HTTP | `requests` |
| Auth | HMAC-SHA256 (stdlib `hmac`) |
| CLI | `argparse` (stdlib) |
| Logging | stdlib `logging` + `RotatingFileHandler` |

No external frameworks required beyond `requests`.
