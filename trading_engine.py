"""Core autonomous trading engine for memecoin trading."""

import asyncio
import time
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging

from config import config
from solana_wallet import wallet
from jupiter_integration import jupiter
from market_data import market_data, TokenData
from smart_wallet_monitor import smart_wallet_monitor

logger = logging.getLogger(__name__)


class SignalType(Enum):
    """Types of trading signals."""
    COPY_TRADE = "copy_trade"
    HIGH_VOLUME = "high_volume"
    PRICE_SPIKE = "price_spike"
    MANUAL = "manual"


class PositionStatus(Enum):
    """Status of trading positions."""
    PENDING = "pending"
    BOUGHT = "bought"
    SELLING = "selling"
    SOLD = "sold"
    ERROR = "error"


@dataclass
class TradingSignal:
    """Represents a trading signal."""
    token_mint: str
    signal_type: SignalType
    reason: str
    priority: str = "normal"  # high, normal, low
    timestamp: datetime = field(default_factory=datetime.now)
    processed: bool = False


@dataclass
class Position:
    """Represents a trading position."""
    token_mint: str
    symbol: str
    amount: float
    purchase_price_sol: float
    purchase_price_usd: float
    purchase_timestamp: datetime
    purchase_signature: str
    status: PositionStatus
    sell_signature: Optional[str] = None
    sell_timestamp: Optional[datetime] = None
    profit_usd: float = 0.0
    reason: str = ""


