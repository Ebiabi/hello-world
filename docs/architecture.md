# Solana Memecoin Autonomous Trading Bot Architecture

## Overview
This project implements a fully-autonomous Solana memecoin trading bot with Telegram notifications.  
The system is **polyglot**:

1. **Node.js Service** – handles all on-chain interactions using `@solana/web3.js` and DEX / aggregator SDKs.
2. **Python Telegram Bot** – delivers realtime trade notifications (and optional commands) using the `python-telegram-bot` library.

The two components communicate via a lightweight, file-based **Event Bus** (JSON files in `/workspace/events/`) to avoid extra infrastructure while keeping the languages decoupled.

```
┌─────────────┐        write JSON          ┌────────────────┐
│  Node.js    │ ───────────────▶ │  Event Bus     │
│ Trading Core│                     │  (filesystem) │
└─────────────┘                       └───────────────┘
       ▲                                        │ read JSON
       │ HTTP RPC / WebSockets                  ▼
┌─────────────────────────────────────────────────────────┐
│                 python-telegram-bot                    │
└─────────────────────────────────────────────────────────┘
```

## Node.js Sub-modules
| Module | Responsibility |
|--------|----------------|
| `walletMonitor.js` | Subscribes to Solana logs for a list of **Smart Wallets** and emits `BUY_SIGNAL` events when a target wallet buys a new memecoin. |
| `volumeScanner.js` | Polls Birdeye / Dexscreener APIs every 30 s to discover high-volume (> $100 k / 5 min) memecoins passing liquidity & holder filters, emits `BUY_SIGNAL`. |
| `scamFilter.js` | Re-checks token metadata before every purchase (max 5 % dev holding, no mint authority, ≥ $25 k liquidity, ≥ 50 holders). |
| `tradeExecutor.js` | Performs SOL ↔ token swaps through Jupiter aggregator with 5 % slippage tolerance, anti-MEV priority fees, automatic retries. Emits `PURCHASED`, `SOLD`. |
| `priceMonitor.js` | Tracks live prices via Jupiter quotes. If 10 % gain within 10 s **or** ≥ $10 absolute profit, triggers `SELL_SIGNAL`. |
| `index.js` | Orchestrates sub-modules, maintains open positions, writes all lifecycle events to the Event Bus. |

## Python Component
`telegram_bot.py` tails the Event Bus directory for new JSON files and relays human-readable messages to a private Telegram chat. It starts in **AFK mode**; no user interaction is required.

## Safety Features
* **Dedicated Trading Wallet** – separate keypair stored in `keys/trading.json`.
* **Anti-MEV** – uses `ComputeBudgetProgram.setComputeUnitPrice()` with 0.01 SOL priority fee.
* **Retry Logic** – failed swaps retried with exponential back-off.
* **Scam Filters** – enforced by `scamFilter.js`.

## Deployment
1. Fund the trading wallet with SOL.
2. `npm install && python -m pip install -r requirements.txt`.
3. Run the Node service: `node index.js`.
4. Run the Telegram bot: `python telegram_bot.py`.

Both processes can be managed via `pm2` or Docker for production use.