# Solana Memecoin Trading Bot

A fully autonomous Telegram trading bot for memecoins on the Solana blockchain that operates without user intervention. The bot integrates with all major Solana DEXs (Raydium, Orca, Jupiter) and launchpads like Pump.fun to trade memecoins automatically.

## 🚀 Features

### Copy Trading Smart Wallets
- Monitor predefined "smart wallets" (successful traders)
- Automatically buy memecoins immediately after smart wallet purchases
- Real-time transaction detection using Solana blockchain event logs
- Configurable trade amounts and slippage tolerance

### High Volume Detection
- Detect memecoins with high trading volume (>$100K in 5 minutes)
- Monitor Pump.fun and major DEXs for trending tokens
- Automated filtering for minimum liquidity and holder requirements

### Autonomous Trading Engine
- Fully autonomous "AFK mode" operation
- Quick profit taking on price spikes (10% in 10 seconds)
- Automatic sell when profit reaches $10 target
- Real-time price monitoring and position management

### Safety Features
- Anti-rug pull protection with configurable filters
- Minimum liquidity checks ($25K threshold)
- Minimum holder count validation (50+ holders)
- Dev holding percentage limits (max 5%)
- Mint authority checks
- Anti-MEV protection with priority fees

### Telegram Integration
- Real-time notifications for all trades
- Performance statistics and monitoring
- Remote control commands
- Health monitoring and alerts

## 📋 Requirements

- Python 3.8+
- Solana wallet with SOL for trading
- Telegram bot token and chat ID
- API keys for market data (optional but recommended)

## 🛠️ Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd solana-memecoin-bot
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Configure the bot:**
Edit the `.env` file with your settings:

```env
# Telegram Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_for_notifications

# Solana Configuration
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
SOLANA_PRIVATE_KEY=your_base58_encoded_private_key_here
SOLANA_WALLET_ADDRESS=your_wallet_address_here

# Trading Configuration
TRADE_AMOUNT_SOL=0.1
SLIPPAGE_TOLERANCE=5.0
PROFIT_TARGET_USD=10.0
PRICE_SPIKE_THRESHOLD=10.0
PRICE_SPIKE_TIME_SECONDS=10

# Smart Wallets to Monitor (comma-separated)
SMART_WALLETS=wallet1_address,wallet2_address,wallet3_address

# Volume Detection Configuration
MIN_VOLUME_USD=100000
VOLUME_TIME_WINDOW_MINUTES=5
MIN_LIQUIDITY_USD=25000
MIN_HOLDERS=50

# Safety Filters
MAX_DEV_HOLDING_PERCENT=5.0
CHECK_MINT_AUTHORITY=true
RETRY_ATTEMPTS=3
PRIORITY_FEE_SOL=0.01

# API Keys (optional)
BIRDEYE_API_KEY=your_birdeye_api_key
DEXSCREENER_API_KEY=your_dexscreener_api_key
```

## 🚀 Usage

1. **Start the bot:**
```bash
python main.py
```

2. **Monitor via Telegram:**
The bot will send a startup message to your configured Telegram chat and begin autonomous trading.

3. **Available Telegram Commands:**
- `/start` - Welcome message
- `/status` - Bot status and overview
- `/positions` - View active positions
- `/stats` - Trading statistics
- `/balance` - Wallet balance
- `/stop` - Stop the trading bot
- `/help` - Show help message

## 🔧 Configuration

### Trading Parameters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `TRADE_AMOUNT_SOL` | SOL amount per trade | 0.1 | 0.01 - 10.0 |
| `SLIPPAGE_TOLERANCE` | Max slippage percentage | 5.0 | 1.0 - 20.0 |
| `PROFIT_TARGET_USD` | Target profit in USD | 10.0 | 1.0 - 1000.0 |
| `PRICE_SPIKE_THRESHOLD` | Price spike % for quick sell | 10.0 | 5.0 - 50.0 |
| `PRICE_SPIKE_TIME_SECONDS` | Time window for spike detection | 10 | 5 - 60 |

### Safety Filters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `MIN_LIQUIDITY_USD` | Minimum token liquidity | 25000 | 1000 - 100000 |
| `MIN_HOLDERS` | Minimum holder count | 50 | 10 - 1000 |
| `MAX_DEV_HOLDING_PERCENT` | Max dev holding percentage | 5.0 | 1.0 - 20.0 |
| `CHECK_MINT_AUTHORITY` | Check for mint authority | true | true/false |

### Smart Wallet Configuration

Add successful trader wallet addresses to the `SMART_WALLETS` configuration:

```env
SMART_WALLETS=ABC123...,DEF456...,GHI789...
```

The bot will monitor these wallets for new purchases and automatically copy their trades.

## 🏗️ Architecture

The bot consists of several interconnected components:

### Core Components

1. **Trading Engine** (`trading_engine.py`)
   - Central coordinator for all trading activities
   - Signal processing and position management
   - Risk management and safety checks

