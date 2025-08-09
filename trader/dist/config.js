import dotenv from 'dotenv';
dotenv.config();
function parseList(value) {
    if (!value)
        return [];
    return value
        .split(',')
        .map((s) => s.trim())
        .filter((s) => s.length > 0);
}
export const config = {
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
//# sourceMappingURL=config.js.map