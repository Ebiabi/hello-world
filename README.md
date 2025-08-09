## Solana Memecoin Trading Bot (Autonomous, Telegram-enabled)

This workspace contains:
- `trader/` Node.js TypeScript service using Solana Web3.js and Jupiter to trade tokens autonomously
- `telegram_bot/` Python bot using python-telegram-bot for control and notifications

### Features
- Copy-trading selected smart wallets via Birdeye API
- High-volume token detector via Dexscreener trending
- Buy with fixed SOL amount and 5% default slippage via Jupiter routing across Raydium/Orca/etc.
- Sell triggers: fast spike detection window and fixed take-profit in USD (stubbed)
- Scam filters: min liquidity, min holders, top holder percent, mint authority disabled
- Anti-MEV: adjustable priority fees and retries
- AFK mode toggle via Telegram commands

### Prerequisites
- Node.js 18+
- Python 3.10+
- API keys: Birdeye (free), Telegram bot token and chat id

### Setup
1. Copy `.env.example` to `.env` at repo root and fill values
2. Install Node service deps:
   ```bash
   cd trader && npm install
   ```
3. Install Python bot deps:
   ```bash
   cd ../telegram_bot && pip install -r requirements.txt
   ```

### Run
- Start the Node trading service:
  ```bash
  cd trader
  npm run dev
  ```
- In a second terminal, start the Telegram bot:
  ```bash
  cd telegram_bot
  python bot.py
  ```

The Node service will post notifications to `TELEGRAM_NOTIFY_URL` (the Python bot's `/notify` endpoint). Use Telegram commands:
- `/start` - help
- `/afk_on` - enable autonomous mode
- `/afk_off` - disable autonomous mode
- `/status` - show status

### Notes
- For Pump.fun, this bot prioritizes tokens that already have DEX liquidity. You can extend `volumeWatcher` to query Pump.fun APIs and add routing.
- Accurate PnL tracking and token accounting require fetching token decimals and wallet balances after buys; the position manager is structured for this but left minimal for clarity.
- For stronger anti-MEV, consider private RPCs (e.g., Jito/Helius) and bundle submissions.