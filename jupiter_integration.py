"""Jupiter aggregator integration for DEX trading on Solana."""

import asyncio
import aiohttp
import json
import base64
from typing import Optional, Dict, Any, List
from decimal import Decimal
import logging

from solders.transaction import VersionedTransaction
from solders.message import from_bytes as message_from_bytes

from config import (
    config, 
    JUPITER_QUOTE_API, 
    JUPITER_SWAP_API, 
    JUPITER_PRICE_API,
    WSOL_MINT,
    SOLANA_DECIMALS
)
from solana_wallet import wallet

logger = logging.getLogger(__name__)


class JupiterIntegration:
    """Handles Jupiter aggregator integration for DEX trading."""
    
    def __init__(self):
        """Initialize Jupiter integration."""
        self.session = None
        self._price_cache = {}
        self._cache_ttl = 5  # Cache prices for 5 seconds
        self._last_cache_update = 0
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def get_quote(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 500  # 5% default slippage
    ) -> Optional[Dict]:
        """Get a quote for a swap."""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            params = {
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": str(amount),
                "slippageBps": str(slippage_bps),
                "swapMode": "ExactIn",
                "dexes": "Raydium,Orca,Whirlpool,Phoenix,Lifinity,Meteora",  # Include major DEXes
                "maxAccounts": "20"
            }
            
            async with self.session.get(JUPITER_QUOTE_API, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    logger.info(f"Got quote: {amount} {input_mint} -> {data.get('outAmount', 0)} {output_mint}")
                    return data
                else:
                    text = await response.text()
                    logger.error(f"Failed to get quote: {response.status} - {text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting quote: {e}")
            return None
    
    async def get_swap_transaction(
        self,
        quote: Dict,
        user_public_key: str,
        wrap_unwrap_sol: bool = True,
        compute_unit_price_micro_lamports: int = None
    ) -> Optional[VersionedTransaction]:
        """Get a swap transaction from a quote."""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # Set priority fee if not provided
            if compute_unit_price_micro_lamports is None:
                compute_unit_price_micro_lamports = int(config.priority_fee_sol * 1_000_000_000_000_000)
            
            payload = {
                "quoteResponse": quote,
                "userPublicKey": user_public_key,
                "wrapAndUnwrapSol": wrap_unwrap_sol,
                "computeUnitPriceMicroLamports": compute_unit_price_micro_lamports,
                "prioritizationFeeLamports": "auto"
            }
            
            async with self.session.post(
                JUPITER_SWAP_API,
                json=payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Decode the transaction
                    swap_transaction_bytes = base64.b64decode(data["swapTransaction"])
                    transaction = VersionedTransaction.from_bytes(swap_transaction_bytes)
                    
                    logger.info(f"Generated swap transaction")
                    return transaction
                else:
                    text = await response.text()
                    logger.error(f"Failed to get swap transaction: {response.status} - {text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting swap transaction: {e}")
            return None
    
    async def buy_token(
        self,
        token_mint: str,
        sol_amount: float,
        slippage_bps: int = None
    ) -> Optional[str]:
        """Buy a token with SOL."""
        try:
            if slippage_bps is None:
                slippage_bps = int(config.slippage_tolerance * 100)  # Convert percentage to basis points
            
            # Convert SOL amount to lamports
            sol_lamports = int(sol_amount * (10 ** SOLANA_DECIMALS))
            
            logger.info(f"Attempting to buy {token_mint} with {sol_amount} SOL")
            
            # Get quote
            quote = await self.get_quote(
                input_mint=WSOL_MINT,
                output_mint=token_mint,
                amount=sol_lamports,
                slippage_bps=slippage_bps
            )
            
            if not quote:
                logger.error("Failed to get quote for buy order")
                return None
            
            # Get swap transaction
            transaction = await self.get_swap_transaction(
                quote=quote,
                user_public_key=str(wallet.public_key)
            )
            
            if not transaction:
                logger.error("Failed to generate swap transaction")
                return None
            
            # Send transaction
            signature = await wallet.send_versioned_transaction(transaction)
            
            if signature:
                out_amount = int(quote.get("outAmount", 0))
                logger.info(f"Buy successful! Signature: {signature}, Got {out_amount} tokens")
                return signature
            else:
                logger.error("Failed to send buy transaction")
                return None
                
        except Exception as e:
            logger.error(f"Error buying token {token_mint}: {e}")
            return None
    
    async def sell_token(
        self,
        token_mint: str,
        token_amount: Optional[float] = None,
        slippage_bps: int = None
    ) -> Optional[str]:
        """Sell a token for SOL."""
        try:
            if slippage_bps is None:
                slippage_bps = int(config.slippage_tolerance * 100)
            
            # Get token balance if amount not specified
            if token_amount is None:
                token_balance = await wallet.get_balance(token_mint)
                if token_balance <= 0:
                    logger.warning(f"No balance found for token {token_mint}")
                    return None
                token_amount = token_balance
            
            # Get token info to determine decimals
            token_info = await self.get_token_info(token_mint)
            decimals = token_info.get("decimals", 9) if token_info else 9
            
            # Convert token amount to smallest unit
            token_raw_amount = int(token_amount * (10 ** decimals))
            
            logger.info(f"Attempting to sell {token_amount} of {token_mint}")
            
            # Get quote
            quote = await self.get_quote(
                input_mint=token_mint,
                output_mint=WSOL_MINT,
                amount=token_raw_amount,
                slippage_bps=slippage_bps
            )
            
            if not quote:
                logger.error("Failed to get quote for sell order")
                return None
            
            # Get swap transaction
            transaction = await self.get_swap_transaction(
                quote=quote,
                user_public_key=str(wallet.public_key)
            )
            
            if not transaction:
                logger.error("Failed to generate swap transaction")
                return None
            
            # Send transaction
            signature = await wallet.send_versioned_transaction(transaction)
            
            if signature:
                out_amount = int(quote.get("outAmount", 0)) / (10 ** SOLANA_DECIMALS)
                logger.info(f"Sell successful! Signature: {signature}, Got {out_amount} SOL")
                return signature
            else:
                logger.error("Failed to send sell transaction")
                return None
                
        except Exception as e:
            logger.error(f"Error selling token {token_mint}: {e}")
            return None
    
    async def get_price(self, token_mint: str, vs_currency: str = "SOL") -> Optional[float]:
        """Get token price."""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # Check cache first
            cache_key = f"{token_mint}_{vs_currency}"
            current_time = asyncio.get_event_loop().time()
            
            if (cache_key in self._price_cache and 
                current_time - self._last_cache_update < self._cache_ttl):
                return self._price_cache[cache_key]
            
            params = {
                "ids": token_mint,
                "vsToken": WSOL_MINT if vs_currency == "SOL" else vs_currency
            }
            
            async with self.session.get(JUPITER_PRICE_API, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    price_data = data.get("data", {}).get(token_mint)
                    
                    if price_data:
                        price = float(price_data.get("price", 0))
                        # Update cache
                        self._price_cache[cache_key] = price
                        self._last_cache_update = current_time
                        return price
                
                logger.warning(f"Failed to get price for {token_mint}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting price for {token_mint}: {e}")
            return None
    
    async def get_token_info(self, token_mint: str) -> Optional[Dict]:
        """Get token information."""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # Use a simple method to get token info via Jupiter's token list
            # This is a fallback - in production you might want to use a dedicated token info API
            async with self.session.get(f"https://token.jup.ag/strict") as response:
                if response.status == 200:
                    tokens = await response.json()
                    for token in tokens:
                        if token.get("address") == token_mint:
                            return token
                
                logger.warning(f"Token info not found for {token_mint}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting token info for {token_mint}: {e}")
            return None
    
    async def calculate_profit_usd(
        self,
        token_mint: str,
        purchase_price_sol: float,
        purchase_amount: float,
        current_sol_price_usd: float = None
    ) -> Optional[float]:
        """Calculate profit in USD for a token position."""
        try:
            # Get current token price in SOL
            current_price_sol = await self.get_price(token_mint, "SOL")
            if not current_price_sol:
                return None
            
            # Get SOL price in USD if not provided
            if current_sol_price_usd is None:
                current_sol_price_usd = await self.get_sol_price_usd()
                if not current_sol_price_usd:
                    return None
            
            # Calculate current value
            current_value_sol = current_price_sol * purchase_amount
            current_value_usd = current_value_sol * current_sol_price_usd
            
            # Calculate purchase value
            purchase_value_sol = purchase_price_sol * purchase_amount
            purchase_value_usd = purchase_value_sol * current_sol_price_usd
            
            # Calculate profit
            profit_usd = current_value_usd - purchase_value_usd
            
            logger.debug(f"Profit calculation for {token_mint}: {profit_usd:.2f} USD")
            return profit_usd
            
        except Exception as e:
            logger.error(f"Error calculating profit for {token_mint}: {e}")
            return None
    
    async def get_sol_price_usd(self) -> Optional[float]:
        """Get SOL price in USD."""
        try:
            # Use a simple price API - you might want to use a more reliable source
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            async with self.session.get("https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd") as response:
                if response.status == 200:
                    data = await response.json()
                    return float(data.get("solana", {}).get("usd", 0))
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting SOL price in USD: {e}")
            return None
    
    async def close(self):
        """Close the session."""
        if self.session:
            await self.session.close()


# Global Jupiter integration instance
jupiter = JupiterIntegration()