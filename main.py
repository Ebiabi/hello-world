"""Main application for the Solana memecoin trading bot."""

import asyncio
import logging
import signal
import sys
from datetime import datetime
from typing import List

import structlog
from colorama import init as colorama_init, Fore, Style

from config import config
from solana_wallet import wallet
from jupiter_integration import jupiter
from smart_wallet_monitor import smart_wallet_monitor
from market_data import market_data
from trading_engine import trading_engine, SignalType
from telegram_bot import telegram_bot

# Initialize colorama for colored logging
colorama_init()


def setup_logging():
    """Set up structured logging."""
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(asctime)s [%(levelname)8s] %(name)s: %(message)s",
        level=getattr(logging, config.log_level.upper()),
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("trading_bot.log")
        ]
    )
    
    # Set up logger
    logger = logging.getLogger(__name__)
    return logger


class TradingBotApp:
    """Main trading bot application."""
    
    def __init__(self):
        """Initialize the trading bot application."""
        self.logger = setup_logging()
        self.running = False
        self.startup_complete = False
        
        # Components
        self.components = [
            ("Wallet", wallet),
            ("Jupiter", jupiter),
            ("Market Data", market_data),
            ("Smart Wallet Monitor", smart_wallet_monitor),
            ("Trading Engine", trading_engine),
            ("Telegram Bot", telegram_bot)
        ]
    
    async def start(self):
        """Start the trading bot."""
        try:
            self.logger.info(f"{Fore.GREEN}🚀 Starting Solana Memecoin Trading Bot{Style.RESET_ALL}")
            self.logger.info(f"Configuration loaded - Trading {config.trade_amount_sol} SOL per trade")
            
            # Validate configuration
            await self._validate_configuration()
            
            # Initialize components
            await self._initialize_components()
            
            # Perform startup checks
            await self._startup_checks()
            
            # Start main trading loop
            self.running = True
            self.startup_complete = True
            
            self.logger.info(f"{Fore.GREEN}✅ Bot startup complete - Now running autonomously{Style.RESET_ALL}")
            
            # Send startup notification
            await telegram_bot.send_alert(
                "success", 
                f"🚀 Trading bot started successfully!\n\n"
                f"Configuration:\n"
                f"• Trade Amount: {config.trade_amount_sol} SOL\n"
                f"• Profit Target: ${config.profit_target_usd}\n"
                f"• Smart Wallets: {len(config.get_smart_wallets_list())}\n"
                f"• Safety Filters: Enabled\n\n"
                f"Bot is now running autonomously!"
            )
            
            # Start all main loops
            await self._run_main_loops()
            
        except Exception as e:
            self.logger.error(f"Failed to start trading bot: {e}")
            await self._emergency_shutdown()
            raise
    
    async def _validate_configuration(self):
        """Validate the bot configuration."""
        self.logger.info("Validating configuration...")
        
        # Check required configuration
        required_fields = [
            "solana_private_key",
            "solana_wallet_address",
            "telegram_bot_token",
            "telegram_chat_id"
        ]
        
        missing_fields = []
        for field in required_fields:
            if not getattr(config, field, None):
                missing_fields.append(field)
        
        if missing_fields:
            raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")
        
        # Validate trading parameters
        if config.trade_amount_sol <= 0:
            raise ValueError("Trade amount must be positive")
        
        if config.profit_target_usd <= 0:
            raise ValueError("Profit target must be positive")
        
        if not (0 < config.slippage_tolerance <= 50):
            raise ValueError("Slippage tolerance must be between 0 and 50 percent")
        
        self.logger.info("✅ Configuration validation passed")
    
    async def _initialize_components(self):
        """Initialize all bot components."""
        self.logger.info("Initializing components...")
        
        for name, component in self.components:
            try:
                if hasattr(component, '__aenter__'):
                    await component.__aenter__()
                self.logger.info(f"✅ {name} initialized")
            except Exception as e:
                self.logger.error(f"❌ Failed to initialize {name}: {e}")
                raise
    
    async def _startup_checks(self):
        """Perform startup health checks."""
        self.logger.info("Performing startup checks...")
        
        # Check wallet balance
        sol_balance = await wallet.get_balance()
        if sol_balance < config.trade_amount_sol * 2:  # Need at least 2x trade amount
            self.logger.warning(f"Low SOL balance: {sol_balance:.4f}")
        else:
            self.logger.info(f"✅ Wallet balance: {sol_balance:.4f} SOL")
        
        # Check smart wallets configuration
        smart_wallets = config.get_smart_wallets_list()
        if smart_wallets:
            self.logger.info(f"✅ Monitoring {len(smart_wallets)} smart wallets")
        else:
            self.logger.warning("No smart wallets configured")
        
        # Test Telegram connectivity
        if await telegram_bot.send_message("🧪 Testing connectivity..."):
            self.logger.info("✅ Telegram bot connected")
        else:
            self.logger.warning("Telegram bot connection failed")
        
        # Test Jupiter API
        try:
            # Try to get a simple quote
            sol_mint = "So11111111111111111111111111111111111111112"
            usdc_mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
            
            quote = await jupiter.get_quote(sol_mint, usdc_mint, 1000000000)  # 1 SOL
            if quote:
                self.logger.info("✅ Jupiter API connected")
            else:
                self.logger.warning("Jupiter API test failed")
        except Exception as e:
            self.logger.warning(f"Jupiter API test error: {e}")
    
    async def _run_main_loops(self):
        """Run all main application loops."""
        self.logger.info("Starting main application loops...")
        
        # Create tasks for all main loops
        tasks = []
        
        # Trading engine (main component)
        tasks.append(asyncio.create_task(trading_engine.start()))
        
        # Smart wallet monitoring
        if config.get_smart_wallets_list():
            tasks.append(asyncio.create_task(smart_wallet_monitor.start_monitoring()))
        
        # Telegram bot polling
        if telegram_bot.application:
            tasks.append(asyncio.create_task(telegram_bot.application.run_polling()))
        
        # Health monitoring
        tasks.append(asyncio.create_task(self._health_monitor_loop()))
        
        # Daily summary
        tasks.append(asyncio.create_task(self._daily_summary_loop()))
        
        # Add manual trading signals for testing (if in development mode)
        if config.log_level.upper() == "DEBUG":
            tasks.append(asyncio.create_task(self._test_trading_signals()))
        
        try:
            # Wait for any task to complete (which shouldn't happen in normal operation)
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            
            # If we get here, something stopped unexpectedly
            for task in pending:
                task.cancel()
            
            # Check if any task failed
            for task in done:
                if task.exception():
                    self.logger.error(f"Task failed with exception: {task.exception()}")
                    raise task.exception()
            
        except asyncio.CancelledError:
            self.logger.info("Main loops cancelled")
        except Exception as e:
            self.logger.error(f"Main loop error: {e}")
            raise
    
    async def _health_monitor_loop(self):
        """Monitor system health and send alerts."""
        while self.running:
            try:
                # Check system health every 5 minutes
                await asyncio.sleep(300)
                
                if not self.running:
                    break
                
                # Check wallet balance
                sol_balance = await wallet.get_balance()
                if sol_balance < config.trade_amount_sol:
                    await telegram_bot.send_alert(
                        "warning",
                        f"⚠️ Low SOL balance: {sol_balance:.4f}\n"
                        f"Minimum required: {config.trade_amount_sol} SOL"
                    )
                
                # Check if trading engine is still running
                if not trading_engine.running:
                    await telegram_bot.send_alert(
                        "error",
                        "🚨 Trading engine stopped unexpectedly!"
                    )
                
                # Log health status
                stats = trading_engine.get_performance_stats()
                self.logger.info(
                    f"Health check - Positions: {stats['active_positions']}, "
                    f"Signals: {stats['pending_signals']}, "
                    f"Balance: {sol_balance:.4f} SOL"
                )
                
            except Exception as e:
                self.logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(60)  # Wait before retrying
    
    async def _daily_summary_loop(self):
        """Send daily trading summaries."""
        while self.running:
            try:
                # Wait for next day at midnight
                now = datetime.now()
                next_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
                next_midnight = next_midnight.replace(day=next_midnight.day + 1)
                
                seconds_until_midnight = (next_midnight - now).total_seconds()
                
                # Wait until midnight (or check every hour if more than 24 hours)
                wait_time = min(seconds_until_midnight, 3600)
                await asyncio.sleep(wait_time)
                
                if not self.running:
                    break
                
                # Send daily summary at midnight
                if datetime.now().hour == 0:
                    await telegram_bot.send_trade_summary()
                
            except Exception as e:
                self.logger.error(f"Daily summary error: {e}")
                await asyncio.sleep(3600)  # Wait an hour before retrying
    
    async def _test_trading_signals(self):
        """Add test trading signals for development (DEBUG mode only)."""
        if config.log_level.upper() != "DEBUG":
            return
        
        await asyncio.sleep(60)  # Wait for startup to complete
        
        # Add a test signal for a well-known token (optional)
        # This is just for testing - remove in production
        self.logger.debug("Adding test trading signals...")
        
        # You can add test signals here for development
        # await trading_engine.add_buy_signal(
        #     token_mint="test_token_mint",
        #     reason="Test signal",
        #     signal_type=SignalType.MANUAL,
        #     priority="low"
        # )
    
    async def stop(self):
        """Stop the trading bot gracefully."""
        self.logger.info(f"{Fore.YELLOW}🛑 Stopping trading bot...{Style.RESET_ALL}")
        
        self.running = False
        
        # Stop trading engine
        trading_engine.stop()
        
        # Stop smart wallet monitoring
        smart_wallet_monitor.stop_monitoring()
        
        # Stop Telegram bot
        await telegram_bot.stop()
        
        # Close all component connections
        for name, component in self.components:
            try:
                if hasattr(component, '__aexit__'):
                    await component.__aexit__(None, None, None)
                elif hasattr(component, 'close'):
                    await component.close()
            except Exception as e:
                self.logger.error(f"Error closing {name}: {e}")
        
        # Send shutdown notification
        await telegram_bot.send_alert(
            "info",
            "🛑 Trading bot stopped gracefully.\n\n"
            f"Final Statistics:\n{self._format_final_stats()}"
        )
        
        self.logger.info(f"{Fore.GREEN}✅ Trading bot stopped successfully{Style.RESET_ALL}")
    
    def _format_final_stats(self) -> str:
        """Format final trading statistics."""
        stats = trading_engine.get_performance_stats()
        return (
            f"• Total Trades: {stats['total_trades']}\n"
            f"• Win Rate: {stats['win_rate']:.1f}%\n"
            f"• Total Profit: ${stats['total_profit_usd']:.2f}\n"
            f"• Active Positions: {stats['active_positions']}"
        )
    
    async def _emergency_shutdown(self):
        """Emergency shutdown procedure."""
        self.logger.error(f"{Fore.RED}🚨 Emergency shutdown initiated{Style.RESET_ALL}")
        
        try:
            await telegram_bot.send_alert(
                "error",
                "🚨 EMERGENCY SHUTDOWN\n\n"
                "The trading bot encountered a critical error and is shutting down."
            )
        except:
            pass  # Don't fail on notification errors during emergency shutdown
        
        await self.stop()


# Global application instance
app = TradingBotApp()


def signal_handler(signum, frame):
    """Handle system signals for graceful shutdown."""
    logger = logging.getLogger(__name__)
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    
    # Create new event loop if needed
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    # Schedule shutdown
    if loop.is_running():
        asyncio.create_task(app.stop())
    else:
        loop.run_until_complete(app.stop())
    
    sys.exit(0)


async def main():
    """Main application entry point."""
    logger = logging.getLogger(__name__)
    
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        logger.info(f"{Fore.CYAN}🤖 Solana Memecoin Trading Bot v1.0{Style.RESET_ALL}")
        logger.info("Initializing autonomous trading system...")
        
        # Start the trading bot
        await app.start()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
        await app.stop()
    except Exception as e:
        logger.error(f"Critical error: {e}")
        await app._emergency_shutdown()
        raise


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)