2. **Solana Wallet** (`solana_wallet.py`)
   - Wallet management and transaction handling
   - Balance checking and transaction history
   - Priority fee management

3. **Jupiter Integration** (`jupiter_integration.py`)
   - DEX aggregation through Jupiter
   - Buy/sell order execution
   - Price data and profit calculation

4. **Smart Wallet Monitor** (`smart_wallet_monitor.py`)
   - Real-time monitoring of smart wallets
   - Transaction parsing and analysis
   - Copy trade signal generation

5. **Market Data Provider** (`market_data.py`)
   - Multi-source market data aggregation
   - Volume spike detection
   - Token safety analysis

6. **Telegram Bot** (`telegram_bot.py`)
   - Real-time notifications
   - Remote monitoring and control
   - Performance reporting

### Data Flow

```
Smart Wallets → Transaction Detection → Signal Generation
                                           ↓
Volume Detection → Market Analysis → Trading Engine
                                           ↓
Safety Checks → Jupiter Integration → Trade Execution
                                           ↓
Position Monitoring → Profit Calculation → Auto Sell
                                           ↓
Telegram Notifications ← Performance Tracking
```

## 🛡️ Safety Features

### Anti-Rug Pull Protection

1. **Liquidity Checks**: Minimum $25K liquidity requirement
2. **Holder Analysis**: Minimum 50 holders requirement
3. **Dev Holdings**: Maximum 5% dev wallet holdings
4. **Mint Authority**: Reject tokens with mint authority
5. **Volume Validation**: Require minimum trading volume

### Risk Management

1. **Position Limits**: Maximum one position per token
2. **Balance Checks**: Ensure sufficient SOL for trading
3. **Rate Limiting**: Minimum 30 seconds between trades
4. **Stop Loss**: Configurable maximum loss limits
5. **Transaction Fees**: Account for Solana fees in profit calculations

### Anti-MEV Protection

1. **Priority Fees**: Higher priority for faster execution
2. **Slippage Protection**: Configurable slippage tolerance
3. **Quick Execution**: Minimal delay between signal and trade

## 📊 Monitoring & Analytics

### Real-time Metrics

- Active positions and profit/loss
- Win rate and total trades
- SOL balance and available funds
- Signal queue and processing status

### Telegram Notifications

- Buy/sell order confirmations
- Profit target achievements
- Safety filter violations
- System health alerts
- Daily performance summaries

### Logging

The bot generates detailed logs for:
- All trading activities
- API interactions
- Error conditions
- Performance metrics

Logs are saved to `trading_bot.log` with structured formatting.

## 🔒 Security Considerations

### Wallet Security

1. **Dedicated Wallet**: Use a separate wallet for trading
2. **Limited Funds**: Only keep necessary SOL for trading
3. **Private Key Protection**: Secure storage of private keys
4. **Regular Monitoring**: Check wallet activity regularly

### API Security

1. **Environment Variables**: Store sensitive data in `.env`
2. **API Key Rotation**: Regularly rotate API keys
3. **Rate Limiting**: Respect API rate limits
4. **Error Handling**: Graceful handling of API failures

### Bot Security

1. **Telegram Access**: Restrict bot access to authorized chat
2. **Remote Commands**: Secure command authentication
3. **Auto-shutdown**: Emergency shutdown procedures
4. **Update Management**: Keep dependencies updated

## 🚨 Risk Warning

**IMPORTANT**: This bot trades volatile memecoins and involves significant financial risk. Key risks include:

- **Impermanent Loss**: Token values can drop to zero
- **Rug Pulls**: Despite filters, some malicious tokens may pass
- **MEV Attacks**: Potential front-running of transactions
- **Technical Failures**: Bot malfunctions or API outages
- **Slippage**: High volatility can cause unfavorable fills

**Never invest more than you can afford to lose!**

## 🛠️ Development

### Running in Development Mode

Set `LOG_LEVEL=DEBUG` in your `.env` file for verbose logging and test signals.

### Testing

```bash
# Run tests (if implemented)
pytest tests/

# Manual testing with debug mode
LOG_LEVEL=DEBUG python main.py
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Support

For support and questions:

1. Check the logs in `trading_bot.log`
2. Review configuration in `.env`
3. Monitor Telegram notifications
4. Check Solana wallet balance and transactions

## 🔮 Future Enhancements

Potential improvements for future versions:

- **Additional DEXs**: Support for more Solana DEXs
- **Advanced Strategies**: Machine learning-based trading signals
- **Portfolio Management**: Multi-token portfolio optimization
- **Social Trading**: Community-driven smart wallet discovery
- **Mobile App**: Native mobile application
- **Advanced Analytics**: Detailed performance analysis and reporting

---

**Disclaimer**: This software is provided "as is" without warranty. Use at your own risk. The developers are not responsible for any financial losses incurred while using this bot.