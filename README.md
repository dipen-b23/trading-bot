# Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI for placing orders on the **Binance Futures Testnet (USDT-M)**.

---

## Features

-  **Market** and **Limit** orders (core requirement)
-  **Stop-Market** orders (bonus order type)
-  Both **BUY** and **SELL** sides
-  **argparse** CLI with full input validation
-  Structured logging to file (DEBUG) and console (WARNING+)
-  Layered architecture: `client.py` → `orders.py` → `cli.py`
-  Graceful error handling (API errors, network failures, bad input)
-  `.env` support for credentials

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signs requests, handles HTTP)
│   ├── orders.py          # Order builders + response formatter
│   ├── validators.py      # Input validation (raises ValidationError)
│   └── logging_config.py  # Structured file + console logger
├── cli.py                 # Argparse CLI entry point
├── logs/                  # Auto-created; log files written here
├── .env.example           # Copy to .env and fill credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / register (GitHub OAuth is fastest)
3. Go to **API Management** → **Create API**
4. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
.env
# Edit .env and paste your API key and secret
```

---

## Usage

### Place a MARKET order

```bash
# Buy 0.01 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01

# Sell 0.1 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --qty 0.1
```

### Place a LIMIT order

```bash
# Sell 0.01 BTC with a limit at $68,000
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.01 --price 68000

# Buy 0.05 ETH with a limit at $3,050 (IOC time-in-force)
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --qty 0.05 --price 3050 --tif IOC
```

### Check account balances

```bash
python cli.py account
```

### Full help

```bash
python cli.py --help
python cli.py place --help
```

---

## Example Output

```
┌─ ORDER REQUEST ────────────────────────────────
│  Symbol     : BTCUSDT
│  Side       : BUY
│  Type       : MARKET
│  Quantity   : 0.01
└────────────────────────────────────────────────
────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────
  Order ID    : 4751839201
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Orig Qty    : 0.01
  Exec Qty    : 0.01
  Avg Price   : 67423.50
  Time in F.  : GTC
  Created At  : 1745481121521
────────────────────────────────────────────────

  Order 4751839201 placed — status: FILLED
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log` automatically.

- **File**: DEBUG level — full request/response detail
- **Console**: WARNING level — only errors shown

---

## Assumptions

- Only **USDT-M** (linear) futures contracts are supported.
- Quantity precision depends on the symbol's lot-size filter. If Binance rejects with code `-1111`, reduce precision (e.g. `0.001` → `0.001`).
- The `.env` file is gitignored by default — never commit real credentials.
- Testnet account must have USDT balance. Use the [testnet faucet](https://testnet.binancefuture.com) to top up.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing API key/secret | Clear message + `sys.exit(1)` |
| Invalid CLI input | `ValidationError` printed, exits cleanly |
| Binance API error (e.g. -1111) | Code + message printed, logged |
| Network / timeout | Friendly error, logged |
| Unexpected exception | Full traceback in log, short message to console |
