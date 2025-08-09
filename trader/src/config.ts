import dotenv from 'dotenv';
dotenv.config();

export type BotConfig = {
  rpcUrl: string;
  wsUrl: string;
  walletSecretKey: string | undefined;
  buyAmountSol: number;
  slippageBps: number; // 500 = 5%
  spikeThresholdPercent: number; // 10 = 10%
  spikeWindowSeconds: number; // 10 seconds
  takeProfitUsd: number; // $10
  minLiquidityUsd: number; // 25000
  minHolders: number; // 50
  maxDevHoldPercent: number; // 5
  smartWallets: string[]; // base58 addresses
  birdeyeApiKey?: string;
  jupiterBaseUrl: string;
  expressPort: number;
  priorityFeeMicroLamports: number; // initial priority fee per CU
  telegramNotifyUrl?: string; // http endpoint to call for notifications
  tokenPriceCacheSeconds: number;
};

function parseList(value: string | undefined): string[] {
  if (!value) return [];
  return value
    .split(',')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
}

export const config: BotConfig = {
  rpcUrl: process.env.SOLANA_RPC_URL || 'https://api.mainnet-beta.solana.com',
  wsUrl: process.env.SOLANA_WS_URL || 'wss://api.mainnet-beta.solana.com',
  walletSecretKey: process.env.WALLET_SECRET_KEY,
  buyAmountSol: Number(process.env.BUY_AMOUNT_SOL || '0.1'),
  slippageBps: Number(process.env.SLIPPAGE_BPS || '500'),
  spikeThresholdPercent: Number(process.env.SPIKE_THRESHOLD_PERCENT || '10'),
  spikeWindowSeconds: Number(process.env.SPIKE_WINDOW_SEC || '10'),
  takeProfitUsd: Number(process.env.TAKE_PROFIT_USD || '10'),
  minLiquidityUsd: Number(process.env.MIN_LIQ_USD || '25000'),
  minHolders: Number(process.env.MIN_HOLDERS || '50'),
  maxDevHoldPercent: Number(process.env.MAX_DEV_HOLD_PERCENT || '5'),
  smartWallets: parseList(process.env.SMART_WALLETS),
  birdeyeApiKey: process.env.BIRDEYE_API_KEY,
  jupiterBaseUrl: process.env.JUPITER_BASE_URL || 'https://quote-api.jup.ag',
  expressPort: Number(process.env.PORT || '8080'),
  priorityFeeMicroLamports: Number(process.env.PRIORITY_FEE_MICROLAMPORTS || '5000'),
  telegramNotifyUrl: process.env.TELEGRAM_NOTIFY_URL,
  tokenPriceCacheSeconds: Number(process.env.TOKEN_PRICE_CACHE_SEC || '5'),
};