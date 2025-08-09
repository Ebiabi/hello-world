import { LAMPORTS_PER_SOL, PublicKey } from '@solana/web3.js';
import { config } from '../config.js';
import { getQuote, swapWithJupiter } from '../jupiter.js';
import { traderKeypair, connection } from '../solana.js';
import { SOL_MINT } from '../utils/price.js';
import { getMint } from '@solana/spl-token';

export type BuyResult = {
  signature: string;
  amountOutRaw: string; // smallest units
  tokenDecimals: number;
};

export async function fetchTokenDecimals(tokenMint: string): Promise<number> {
  const mint = await getMint(connection, new PublicKey(tokenMint));
  return mint.decimals;
}

export async function buyToken(tokenMint: string): Promise<BuyResult> {
  const amountLamports = Math.floor(config.buyAmountSol * LAMPORTS_PER_SOL);
  const quote = await getQuote({
    inputMint: SOL_MINT,
    outputMint: tokenMint,
    amount: String(amountLamports),
    slippageBps: config.slippageBps,
  });
  const sig = await swapWithJupiter(quote, traderKeypair.publicKey.toBase58());
  const outAmount = quote.outAmount || quote.otherAmountThreshold || '0';
  const decimals = await fetchTokenDecimals(tokenMint);
  return { signature: sig, amountOutRaw: String(outAmount), tokenDecimals: decimals };
}

export async function sellToken(tokenMint: string, amountRaw: string): Promise<string> {
  const quote = await getQuote({
    inputMint: tokenMint,
    outputMint: SOL_MINT,
    amount: amountRaw,
    slippageBps: config.slippageBps,
  });
  const sig = await swapWithJupiter(quote, traderKeypair.publicKey.toBase58());
  return sig;
}