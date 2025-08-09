"""Solana wallet management and transaction handling."""

import asyncio
import base58
import json
import time
from typing import Optional, Dict, Any, List
from decimal import Decimal
import logging

from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment
from solana.rpc.types import TxOpts
from solana.transaction import Transaction
from solana.publickey import PublicKey
from solana.keypair import Keypair
from solders.transaction import VersionedTransaction
from solders.message import to_bytes_versioned
from solders.signature import Signature

from config import config, SOLANA_DECIMALS, WSOL_MINT

logger = logging.getLogger(__name__)


class SolanaWallet:
    """Manages Solana wallet operations and transactions."""
    
    def __init__(self):
        """Initialize the Solana wallet manager."""
        self.rpc_client = AsyncClient(config.solana_rpc_url)
        self.keypair = self._load_keypair()
        self.public_key = self.keypair.public_key
        self.commitment = Commitment("confirmed")
        
    def _load_keypair(self) -> Keypair:
        """Load keypair from private key."""
        try:
            # Decode the base58 private key
            private_key_bytes = base58.b58decode(config.solana_private_key)
            return Keypair.from_secret_key(private_key_bytes)
        except Exception as e:
            logger.error(f"Failed to load keypair: {e}")
            raise ValueError("Invalid private key format")
    
    async def get_balance(self, token_mint: Optional[str] = None) -> float:
        """Get wallet balance for SOL or SPL token."""
        try:
            if token_mint is None or token_mint == WSOL_MINT:
                # Get SOL balance
                response = await self.rpc_client.get_balance(
                    self.public_key, 
                    commitment=self.commitment
                )
                return float(response.value) / (10 ** SOLANA_DECIMALS)
            else:
                # Get SPL token balance
                token_accounts = await self.get_token_accounts(token_mint)
                if not token_accounts:
                    return 0.0
                
                total_balance = 0.0
                for account in token_accounts:
                    balance = account.get("account", {}).get("data", {}).get("parsed", {}).get("info", {}).get("tokenAmount", {})
                    if balance:
                        total_balance += float(balance.get("uiAmount", 0))
                
                return total_balance
                
        except Exception as e:
            logger.error(f"Failed to get balance for {token_mint}: {e}")
            return 0.0
    
    async def get_token_accounts(self, token_mint: str) -> List[Dict]:
        """Get token accounts for a specific mint."""
        try:
            response = await self.rpc_client.get_token_accounts_by_owner(
                self.public_key,
                {"mint": PublicKey(token_mint)},
                commitment=self.commitment
            )
            return response.value or []
        except Exception as e:
            logger.error(f"Failed to get token accounts for {token_mint}: {e}")
            return []
    
    async def get_largest_token_account(self, token_mint: str) -> Optional[str]:
        """Get the largest token account for a specific mint."""
        try:
            accounts = await self.get_token_accounts(token_mint)
            if not accounts:
                return None
            
            largest_account = None
            largest_balance = 0
            
            for account in accounts:
                balance_info = account.get("account", {}).get("data", {}).get("parsed", {}).get("info", {}).get("tokenAmount", {})
                balance = float(balance_info.get("amount", 0))
                
                if balance > largest_balance:
                    largest_balance = balance
                    largest_account = account.get("pubkey")
            
            return str(largest_account) if largest_account else None
            
        except Exception as e:
            logger.error(f"Failed to get largest token account for {token_mint}: {e}")
            return None
    
    async def send_transaction(self, transaction: Transaction, skip_preflight: bool = True) -> Optional[str]:
        """Send a transaction to the Solana network."""
        try:
            # Set priority fee for faster confirmation
            priority_fee_ix = self._create_priority_fee_instruction()
            if priority_fee_ix:
                transaction.add(priority_fee_ix)
            
            # Sign and send transaction
            response = await self.rpc_client.send_transaction(
                transaction,
                self.keypair,
                opts=TxOpts(
                    skip_preflight=skip_preflight,
                    preflight_commitment=self.commitment
                )
            )
            
            if response.value:
                signature = str(response.value)
                logger.info(f"Transaction sent with signature: {signature}")
                
                # Wait for confirmation
                confirmed = await self.wait_for_confirmation(signature)
                if confirmed:
                    logger.info(f"Transaction confirmed: {signature}")
                    return signature
                else:
                    logger.error(f"Transaction failed to confirm: {signature}")
                    return None
            
        except Exception as e:
            logger.error(f"Failed to send transaction: {e}")
            return None
    
    async def send_versioned_transaction(self, transaction: VersionedTransaction) -> Optional[str]:
        """Send a versioned transaction to the Solana network."""
        try:
            # Sign the transaction
            transaction.sign([self.keypair])
            
            # Send transaction
            response = await self.rpc_client.send_raw_transaction(
                to_bytes_versioned(transaction),
                opts=TxOpts(skip_preflight=True)
            )
            
            if response.value:
                signature = str(response.value)
                logger.info(f"Versioned transaction sent with signature: {signature}")
                
                # Wait for confirmation
                confirmed = await self.wait_for_confirmation(signature)
                if confirmed:
                    logger.info(f"Versioned transaction confirmed: {signature}")
                    return signature
                else:
                    logger.error(f"Versioned transaction failed to confirm: {signature}")
                    return None
                    
        except Exception as e:
            logger.error(f"Failed to send versioned transaction: {e}")
            return None
    
    async def wait_for_confirmation(self, signature: str, timeout: int = 60) -> bool:
        """Wait for transaction confirmation."""
        try:
            signature_obj = Signature.from_string(signature)
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                response = await self.rpc_client.get_signature_statuses([signature_obj])
                
                if response.value and response.value[0]:
                    status = response.value[0]
                    if status.confirmation_status == "confirmed" or status.confirmation_status == "finalized":
                        if status.err is None:
                            return True
                        else:
                            logger.error(f"Transaction failed with error: {status.err}")
                            return False
                
                await asyncio.sleep(2)
            
            logger.error(f"Transaction confirmation timeout: {signature}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to wait for confirmation: {e}")
            return False
    
    def _create_priority_fee_instruction(self):
        """Create a priority fee instruction for faster transaction processing."""
        try:
            from solana.transaction import TransactionInstruction
            from solana.publickey import PublicKey
            
            # Compute budget program ID
            compute_budget_program = PublicKey("ComputeBudget111111111111111111111111111111")
            
            # Priority fee in microlamports (1 SOL = 1,000,000,000 lamports = 1,000,000,000,000,000 microlamports)
            priority_fee_microlamports = int(config.priority_fee_sol * 1_000_000_000_000_000)
            
            # Create instruction data
            instruction_data = bytes([3]) + priority_fee_microlamports.to_bytes(8, byteorder="little")
            
            return TransactionInstruction(
                keys=[],
                program_id=compute_budget_program,
                data=instruction_data
            )
            
        except Exception as e:
            logger.error(f"Failed to create priority fee instruction: {e}")
            return None
    
    async def get_recent_transactions(self, limit: int = 10) -> List[Dict]:
        """Get recent transactions for the wallet."""
        try:
            response = await self.rpc_client.get_signatures_for_address(
                self.public_key,
                limit=limit,
                commitment=self.commitment
            )
            
            transactions = []
            for sig_info in response.value:
                if sig_info.signature:
                    tx_response = await self.rpc_client.get_transaction(
                        Signature.from_string(str(sig_info.signature)),
                        commitment=self.commitment
                    )
                    if tx_response.value:
                        transactions.append({
                            "signature": str(sig_info.signature),
                            "slot": sig_info.slot,
                            "blockTime": sig_info.block_time,
                            "transaction": tx_response.value
                        })
            
            return transactions
            
        except Exception as e:
            logger.error(f"Failed to get recent transactions: {e}")
            return []
    
    async def estimate_transaction_fee(self, transaction: Transaction) -> float:
        """Estimate transaction fee in SOL."""
        try:
            response = await self.rpc_client.get_fee_for_message(
                transaction.compile_message(),
                commitment=self.commitment
            )
            
            if response.value:
                return float(response.value) / (10 ** SOLANA_DECIMALS)
            
            # Fallback to estimated fee
            return 0.001
            
        except Exception as e:
            logger.error(f"Failed to estimate transaction fee: {e}")
            return 0.001
    
    async def close(self):
        """Close the RPC client connection."""
        try:
            await self.rpc_client.close()
        except Exception as e:
            logger.error(f"Failed to close RPC client: {e}")


# Global wallet instance
wallet = SolanaWallet()