# Solana Memecoin Autonomous Trading Bot

This repository contains a fully-autonomous trading bot for memecoins on the Solana blockchain.  
It copy-trades selected **Smart Wallets**, hunts high-volume tokens from launchpads like Pump.fun, and exits positions rapidly when profit targets are met – all while posting realtime updates to Telegram.

*Languages & Frameworks*
- **Node.js** – on-chain operations via `@solana/web3.js` + `@jup-ag/core`
- **Python** – Telegram notifications with `python-telegram-bot`

---

## 1. Prerequisites
1. **Node.js v18+**
2. **Python 3.10+**
3. Fund a dedicated Solana wallet with SOL (recommended ≥ 1 SOL for gas + trading capital).
4. Create a Telegram bot (`@BotFather`) and get the **bot token**.
5. Get your Telegram **chat ID** (e.g., using `@userinfobot`).

## 2. Installation
```bash
# Clone repo
$ git clone <repo-url>
$ cd solana-memecoin-autotrader

# Install Node deps
$ npm install

# Install Python deps (virtualenv recommended)
$ pip install -r requirements.txt
```

## 3. Environment Variables
Create `.env` in the project root:
```
# Solana
SOLANA_RPC=https://api.mainnet-beta.solana.com
KEYPAIR=keys/trading.json     # path to trading wallet secret key
SMART_WALLETS=<pubkey1>,<pubkey2>

# Trading parameters
BUY_AMOUNT_SOL=0.1
SLIPPAGE_BPS=500
PRIORITY_FEE_LAMPORTS=10000000   # = 0.01 SOL

# Telegram
TELEGRAM_TOKEN=<your-bot-token>
TELEGRAM_CHAT_ID=<chat-id>

# Misc
EVENT_DIR=events
```

> ⭐ **Tip:** Use [Solflare](https://solflare.com/) or [`solana-keygen`](https://docs.solana.com/wallet-guide/file-system-wallet#generate-a-new-keypair) to generate the trading keypair, then export it as JSON into `keys/trading.json`.

## 4. Usage
Open **two terminals** – one for Node, one for Python.

```bash
# Terminal 1 – Trading core
$ npm start
```

```bash
# Terminal 2 – Telegram bot
$ python telegram_bot.py
```

You should immediately receive a Telegram message confirming that the bot is live. From now on it operates in **AFK mode**.

## 5. File Structure
```
.
├── src/
│   ├── walletMonitor.js   # copy-trades Smart Wallets
│   ├── volumeScanner.js   # detects high-volume tokens
│   ├── scamFilter.js      # rug-pull protection
│   ├── tradeExecutor.js   # buys / sells via Jupiter
│   ├── priceMonitor.js    # tracks profit / price spikes
│   └── ...
├── index.js               # program entrypoint
├── telegram_bot.py        # Telegram notifications
├── events/                # JSON event bus (auto-created)
└── keys/
    └── trading.json       # wallet secret key (NOT COMMITTED!)
```

## 6. Safety Notices
- **USE AT YOUR OWN RISK.** Memecoin trading is extremely volatile.
- Always trade with funds you can afford to lose.
- Review and harden `scamFilter.js` before using real capital.

## 7. TODO & Future Work
- Improve transaction parsing in `walletMonitor`.
- Implement accurate entry price / amount capture.
- Support additional anti-MEV strategies (e.g., Orca Whirlpools TWAP orders).
- Containerize with Docker-Compose.