"""Telegram bot integration for monitoring and notifications."""

import asyncio
import logging
from typing import Optional
from datetime import datetime

from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.error import TelegramError

from config import config
from trading_engine import trading_engine
from solana_wallet import wallet

logger = logging.getLogger(__name__)


class TelegramBot:
    """Telegram bot for monitoring and notifications."""
    
    def __init__(self):
        """Initialize the Telegram bot."""
        self.bot_token = config.telegram_bot_token
        self.chat_id = config.telegram_chat_id
        self.bot: Optional[Bot] = None
        self.application: Optional[Application] = None
        self.running = False
    
    async def start(self):
        """Start the Telegram bot."""
        try:
            if not self.bot_token:
                logger.warning("Telegram bot token not configured")
                return
            
            # Create bot and application
            self.application = Application.builder().token(self.bot_token).build()
            self.bot = self.application.bot
            
            # Add command handlers
            self.application.add_handler(CommandHandler("start", self._start_command))
            self.application.add_handler(CommandHandler("status", self._status_command))
            self.application.add_handler(CommandHandler("positions", self._positions_command))
            self.application.add_handler(CommandHandler("stats", self._stats_command))
            self.application.add_handler(CommandHandler("balance", self._balance_command))
            self.application.add_handler(CommandHandler("stop", self._stop_command))
            self.application.add_handler(CommandHandler("help", self._help_command))
            
            # Start the bot
            await self.application.initialize()
            await self.application.start()
            
            self.running = True
            logger.info("Telegram bot started successfully")
            
            # Send startup message
            await self.send_message("🤖 Memecoin Trading Bot Started!\n\nUse /help for available commands.")
            
        except Exception as e:
            logger.error(f"Failed to start Telegram bot: {e}")
    
    async def stop(self):
        """Stop the Telegram bot."""
        try:
            if self.application:
                self.running = False
                await self.application.stop()
                await self.application.shutdown()
                logger.info("Telegram bot stopped")
        except Exception as e:
            logger.error(f"Error stopping Telegram bot: {e}")
    
    async def send_message(self, message: str) -> bool:
        """Send a message to the configured chat."""
        try:
            if not self.bot or not self.chat_id:
                return False
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode="HTML"
            )
            return True
            
        except TelegramError as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending Telegram message: {e}")
            return False
    
    async def _start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        welcome_message = (
            "🤖 <b>Solana Memecoin Trading Bot</b>\n\n"
            "This bot autonomously trades memecoins on Solana by:\n"
            "• Copy trading smart wallets\n"
            "• Detecting high volume tokens\n"
            "• Quick profit taking\n\n"
            "Use /help to see all available commands."
        )
        await update.message.reply_html(welcome_message)
    
    async def _status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command."""
        try:
            stats = trading_engine.get_performance_stats()
            sol_balance = await wallet.get_balance()
            
            status_message = (
                f"📊 <b>Bot Status</b>\n\n"
                f"🟢 Status: {'Running' if trading_engine.running else 'Stopped'}\n"
                f"💰 SOL Balance: {sol_balance:.4f}\n"
                f"📈 Active Positions: {stats['active_positions']}\n"
                f"⏳ Pending Signals: {stats['pending_signals']}\n"
                f"🎯 Total Trades: {stats['total_trades']}\n"
                f"✅ Successful: {stats['successful_trades']}\n"
                f"📊 Win Rate: {stats['win_rate']:.1f}%\n"
                f"💵 Total Profit: ${stats['total_profit_usd']:.2f}"
            )
            
            await update.message.reply_html(status_message)
            
        except Exception as e:
            await update.message.reply_text(f"Error getting status: {e}")
    
    async def _positions_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /positions command."""
        try:
            positions = trading_engine.active_positions
            
            if not positions:
                await update.message.reply_text("No active positions.")
                return
            
            positions_message = "<b>📊 Active Positions</b>\n\n"
            
            for token_mint, position in positions.items():
                hold_time = datetime.now() - position.purchase_timestamp
                positions_message += (
                    f"🪙 <b>{position.symbol}</b>\n"
                    f"Amount: {position.amount:,.2f}\n"
                    f"Entry: ${position.purchase_price_usd:.8f}\n"
                    f"Profit: ${position.profit_usd:.2f}\n"
                    f"Hold Time: {hold_time}\n"
                    f"Status: {position.status.value}\n\n"
                )
            
            await update.message.reply_html(positions_message)
            
        except Exception as e:
            await update.message.reply_text(f"Error getting positions: {e}")
    
    async def _stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command."""
        try:
            stats = trading_engine.get_performance_stats()
            
            stats_message = (
                f"📊 <b>Trading Statistics</b>\n\n"
                f"🎯 Total Trades: {stats['total_trades']}\n"
                f"✅ Successful Trades: {stats['successful_trades']}\n"
                f"❌ Failed Trades: {stats['total_trades'] - stats['successful_trades']}\n"
                f"📈 Win Rate: {stats['win_rate']:.1f}%\n"
                f"💵 Total Profit: ${stats['total_profit_usd']:.2f}\n"
                f"📊 Active Positions: {stats['active_positions']}\n"
                f"⏳ Pending Signals: {stats['pending_signals']}\n\n"
                f"⚙️ Configuration:\n"
                f"Trade Amount: {config.trade_amount_sol} SOL\n"
                f"Profit Target: ${config.profit_target_usd}\n"
                f"Slippage: {config.slippage_tolerance}%\n"
                f"Smart Wallets: {len(config.get_smart_wallets_list())}"
            )
            
            await update.message.reply_html(stats_message)
            
        except Exception as e:
            await update.message.reply_text(f"Error getting stats: {e}")
    
    async def _balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command."""
        try:
            sol_balance = await wallet.get_balance()
            
            balance_message = (
                f"💰 <b>Wallet Balance</b>\n\n"
                f"🟡 SOL: {sol_balance:.4f}\n"
                f"💵 USD Value: ~${sol_balance * 100:.2f}\n\n"  # Assuming SOL = $100
                f"📊 Available for Trading: {sol_balance - 0.1:.4f} SOL\n"
                f"(Keeping 0.1 SOL for fees)"
            )
            
            await update.message.reply_html(balance_message)
            
        except Exception as e:
            await update.message.reply_text(f"Error getting balance: {e}")
    
    async def _stop_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop command."""
        try:
            # Only allow stopping from the configured chat
            if str(update.effective_chat.id) != str(self.chat_id):
                await update.message.reply_text("Unauthorized.")
                return
            
            trading_engine.stop()
            await update.message.reply_text("🛑 Trading bot stopped.")
            
        except Exception as e:
            await update.message.reply_text(f"Error stopping bot: {e}")
    
    async def _help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_message = (
            "🤖 <b>Available Commands</b>\n\n"
            "/start - Welcome message\n"
            "/status - Bot status and overview\n"
            "/positions - View active positions\n"
            "/stats - Trading statistics\n"
            "/balance - Wallet balance\n"
            "/stop - Stop the trading bot\n"
            "/help - Show this help message\n\n"
            "📱 <b>Notifications</b>\n"
            "The bot will automatically send notifications for:\n"
            "• Buy orders executed\n"
            "• Sell orders executed\n"
            "• Important alerts\n"
            "• Errors and warnings\n\n"
            "⚠️ <b>Safety Features</b>\n"
            "• Liquidity checks\n"
            "• Holder count verification\n"
            "• Dev holding limits\n"
            "• Mint authority checks\n"
            "• Anti-MEV protection"
        )
        
        await update.message.reply_html(help_message)
    
    async def send_alert(self, alert_type: str, message: str):
        """Send an alert message with appropriate emoji."""
        alert_emojis = {
            "error": "🚨",
            "warning": "⚠️",
            "info": "ℹ️",
            "success": "✅",
            "buy": "🟢",
            "sell": "🔴"
        }
        
        emoji = alert_emojis.get(alert_type, "📢")
        formatted_message = f"{emoji} <b>{alert_type.upper()}</b>\n\n{message}"
        
        await self.send_message(formatted_message)
    
    async def send_trade_summary(self):
        """Send daily trading summary."""
        try:
            stats = trading_engine.get_performance_stats()
            
            summary = (
                f"📊 <b>Trading Summary</b>\n\n"
                f"Date: {datetime.now().strftime('%Y-%m-%d')}\n"
                f"Trades: {stats['total_trades']}\n"
                f"Win Rate: {stats['win_rate']:.1f}%\n"
                f"Profit: ${stats['total_profit_usd']:.2f}\n"
                f"Active Positions: {stats['active_positions']}"
            )
            
            await self.send_message(summary)
            
        except Exception as e:
            logger.error(f"Error sending trade summary: {e}")


# Global Telegram bot instance
telegram_bot = TelegramBot()