class TradingEngine:
    """Core autonomous trading engine."""
    
    def __init__(self):
        """Initialize the trading engine."""
        self.active_positions: Dict[str, Position] = {}
        self.signal_queue: List[TradingSignal] = []
        self.processed_signals: Set[str] = set()
        self.running = False
        self.last_volume_check = 0
        self.last_price_check = 0
        
        # Performance tracking
        self.total_trades = 0
        self.successful_trades = 0
        self.total_profit_usd = 0.0
        
        # Rate limiting
        self.last_buy_time = 0
        self.min_buy_interval = 30  # Minimum 30 seconds between buys
    
    async def start(self):
        """Start the autonomous trading engine."""
        self.running = True
        logger.info("Starting autonomous trading engine")
        
        # Start monitoring tasks
        tasks = [
            self._signal_processing_loop(),
            self._position_monitoring_loop(),
            self._volume_monitoring_loop(),
            self._price_monitoring_loop()
        ]
        
        await asyncio.gather(*tasks)
    
    def stop(self):
        """Stop the trading engine."""
        self.running = False
        logger.info("Stopping trading engine")
    
    async def add_buy_signal(
        self, 
        token_mint: str, 
        reason: str, 
        signal_type: SignalType = SignalType.MANUAL,
        priority: str = "normal"
    ):
        """Add a buy signal to the queue."""
        # Check if we already have a position or signal for this token
        if token_mint in self.active_positions:
            logger.info(f"Already have position for {token_mint}, skipping signal")
            return
        
        # Check if signal already exists
        signal_key = f"{token_mint}_{signal_type.value}"
        if signal_key in self.processed_signals:
            logger.info(f"Signal already processed for {token_mint}, skipping")
            return
        
        signal = TradingSignal(
            token_mint=token_mint,
            signal_type=signal_type,
            reason=reason,
            priority=priority
        )
        
        # Insert based on priority
        if priority == "high":
            self.signal_queue.insert(0, signal)
        else:
            self.signal_queue.append(signal)
        
        logger.info(f"Added {priority} priority {signal_type.value} signal for {token_mint}: {reason}")
    
    async def _signal_processing_loop(self):
        """Main loop for processing trading signals."""
        while self.running:
            try:
                if self.signal_queue:
                    signal = self.signal_queue.pop(0)
                    await self._process_signal(signal)
                
                await asyncio.sleep(1)  # Check every second
                
            except Exception as e:
                logger.error(f"Error in signal processing loop: {e}")
                await asyncio.sleep(5)
    
    async def _process_signal(self, signal: TradingSignal):
        """Process a trading signal."""
        try:
            # Check rate limiting
            current_time = time.time()
            if current_time - self.last_buy_time < self.min_buy_interval:
                logger.info(f"Rate limited, delaying signal for {signal.token_mint}")
                # Put signal back at the end of queue
                self.signal_queue.append(signal)
                return
            
            # Get token data for safety checks
            token_data = await market_data.get_token_data(signal.token_mint)
            if not token_data:
                logger.warning(f"Could not get token data for {signal.token_mint}")
                return
            
            # Perform safety checks
            if not await self._safety_check(token_data, signal):
                logger.warning(f"Safety check failed for {signal.token_mint}")
                return
            
            # Execute buy order
            success = await self._execute_buy(signal, token_data)
            
            if success:
                self.last_buy_time = current_time
                signal_key = f"{signal.token_mint}_{signal.signal_type.value}"
                self.processed_signals.add(signal_key)
            
        except Exception as e:
            logger.error(f"Error processing signal for {signal.token_mint}: {e}")
    
    async def _safety_check(self, token_data: TokenData, signal: TradingSignal) -> bool:
        """Perform safety checks before buying."""
        try:
            # Check liquidity
            if token_data.liquidity < config.min_liquidity_usd:
                logger.warning(f"Insufficient liquidity for {token_data.symbol}: ${token_data.liquidity}")
                return False
            
            # Check holders
            if token_data.holders_count < config.min_holders:
                logger.warning(f"Too few holders for {token_data.symbol}: {token_data.holders_count}")
                return False
            
            # Check dev holding percentage
            if token_data.dev_holding_percent > config.max_dev_holding_percent:
                logger.warning(f"Dev holding too high for {token_data.symbol}: {token_data.dev_holding_percent}%")
                return False
            
            # Check mint authority
            if config.check_mint_authority and token_data.has_mint_authority:
                logger.warning(f"Token has mint authority: {token_data.symbol}")
                return False
            
            # Check wallet balance
            sol_balance = await wallet.get_balance()
            if sol_balance < config.trade_amount_sol * 1.1:  # Include buffer for fees
                logger.warning(f"Insufficient SOL balance: {sol_balance}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error in safety check: {e}")
            return False
    
    async def _execute_buy(self, signal: TradingSignal, token_data: TokenData) -> bool:
        """Execute a buy order."""
        try:
            logger.info(f"Executing buy for {token_data.symbol} ({signal.token_mint})")
            
            # Execute buy through Jupiter
            signature = await jupiter.buy_token(
                token_mint=signal.token_mint,
                sol_amount=config.trade_amount_sol
            )
            
            if not signature:
                logger.error(f"Failed to buy {token_data.symbol}")
                return False
            
            # Get actual token balance after purchase
            token_balance = await wallet.get_balance(signal.token_mint)
            
            # Create position
            position = Position(
                token_mint=signal.token_mint,
                symbol=token_data.symbol,
                amount=token_balance,
                purchase_price_sol=token_data.price_sol,
                purchase_price_usd=token_data.price_usd,
                purchase_timestamp=datetime.now(),
                purchase_signature=signature,
                status=PositionStatus.BOUGHT,
                reason=signal.reason
            )
            
            self.active_positions[signal.token_mint] = position
            self.total_trades += 1
            
            logger.info(
                f"Successfully bought {token_balance} {token_data.symbol} "
                f"for {config.trade_amount_sol} SOL (signature: {signature})"
            )
            
            # Send Telegram notification
            await self._send_buy_notification(position, token_data)
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing buy for {signal.token_mint}: {e}")
            return False
    
    async def _position_monitoring_loop(self):
        """Monitor active positions for sell conditions."""
        while self.running:
            try:
                if self.active_positions:
                    # Check all positions in parallel
                    tasks = []
                    for token_mint, position in self.active_positions.items():
                        if position.status == PositionStatus.BOUGHT:
                            tasks.append(self._check_sell_conditions(position))
                    
                    if tasks:
                        await asyncio.gather(*tasks, return_exceptions=True)
                
                await asyncio.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in position monitoring loop: {e}")
                await asyncio.sleep(10)
    
    async def _check_sell_conditions(self, position: Position):
        """Check if position should be sold."""
        try:
            # Get current token data
            token_data = await market_data.get_token_data(position.token_mint)
            if not token_data:
                return
            
            # Calculate profit
            profit_usd = await jupiter.calculate_profit_usd(
                token_mint=position.token_mint,
                purchase_price_sol=position.purchase_price_sol,
                purchase_amount=position.amount
            )
            
            if profit_usd is None:
                return
            
            # Update position profit
            position.profit_usd = profit_usd
            
            # Check sell conditions
            should_sell = False
            sell_reason = ""
            
            # Condition 1: Profit target reached
            if profit_usd >= config.profit_target_usd:
                should_sell = True
                sell_reason = f"Profit target reached: ${profit_usd:.2f}"
            
            # Condition 2: Price spike detected
            elif await self._check_price_spike(position, token_data):
                should_sell = True
                sell_reason = "Price spike detected"
            
            # Condition 3: Stop loss (optional - can be configured)
            # You might want to add stop loss logic here
            
            if should_sell:
                await self._execute_sell(position, sell_reason)
            
        except Exception as e:
            logger.error(f"Error checking sell conditions for {position.symbol}: {e}")
    
    async def _check_price_spike(self, position: Position, token_data: TokenData) -> bool:
        """Check if there's a price spike for quick selling."""
        try:
            # Calculate how long we've held the position
            hold_time = datetime.now() - position.purchase_timestamp
            
            # Only check for spikes within the configured time window
            if hold_time.total_seconds() <= config.price_spike_time_seconds:
                # Calculate price change percentage
                current_price = token_data.price_usd
                purchase_price = position.purchase_price_usd
                
                if purchase_price > 0:
                    price_change = ((current_price - purchase_price) / purchase_price) * 100
                    
                    if price_change >= config.price_spike_threshold:
                        logger.info(f"Price spike detected for {position.symbol}: {price_change:.2f}%")
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking price spike for {position.symbol}: {e}")
            return False
    
    async def _execute_sell(self, position: Position, reason: str):
        """Execute a sell order."""
        try:
            logger.info(f"Executing sell for {position.symbol}: {reason}")
            
            position.status = PositionStatus.SELLING
            
            # Execute sell through Jupiter
            signature = await jupiter.sell_token(
                token_mint=position.token_mint,
                token_amount=position.amount
            )
            
            if signature:
                position.sell_signature = signature
                position.sell_timestamp = datetime.now()
                position.status = PositionStatus.SOLD
                
                # Update statistics
                self.successful_trades += 1
                self.total_profit_usd += position.profit_usd
                
                logger.info(
                    f"Successfully sold {position.amount} {position.symbol} "
                    f"for profit of ${position.profit_usd:.2f} (signature: {signature})"
                )
                
                # Send Telegram notification
                await self._send_sell_notification(position, reason)
                
                # Remove from active positions
                del self.active_positions[position.token_mint]
                
            else:
                logger.error(f"Failed to sell {position.symbol}")
                position.status = PositionStatus.ERROR
                
        except Exception as e:
            logger.error(f"Error executing sell for {position.symbol}: {e}")
            position.status = PositionStatus.ERROR
    
    async def _volume_monitoring_loop(self):
        """Monitor for high volume tokens."""
        while self.running:
            try:
                current_time = time.time()
                
                # Check volume every minute
                if current_time - self.last_volume_check >= 60:
                    volume_alerts = await market_data.detect_volume_spikes()
                    
                    for alert in volume_alerts:
                        await self.add_buy_signal(
                            token_mint=alert.token_mint,
                            reason=f"High volume detected: ${alert.current_volume:,.0f}",
                            signal_type=SignalType.HIGH_VOLUME,
                            priority="normal"
                        )
                    
                    self.last_volume_check = current_time
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in volume monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def _price_monitoring_loop(self):
        """Monitor for price spikes in existing positions."""
        while self.running:
            try:
                if self.active_positions:
                    current_time = time.time()
                    
                    # Check prices every 10 seconds
                    if current_time - self.last_price_check >= 10:
                        token_mints = list(self.active_positions.keys())
                        spike_tokens = await market_data.monitor_price_spikes(token_mints)
                        
                        # Price spike monitoring is handled in position monitoring
                        # This loop could be used for additional price-based signals
                        
                        self.last_price_check = current_time
                
                await asyncio.sleep(10)
                
            except Exception as e:
                logger.error(f"Error in price monitoring loop: {e}")
                await asyncio.sleep(30)
    
    async def _send_buy_notification(self, position: Position, token_data: TokenData):
        """Send Telegram notification for buy order."""
        try:
            from telegram_bot import telegram_bot
            
            message = (
                f"🟢 BUY ORDER EXECUTED\n"
                f"Token: {position.symbol} ({position.token_mint[:8]}...)\n"
                f"Amount: {position.amount:,.2f} tokens\n"
                f"Price: ${position.purchase_price_usd:.8f}\n"
                f"Cost: {config.trade_amount_sol} SOL\n"
                f"Reason: {position.reason}\n"
                f"Liquidity: ${token_data.liquidity:,.0f}\n"
                f"Signature: {position.purchase_signature}"
            )
            
            await telegram_bot.send_message(message)
            
        except Exception as e:
            logger.error(f"Error sending buy notification: {e}")
    
    async def _send_sell_notification(self, position: Position, reason: str):
        """Send Telegram notification for sell order."""
        try:
            from telegram_bot import telegram_bot
            
            hold_time = position.sell_timestamp - position.purchase_timestamp
            profit_emoji = "🟢" if position.profit_usd > 0 else "🔴"
            
            message = (
                f"{profit_emoji} SELL ORDER EXECUTED\n"
                f"Token: {position.symbol}\n"
                f"Amount: {position.amount:,.2f} tokens\n"
                f"Profit: ${position.profit_usd:.2f}\n"
                f"Hold Time: {hold_time}\n"
                f"Reason: {reason}\n"
                f"Signature: {position.sell_signature}"
            )
            
            await telegram_bot.send_message(message)
            
        except Exception as e:
            logger.error(f"Error sending sell notification: {e}")
    
    def get_performance_stats(self) -> Dict:
        """Get trading performance statistics."""
        win_rate = (self.successful_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        return {
            "total_trades": self.total_trades,
            "successful_trades": self.successful_trades,
            "win_rate": win_rate,
            "total_profit_usd": self.total_profit_usd,
            "active_positions": len(self.active_positions),
            "pending_signals": len(self.signal_queue)
        }


# Global trading engine instance
trading_engine = TradingEngine()