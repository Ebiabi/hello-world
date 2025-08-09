"""Configuration management for the Solana memecoin trading bot."""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator
from decimal import Decimal


class Config(BaseSettings):
    """Configuration settings for the trading bot."""
    
    # Telegram Configuration
    telegram_bot_token: str
    telegram_chat_id: str
    
    # Solana Configuration
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    solana_private_key: str
    solana_wallet_address: str
    
    # Trading Configuration
    trade_amount_sol: float = 0.1
    slippage_tolerance: float = 5.0
    profit_target_usd: float = 10.0
    price_spike_threshold: float = 10.0
    price_spike_time_seconds: int = 10
    
    # Smart Wallets to Monitor
    smart_wallets: str = ""
    
    # Volume Detection Configuration
    min_volume_usd: float = 100000.0
    volume_time_window_minutes: int = 5
    min_liquidity_usd: float = 25000.0
    min_holders: int = 50
    
    # Safety Filters
    max_dev_holding_percent: float = 5.0
    check_mint_authority: bool = True
    retry_attempts: int = 3
    priority_fee_sol: float = 0.01
    
    # API Keys
    birdeye_api_key: Optional[str] = None
    dexscreener_api_key: Optional[str] = None
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @validator("smart_wallets")
    def validate_smart_wallets(cls, v):
        """Validate and parse smart wallet addresses."""
        if not v.strip():
            return []
        wallets = [wallet.strip() for wallet in v.split(",") if wallet.strip()]
        # Basic validation for Solana addresses (should be 44 characters)
        for wallet in wallets:
            if len(wallet) < 32 or len(wallet) > 44:
                raise ValueError(f"Invalid wallet address: {wallet}")
        return wallets
    
    @validator("slippage_tolerance", "price_spike_threshold", "max_dev_holding_percent")
    def validate_percentages(cls, v):
        """Validate percentage values."""
        if v < 0 or v > 100:
            raise ValueError("Percentage values must be between 0 and 100")
        return v
    
    @validator("trade_amount_sol", "priority_fee_sol")
    def validate_sol_amounts(cls, v):
        """Validate SOL amounts."""
        if v <= 0:
            raise ValueError("SOL amounts must be positive")
        return v
    
    @validator("profit_target_usd", "min_volume_usd", "min_liquidity_usd")
    def validate_usd_amounts(cls, v):
        """Validate USD amounts."""
        if v <= 0:
            raise ValueError("USD amounts must be positive")
        return v
    
    def get_smart_wallets_list(self) -> List[str]:
        """Get the list of smart wallet addresses."""
        if isinstance(self.smart_wallets, list):
            return self.smart_wallets
        return self.smart_wallets.split(",") if self.smart_wallets else []


# Global configuration instance
config = Config()


# Constants
SOLANA_DECIMALS = 9
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
WSOL_MINT = "So11111111111111111111111111111111111111112"

# Jupiter API endpoints
JUPITER_QUOTE_API = "https://quote-api.jup.ag/v6/quote"
JUPITER_SWAP_API = "https://quote-api.jup.ag/v6/swap"
JUPITER_PRICE_API = "https://price.jup.ag/v4/price"

# Birdeye API endpoints
BIRDEYE_BASE_URL = "https://public-api.birdeye.so"
BIRDEYE_TOKEN_INFO = f"{BIRDEYE_BASE_URL}/defi/token_overview"
BIRDEYE_PRICE = f"{BIRDEYE_BASE_URL}/defi/price"
BIRDEYE_VOLUME = f"{BIRDEYE_BASE_URL}/defi/v3/token/trade-data/single"

# Dexscreener API endpoints
DEXSCREENER_BASE_URL = "https://api.dexscreener.com/latest"
DEXSCREENER_TOKEN = f"{DEXSCREENER_BASE_URL}/dex/tokens"
DEXSCREENER_PAIRS = f"{DEXSCREENER_BASE_URL}/dex/pairs/solana"

# Pump.fun API (note: this is not official, might need to be updated)
PUMPFUN_API_BASE = "https://frontend-api.pump.fun"

# Common Solana program IDs
JUPITER_PROGRAM_ID = "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4"
RAYDIUM_PROGRAM_ID = "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8"
ORCA_PROGRAM_ID = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"