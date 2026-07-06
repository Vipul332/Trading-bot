# Trading Bot — Binance Futures Testnet (USDT-M)

A production-style Python CLI application for placing **MARKET** and **LIMIT**
orders (**BUY**/**SELL**) on the [Binance Futures Testnet](https://testnet.binancefuture.com).

Built with a clean, layered architecture: validation, business logic, API
transport, logging, and presentation are all separated into their own
modules — nothing is crammed into a single script.

---

## 1. Project Overview

This bot connects to Binance's USDT-M Futures **Testnet** (not real funds)
and lets you submit orders straight from the command line. It focuses on:

- Correctness — every input is validated before any network call.
- Reliability — retries with backoff, timeouts, and no unhandled exceptions.
- Observability — every request/response/error is logged to rotating files.
- Clean code — type hints, docstrings, small functions, no duplication.

---

## 2. Features

- ✅ MARKET and LIMIT orders, for both BUY and SELL
- ✅ Strict input validation with friendly error messages
- ✅ HMAC-SHA256 request signing (no third-party Binance SDK dependency)
- ✅ Automatic retry with exponential backoff on network failures
- ✅ Configurable request timeout
- ✅ Rotating log files, separated by concern (`trading_bot`, `market_order`, `limit_order`)
- ✅ Rich-powered console UI: tables, spinners, color-coded success/error panels
- ✅ Full unit test suite (validators + order service) using `pytest`
- ✅ No hardcoded credentials — everything comes from `.env`

---

## 3. Folder Structure

```
trading_bot/
│
├── bot/
│   ├── __init__.py
│   ├── config.py          -> Loads and validates environment variables
│   ├── client.py          -> Signed HTTP client for Binance Futures Testnet
│   ├── orders.py          -> Business logic: place_market_order / place_limit_order
│   ├── validators.py      -> Symbol / side / type / quantity / price validation
│   ├── exceptions.py      -> Custom exception hierarchy
│   ├── logger.py          -> Rotating log configuration
│   ├── formatter.py       -> Rich console output (tables, panels, spinner)
│   ├── utils.py           -> Signing, timestamps, small helpers
│   └── constants.py       -> Centralized constants (endpoints, limits, etc.)
│
├── logs/
│   ├── trading_bot.log    -> Every log record from the whole app
│   ├── market_order.log   -> Records from MARKET order placement only
│   └── limit_order.log    -> Records from LIMIT order placement only
│
├── tests/
│   ├── test_validators.py
│   └── test_orders.py
│
├── screenshots/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── cli.py                 -> Thin entry point: parse args -> validate -> call service -> print
```

---

## 4. Installation

### 4.1 Clone / copy the project

```bash
cd trading_bot
```

### 4.2 Create a virtual environment

```bash
python3 -m venv venv

# Activate it
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 4.3 Install requirements

```bash
pip install -r requirements.txt
```

### 4.4 Set up your `.env` file

```bash
cp .env.example .env
```

Then open `.env` and fill in your credentials:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
BASE_URL=https://testnet.binancefuture.com
```

> ⚠️ Never commit your real `.env` file. It is already excluded via `.gitignore`.

### 4.5 How to obtain Binance Testnet API keys

1. Go to https://testnet.binancefuture.com
2. Log in using a GitHub account (no real Binance account required).
3. Once logged in, locate the **API Key** section on the dashboard.
4. Generate a new API Key/Secret pair.
5. Copy both values into your `.env` file as shown above.
6. The testnet gives you virtual USDT funds automatically — no real money is involved.

---

## 5. Running the Bot

### 5.1 Market Order Example

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### 5.2 Limit Order Example

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 105000
```

### 5.3 Expected Output (success)

```
──────────────────── Trading Bot ────────────────────
   Request Summary
┌──────────┬─────────┐
│ Symbol   │ BTCUSDT │
│ Side     │ BUY     │
│ Type     │ MARKET  │
│ Quantity │ 0.001   │
└──────────┴─────────┘
Sending order...
╭──────── Order Placed Successfully ────────╮
│ Order ID          123456789               │
│ Status            FILLED                  │
│ Executed Qty      0.001                   │
│ Average Price     65000.10                │
│ Client Order ID   abc123xyz               │
│ Timestamp         1735689600000           │
╰────────────────────────────────────────────╯
```

### 5.4 Expected Output (failure)

```
╭──────── Failed to Place Order ────────╮
│ Reason           Insufficient balance │
│ API Error Code   -2019                │
│ HTTP Status      400                  │
╰────────────────────────────────────────╯
```

---

## 6. Log File Explanation

| File | Purpose |
|---|---|
| `logs/trading_bot.log` | Every log record from the entire application (requests, responses, validation errors, exceptions). |
| `logs/market_order.log` | Only records related to MARKET order placement. |
| `logs/limit_order.log` | Only records related to LIMIT order placement. |

Each log line follows this format:

```
<timestamp> <LEVEL> <module> <function> <message>
```

Example:

```
2025-01-01 12:20:30 INFO orders place_market_order Placing MARKET order: symbol=BTCUSDT side=BUY quantity=0.001
```

Logs rotate automatically once a file reaches 5 MB, keeping up to 5 backups
per file (`RotatingFileHandler`), so disk usage stays bounded during long-running use.

---

## 7. Error Handling

The application never lets a raw stack trace reach the user. Every failure
path is mapped to a friendly, actionable message:

| Scenario | Handling |
|---|---|
| Invalid symbol | Validation error before any network call |
| Negative/zero quantity | Validation error before any network call |
| Wrong side / order type | Validation error before any network call |
| Missing price on LIMIT order | Validation error before any network call |
| Authentication failure (bad API key/secret) | Caught as `AuthenticationError`, shown as a red panel |
| HTTP / Binance API errors | Caught as `BinanceAPIError`, includes API error code + HTTP status |
| Timeout | Retried automatically, then reported as `NetworkError` |
| Connection error | Retried automatically, then reported as `NetworkError` |
| Any unexpected exception | Caught at the top level, logged with full traceback to `trading_bot.log`, user sees a generic friendly message |

---

## 8. Running Tests

```bash
pytest tests/ -v
```

Tests cover:

- All validators (`validate_symbol`, `validate_side`, `validate_order_type`, `validate_quantity`, `validate_price`, `validate_order_request`)
- `OrderService.place_market_order`, `place_limit_order`, and dispatch logic, including success paths, API errors, network errors, and unexpected exceptions (all via a mocked client — no real network calls are made in tests).

---

## 9. Future Improvements

- Add support for additional order types (STOP_MARKET, TAKE_PROFIT, TRAILING_STOP).
- Add an interactive REPL mode built with `rich.prompt` for guided order entry.
- Add a `--dry-run` flag to preview an order without submitting it.
- Persist order history locally (SQLite) for later review/reporting.
- Add WebSocket support for live order status updates instead of polling.
- Add async support (`httpx.AsyncClient`) for placing multiple orders concurrently.

---

## Disclaimer

This project targets the **Binance Futures Testnet** only. It uses virtual
funds and is intended for learning/assignment purposes. Do not point it at
production Binance endpoints without a full security and risk review.
