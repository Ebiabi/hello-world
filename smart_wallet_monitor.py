"""Smart wallet monitoring system for copy trading."""

import asyncio
import aiohttp
import time
from typing import List, Dict, Optional, Set
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from solana.rpc.async_api import AsyncClient
from solana.publickey import PublicKey
from solders.signature import Signature

from config import config, DEXSCREENER_BASE_URL
from solana_wallet import wallet

logger = logging.getLogger(__name__)


@dataclass
class WalletTransaction:
    """Represents a wallet transaction."""
    signature: str
    wallet_address: str
    token_mint: str
    amount: float
    transaction_type: str  # 'buy' or 'sell'
    timestamp: datetime
    program_id: str


class SmartWalletMonitor:
    """Monitors smart wallets for trading activity."""
    
    def __init__(self):
        """Initialize the smart wallet monitor."""
        self.rpc_client = AsyncClient(config.solana_rpc_url)
        self.session = None
        self.smart_wallets = config.get_smart_wallets_list()
        self.processed_signatures: Set[str] = set()
        self.last_check_time = {}
        self.running = False
        
        # Known DEX program IDs for filtering
        self.dex_programs = {
            "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4",  # Jupiter
            "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8",  # Raydium
            "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM",  # Orca
            "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc",   # Whirlpool
            "PhoeNiX7VgZ8MrR8NuCeNF6Xk7LfzVnKXxVGqhLjN2Q"    # Phoenix
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
        await self.rpc_client.close()
    
    async def start_monitoring(self):
        """Start monitoring smart wallets."""
        if not self.smart_wallets:
            logger.warning("No smart wallets configured for monitoring")
            return
        
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        self.running = True
        logger.info(f"Starting monitoring of {len(self.smart_wallets)} smart wallets")
        
        # Initialize last check times
        for wallet_addr in self.smart_wallets:
            self.last_check_time[wallet_addr] = datetime.now()
        
        while self.running:
            try:
                tasks = []
                for wallet_addr in self.smart_wallets:
                    tasks.append(self.check_wallet_activity(wallet_addr))
                
                # Check all wallets in parallel
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                new_transactions = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.error(f"Error checking wallet {self.smart_wallets[i]}: {result}")
                    elif result:
                        new_transactions.extend(result)
                
                # Process new transactions
                if new_transactions:
                    await self.process_new_transactions(new_transactions)
                
                # Wait before next check
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(30)  # Wait longer on error
    
    def stop_monitoring(self):
        """Stop monitoring smart wallets."""
        self.running = False
        logger.info("Stopping smart wallet monitoring")
    
    async def check_wallet_activity(self, wallet_address: str) -> List[WalletTransaction]:
        """Check a specific wallet for new activity."""
        try:
            public_key = PublicKey(wallet_address)
            
            # Get recent signatures
            response = await self.rpc_client.get_signatures_for_address(
                public_key,
                limit=20  # Check last 20 transactions
            )
            
            new_transactions = []
            current_time = datetime.now()
            
            for sig_info in response.value:
                signature = str(sig_info.signature)
                
                # Skip if already processed
                if signature in self.processed_signatures:
                    continue
                
                # Skip if too old (older than 5 minutes)
                if sig_info.block_time:
                    tx_time = datetime.fromtimestamp(sig_info.block_time)
                    if current_time - tx_time > timedelta(minutes=5):
                        continue
                
                # Get transaction details
                transaction = await self.get_transaction_details(signature)
                
                if transaction and self.is_dex_transaction(transaction):
                    parsed_tx = await self.parse_dex_transaction(
                        signature, wallet_address, transaction
                    )
                    
                    if parsed_tx:
                        new_transactions.append(parsed_tx)
                        self.processed_signatures.add(signature)
            
            return new_transactions
            
        except Exception as e:
            logger.error(f"Error checking wallet activity for {wallet_address}: {e}")
            return []
    
    async def get_transaction_details(self, signature: str) -> Optional[Dict]:
        """Get detailed transaction information."""
        try:
            sig_obj = Signature.from_string(signature)
            response = await self.rpc_client.get_transaction(sig_obj)
            
            if response.value:
                return response.value
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting transaction details for {signature}: {e}")
            return None
    
    def is_dex_transaction(self, transaction: Dict) -> bool:
        """Check if transaction is a DEX transaction."""
        try:
            if not transaction.get("transaction"):
                return False
            
            message = transaction["transaction"].get("message", {})
            instructions = message.get("instructions", [])
            
            # Check if any instruction uses a known DEX program
            for instruction in instructions:
                program_id = instruction.get("programId")
                if program_id in self.dex_programs:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking if transaction is DEX transaction: {e}")
            return False
    
    async def parse_dex_transaction(
        self, 
        signature: str, 
        wallet_address: str, 
        transaction: Dict
    ) -> Optional[WalletTransaction]:
        """Parse a DEX transaction to extract relevant information."""
        try:
            # This is a simplified parser - in production you'd want more sophisticated parsing
            # based on the specific DEX program and instruction types
            
            meta = transaction.get("meta", {})
            pre_balances = meta.get("preTokenBalances", [])
            post_balances = meta.get("postTokenBalances", [])
            
            # Find token balance changes
            token_changes = {}
            
            # Calculate balance changes
            for pre_balance in pre_balances:
                owner = pre_balance.get("owner")
                if owner == wallet_address:
                    mint = pre_balance.get("mint")
                    amount = float(pre_balance.get("uiTokenAmount", {}).get("uiAmount", 0))
                    token_changes[mint] = -amount  # Negative for pre-balance
            
            for post_balance in post_balances:
                owner = post_balance.get("owner")
                if owner == wallet_address:
                    mint = post_balance.get("mint")
                    amount = float(post_balance.get("uiTokenAmount", {}).get("uiAmount", 0))
                    if mint in token_changes:
                        token_changes[mint] += amount
                    else:
                        token_changes[mint] = amount
            
            # Find the largest positive change (likely the token being bought)
            largest_increase = 0
            target_mint = None
            transaction_type = "unknown"
            
            for mint, change in token_changes.items():
                if change > largest_increase:
                    largest_increase = change
                    target_mint = mint
                    transaction_type = "buy"
            
            if not target_mint or largest_increase <= 0:
                return None
            
            # Get block time
            block_time = transaction.get("blockTime")
            timestamp = datetime.fromtimestamp(block_time) if block_time else datetime.now()
            
            # Get program ID from first instruction
            message = transaction["transaction"].get("message", {})
            instructions = message.get("instructions", [])
            program_id = instructions[0].get("programId") if instructions else "unknown"
            
            return WalletTransaction(
                signature=signature,
                wallet_address=wallet_address,
                token_mint=target_mint,
                amount=largest_increase,
                transaction_type=transaction_type,
                timestamp=timestamp,
                program_id=program_id
            )
            
        except Exception as e:
            logger.error(f"Error parsing DEX transaction {signature}: {e}")
            return None
    
    async def process_new_transactions(self, transactions: List[WalletTransaction]):
        """Process new transactions from smart wallets."""
        try:
            for tx in transactions:
                logger.info(
                    f"Smart wallet {tx.wallet_address} {tx.transaction_type} "
                    f"{tx.amount} of {tx.token_mint} (signature: {tx.signature})"
                )
                
                # Trigger copy trade if it's a buy transaction
                if tx.transaction_type == "buy" and tx.token_mint:
                    await self.trigger_copy_trade(tx)
                    
        except Exception as e:
            logger.error(f"Error processing new transactions: {e}")
    
    async def trigger_copy_trade(self, transaction: WalletTransaction):
        """Trigger a copy trade based on smart wallet activity."""
        try:
            from trading_engine import trading_engine
            
            logger.info(f"Triggering copy trade for token {transaction.token_mint}")
            
            # Add to trading queue
            await trading_engine.add_buy_signal(
                token_mint=transaction.token_mint,
                reason=f"Copy trade from smart wallet {transaction.wallet_address}",
                priority="high"
            )
            
        except Exception as e:
            logger.error(f"Error triggering copy trade: {e}")
    
    async def get_wallet_info_from_dexscreener(self, wallet_address: str) -> Optional[Dict]:
        """Get wallet information from Dexscreener."""
        try:
            if not self.session:
                return None
            
            # Note: This is a placeholder - Dexscreener doesn't have a public wallet info API
            # You might need to use other services like Solscan API for wallet analytics
            return None
            
        except Exception as e:
            logger.error(f"Error getting wallet info from Dexscreener: {e}")
            return None
    
    async def validate_smart_wallet(self, wallet_address: str) -> bool:
        """Validate if a wallet is worth monitoring based on performance."""
        try:
            # Get recent transaction history
            public_key = PublicKey(wallet_address)
            response = await self.rpc_client.get_signatures_for_address(
                public_key,
                limit=100
            )
            
            if not response.value:
                return False
            
            # Count successful trades in the last 30 days
            current_time = datetime.now()
            successful_trades = 0
            
            for sig_info in response.value:
                if sig_info.block_time:
                    tx_time = datetime.fromtimestamp(sig_info.block_time)
                    if current_time - tx_time > timedelta(days=30):
                        break
                    
                    # Simple heuristic: if transaction was successful, count it
                    if sig_info.err is None:
                        successful_trades += 1
            
            # Consider wallet good if it has at least 10 successful trades in 30 days
            return successful_trades >= 10
            
        except Exception as e:
            logger.error(f"Error validating smart wallet {wallet_address}: {e}")
            return False


# Global smart wallet monitor instance
smart_wallet_monitor = SmartWalletMonitor()