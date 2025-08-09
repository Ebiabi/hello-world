import axios from 'axios';
import { VersionedTransaction } from '@solana/web3.js';
import { connection, traderKeypair } from './solana.js';
import { config } from './config.js';

const QUOTE_URL = `${config.jupiterBaseUrl}/v6/quote`;
const SWAP_URL = `${config.jupiterBaseUrl}/v6/swap`; // returns serialized tx

export type QuoteParams = {
  inputMint: string;
  outputMint: string;
  amount: string; // in smallest units
  slippageBps: number;
};

export type QuoteResponse = any;

export async function getQuote(params: QuoteParams): Promise<QuoteResponse> {
  const { data } = await axios.get(QUOTE_URL, { params });
  if (!data || !data.data || data.data.length === 0) throw new Error('Invalid quote response');
  return data.data[0];
}

export async function swapWithJupiter(
  quoteResponse: QuoteResponse,
  userPublicKeyBase58: string,
  { retries = 3 }: { retries?: number } = {}
): Promise<string> {
  let feeLamports = config.priorityFeeMicroLamports * 1000;
  let lastError: unknown;
  for (let attempt = 0; attempt < retries; attempt++) {
    try {
      const { data } = await axios.post(SWAP_URL, {
        quoteResponse,
        userPublicKey: userPublicKeyBase58,
        wrapAndUnwrapSol: true,
        useSharedAccounts: true,
        dynamicComputeUnitLimit: true,
        prioritizationFeeLamports: Math.floor(feeLamports),
      });
      const swapTxBase64 = data?.swapTransaction;
      if (!swapTxBase64) throw new Error('Invalid swap response');
      const swapTx = VersionedTransaction.deserialize(Buffer.from(swapTxBase64, 'base64'));
      swapTx.sign([traderKeypair]);
      const sig = await connection.sendTransaction(swapTx, { skipPreflight: false, maxRetries: 3 });
      await connection.confirmTransaction(sig, 'confirmed');
      return sig;
    } catch (err) {
      lastError = err;
      feeLamports *= 1.5;
    }
  }
  throw lastError;
}