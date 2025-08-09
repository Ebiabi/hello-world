"""Market data system for volume detection and price monitoring."""

import asyncio
import aiohttp
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

from config import (
    config,
    BIRDEYE_BASE_URL,
    BIRDEYE_TOKEN_INFO,
    BIRDEYE_PRICE,
    BIRDEYE_VOLUME,
    DEXSCREENER_BASE_URL,
    DEXSCREENER_TOKEN,
    DEXSCREENER_PAIRS,
    PUMPFUN_API_BASE
)

logger = logging.getLogger(__name__)


@dataclass
class TokenData:
    """Token market data."""
    mint: str
    symbol: str
    name: str
    price_usd: float
    price_sol: float
    volume_24h: float
    volume_5m: float
    liquidity: float
    market_cap: float
    holders_count: int
    dev_holding_percent: float
    has_mint_authority: bool
    last_updated: datetime


@dataclass
class VolumeAlert:
    """Volume spike alert."""
    token_mint: str
    current_volume: float
    threshold_volume: float
    time_window: str
    timestamp: datetime


class MarketDataProvider:
    """Provides market data from multiple sources."""
    
    def __init__(self):
        """Initialize market data provider."""
        self.session = None
        self._token_cache = {}
        self._cache_ttl = 30  # Cache for 30 seconds
        self._last_cache_update = {}
        
        # API headers
        self.birdeye_headers = {}
        if config.birdeye_api_key:
            self.birdeye_headers["X-API-KEY"] = config.birdeye_api_key
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def get_token_data(self, token_mint: str) -> Optional[TokenData]:
        """Get comprehensive token data."""
        try:
            # Check cache first
            if self._is_cached(token_mint):
                return self._token_cache[token_mint]
            
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # Try multiple data sources in parallel
            tasks = [
                self._get_birdeye_data(token_mint),
                self._get_dexscreener_data(token_mint),
                self._get_pumpfun_data(token_mint)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Combine data from different sources
            token_data = self._combine_token_data(token_mint, results)
            
            if token_data:
                # Cache the result
                self._token_cache[token_mint] = token_data
                self._last_cache_update[token_mint] = time.time()
            
            return token_data
            
        except Exception as e:
            logger.error(f"Error getting token data for {token_mint}: {e}")
            return None
    
    def _is_cached(self, token_mint: str) -> bool:
        """Check if token data is cached and still valid."""
        if token_mint not in self._token_cache:
            return False
        
        last_update = self._last_cache_update.get(token_mint, 0)
        return time.time() - last_update < self._cache_ttl
    
    async def _get_birdeye_data(self, token_mint: str) -> Optional[Dict]:
        """Get token data from Birdeye API."""
        try:
            # Get token overview
            overview_url = f"{BIRDEYE_TOKEN_INFO}?address={token_mint}"
            
            async with self.session.get(overview_url, headers=self.birdeye_headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return {"source": "birdeye", "data": data.get("data", {})}
                else:
                    logger.warning(f"Birdeye API returned {response.status} for {token_mint}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting Birdeye data for {token_mint}: {e}")
            return None
    
    async def _get_dexscreener_data(self, token_mint: str) -> Optional[Dict]:
        """Get token data from Dexscreener API."""
        try:
            url = f"{DEXSCREENER_TOKEN}/{token_mint}"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return {"source": "dexscreener", "data": data}
                else:
                    logger.warning(f"Dexscreener API returned {response.status} for {token_mint}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting Dexscreener data for {token_mint}: {e}")
            return None
    
    async def _get_pumpfun_data(self, token_mint: str) -> Optional[Dict]:
        """Get token data from Pump.fun API."""
        try:
            # Note: Pump.fun API might not be publicly documented
            # This is a placeholder implementation
            url = f"{PUMPFUN_API_BASE}/coins/{token_mint}"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return {"source": "pumpfun", "data": data}
                else:
                    return None
                    
        except Exception as e:
            # Pump.fun API might not be available, so we don't log errors
            return None
    
    def _combine_token_data(self, token_mint: str, api_results: List) -> Optional[TokenData]:
        """Combine token data from multiple API sources."""
        try:
            combined_data = {}
            
            for result in api_results:
                if isinstance(result, Exception) or not result:
                    continue
                
                source = result.get("source")
                data = result.get("data", {})
                
                if source == "birdeye" and data:
                    combined_data.update({
                        "symbol": data.get("symbol", ""),
                        "name": data.get("name", ""),
                        "price_usd": float(data.get("price", 0)),
                        "volume_24h": float(data.get("v24h", 0)),
                        "liquidity": float(data.get("liquidity", 0)),
                        "market_cap": float(data.get("mc", 0)),
                        "holders_count": int(data.get("numberHolders", 0))
                    })
                
                elif source == "dexscreener" and data:
                    pairs = data.get("pairs", [])
                    if pairs:
                        pair = pairs[0]  # Use first pair
                        combined_data.update({
                            "symbol": pair.get("baseToken", {}).get("symbol", ""),
                            "name": pair.get("baseToken", {}).get("name", ""),
                            "price_usd": float(pair.get("priceUsd", 0)),
                            "volume_24h": float(pair.get("volume", {}).get("h24", 0)),
                            "liquidity": float(pair.get("liquidity", {}).get("usd", 0)),
                            "market_cap": float(pair.get("marketCap", 0))
                        })
                
                elif source == "pumpfun" and data:
                    combined_data.update({
                        "symbol": data.get("symbol", ""),
                        "name": data.get("name", ""),
                        "price_usd": float(data.get("price", 0)),
                        "volume_24h": float(data.get("volume_24h", 0)),
                        "market_cap": float(data.get("market_cap", 0))
                    })
            
            if not combined_data:
                return None
            
            # Calculate price in SOL (assuming SOL = $100 for now, should get real price)
            price_sol = combined_data.get("price_usd", 0) / 100  # Placeholder
            
            # Calculate 5-minute volume (estimate from 24h volume)
            volume_5m = combined_data.get("volume_24h", 0) / (24 * 12)  # Rough estimate
            
            return TokenData(
                mint=token_mint,
                symbol=combined_data.get("symbol", "UNKNOWN"),
                name=combined_data.get("name", "Unknown Token"),
                price_usd=combined_data.get("price_usd", 0),
                price_sol=price_sol,
                volume_24h=combined_data.get("volume_24h", 0),
                volume_5m=volume_5m,
                liquidity=combined_data.get("liquidity", 0),
                market_cap=combined_data.get("market_cap", 0),
                holders_count=combined_data.get("holders_count", 0),
                dev_holding_percent=0,  # Would need additional analysis
                has_mint_authority=False,  # Would need blockchain analysis
                last_updated=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error combining token data for {token_mint}: {e}")
            return None
    
    async def get_high_volume_tokens(self) -> List[TokenData]:
        """Get tokens with high volume in the last 5 minutes."""
        try:
            # This would typically involve scanning trending tokens from APIs
            # For now, we'll use a simplified approach with Dexscreener
            
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            url = f"{DEXSCREENER_BASE_URL}/dex/search/?q=SOL"
            
            async with self.session.get(url) as response:
                if response.status != 200:
                    return []
                
                data = await response.json()
                pairs = data.get("pairs", [])
                
                high_volume_tokens = []
                
                for pair in pairs[:50]:  # Check top 50 pairs
                    try:
                        # Filter by volume and other criteria
                        volume_24h = float(pair.get("volume", {}).get("h24", 0))
                        liquidity = float(pair.get("liquidity", {}).get("usd", 0))
                        
                        if (volume_24h >= config.min_volume_usd and 
                            liquidity >= config.min_liquidity_usd):
                            
                            base_token = pair.get("baseToken", {})
                            token_mint = base_token.get("address")
                            
                            if token_mint:
                                token_data = await self.get_token_data(token_mint)
                                if token_data and self._passes_safety_filters(token_data):
                                    high_volume_tokens.append(token_data)
                                    
                    except Exception as e:
                        logger.error(f"Error processing pair data: {e}")
                        continue
                
                return high_volume_tokens
                
        except Exception as e:
            logger.error(f"Error getting high volume tokens: {e}")
            return []
    
    def _passes_safety_filters(self, token_data: TokenData) -> bool:
        """Check if token passes safety filters."""
        try:
            # Check minimum liquidity
            if token_data.liquidity < config.min_liquidity_usd:
                return False
            
            # Check minimum holders
            if token_data.holders_count < config.min_holders:
                return False
            
            # Check dev holding percentage (if available)
            if token_data.dev_holding_percent > config.max_dev_holding_percent:
                return False
            
            # Check mint authority (if checking is enabled)
            if config.check_mint_authority and token_data.has_mint_authority:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking safety filters: {e}")
            return False
    
    async def detect_volume_spikes(self) -> List[VolumeAlert]:
        """Detect tokens with volume spikes."""
        try:
            high_volume_tokens = await self.get_high_volume_tokens()
            volume_alerts = []
            
            for token in high_volume_tokens:
                # Calculate if volume in the last 5 minutes exceeds threshold
                estimated_5m_volume = token.volume_24h / (24 * 12)  # Rough estimate
                
                if estimated_5m_volume >= config.min_volume_usd:
                    alert = VolumeAlert(
                        token_mint=token.mint,
                        current_volume=estimated_5m_volume,
                        threshold_volume=config.min_volume_usd,
                        time_window="5m",
                        timestamp=datetime.now()
                    )
                    volume_alerts.append(alert)
            
            return volume_alerts
            
        except Exception as e:
            logger.error(f"Error detecting volume spikes: {e}")
            return []
    
    async def get_token_price_change(self, token_mint: str, time_window: int = 10) -> Optional[float]:
        """Get token price change percentage over time window (seconds)."""
        try:
            # Get current price
            current_data = await self.get_token_data(token_mint)
            if not current_data:
                return None
            
            current_price = current_data.price_usd
            
            # For simplicity, we'll use a placeholder for historical price
            # In production, you'd store price history or use an API with historical data
            # For now, we'll simulate by checking if price increased significantly
            
            # This is a simplified implementation
            # You would need to implement proper price history tracking
            return 0.0  # Placeholder
            
        except Exception as e:
            logger.error(f"Error getting price change for {token_mint}: {e}")
            return None
    
    async def monitor_price_spikes(self, tokens: List[str]) -> List[str]:
        """Monitor tokens for price spikes."""
        try:
            spike_tokens = []
            
            for token_mint in tokens:
                price_change = await self.get_token_price_change(
                    token_mint, 
                    config.price_spike_time_seconds
                )
                
                if (price_change is not None and 
                    price_change >= config.price_spike_threshold):
                    spike_tokens.append(token_mint)
                    logger.info(f"Price spike detected for {token_mint}: {price_change:.2f}%")
            
            return spike_tokens
            
        except Exception as e:
            logger.error(f"Error monitoring price spikes: {e}")
            return []


# Global market data provider instance
market_data = MarketDataProvider()