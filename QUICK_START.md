# Quick Start Guide

Get your Solana Memecoin Trading Bot running in 5 minutes!

## 📋 Prerequisites

- Python 3.8+
- SOL wallet with funds for trading
- Telegram bot token
- Basic command line knowledge

## 🚀 1-Minute Setup

### 1. Download and Install
```bash
# Clone or download this repository
cd solana-memecoin-bot

# Run automated setup
python setup.py
```

### 2. Configure Bot
Edit the `.env` file with your details:

**REQUIRED:**
```env
# Get from @BotFather on Telegram
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11

# Your Telegram user ID (send /start to @userinfobot)
TELEGRAM_CHAT_ID=123456789

# Your Solana wallet private key (base58 encoded)
SOLANA_PRIVATE_KEY=your_base58_private_key_here

# Your Solana wallet address
SOLANA_WALLET_ADDRESS=your_wallet_address_here
```

**OPTIONAL (but recommended):**
```env
# Smart wallets to copy trade (comma-separated)
SMART_WALLETS=HN7cABqLq46Es1jh92dQQisAq662SmxELLLsHHe4YWrH,9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM

# Trading parameters
TRADE_AMOUNT_SOL=0.1
PROFIT_TARGET_USD=10.0
```

### 3. Run Bot
```bash
python main.py
```

## 🎯 Essential Configuration

### Telegram Setup
1. Create bot: Message @BotFather → `/newbot` → choose name
2. Get token: Copy the token from BotFather
3. Get your chat ID: Message @userinfobot → `/start`

### Wallet Setup
1. **CRITICAL**: Use a dedicated wallet for trading
2. Export private key in base58 format
3. Ensure wallet has 1+ SOL for trading and fees

### Smart Wallets
Find successful traders on:
- [Solscan.io](https://solscan.io) - Search for profitable addresses
- [Dexscreener.com](https://dexscreener.com) - Top traders section
- Twitter/Discord - Follow known successful traders

## ⚡ Quick Configuration Examples

### Conservative Setup (Low Risk)
```env
TRADE_AMOUNT_SOL=0.05
SLIPPAGE_TOLERANCE=3.0
PROFIT_TARGET_USD=5.0
MIN_LIQUIDITY_USD=50000
MIN_HOLDERS=100
```

### Aggressive Setup (Higher Risk/Reward)
```env
TRADE_AMOUNT_SOL=0.2
SLIPPAGE_TOLERANCE=8.0
PROFIT_TARGET_USD=20.0
MIN_LIQUIDITY_USD=10000
MIN_HOLDERS=25
```

## 🔍 Testing Your Setup

### 1. Check Configuration
```bash
python -c "from config import config; print('✅ Config loaded')"
```

### 2. Test Wallet Connection
```bash
python -c "import asyncio; from solana_wallet import wallet; print(f'Balance: {asyncio.run(wallet.get_balance())} SOL')"
```

### 3. Test Telegram
Send `/start` to your bot on Telegram

## 📱 Telegram Commands

Once running, use these commands in Telegram:

- `/status` - See bot status and performance
- `/positions` - View active trades
- `/balance` - Check wallet balance
- `/stop` - Emergency stop
- `/help` - Full command list

## 🚨 Safety Checklist

**Before running:**
- ✅ Using dedicated wallet for trading
- ✅ Wallet has sufficient SOL (recommended: 5+ SOL)
- ✅ Started with small TRADE_AMOUNT_SOL (0.1 or less)
- ✅ Telegram bot responds to `/start`
- ✅ Smart wallet addresses are valid
- ✅ Understand the risks of memecoin trading

## 🆘 Quick Troubleshooting

### Bot won't start
1. Check `.env` file has all required values
2. Verify Telegram token format
3. Ensure wallet has SOL balance

### No trades happening
1. Check smart wallet configuration
2. Verify volume thresholds aren't too high
3. Monitor Telegram for safety filter messages

### Telegram not working
1. Verify bot token from @BotFather
2. Check chat ID from @userinfobot
3. Ensure bot is started with `/start`

### Connection errors
1. Check internet connection
2. Verify Solana RPC endpoint
3. Try different RPC if needed

## 📖 What's Next?

Once your bot is running:

1. **Monitor closely** for the first hour
2. **Check Telegram** for trade notifications
3. **Review logs** in `trading_bot.log`
4. **Adjust settings** based on performance
5. **Read full README.md** for advanced configuration

## ⚠️ Important Reminders

- **Never risk more than you can afford to lose**
- **Monitor the bot regularly**
- **Keep private keys secure**
- **Start with small amounts**
- **Understand memecoin volatility**

---

🎉 **You're ready to trade!** The bot will now monitor smart wallets and high-volume tokens, executing trades automatically based on your configuration.

For detailed documentation, see [README.md](README.md)