import axios from 'axios';
import { config } from './config.js';
import { loadKeypair } from './solana.js';
import { logger } from './utils/logger.js';
import { buyToken } from './trading/executor.js';
import { runScamFilters } from './utils/filters.js';
import { SmartWalletWatcher } from './watchers/smartWalletWatcher.js';
import { VolumeWatcher } from './watchers/volumeWatcher.js';
import { PositionManager } from './trading/positionManager.js';
import { startApiServer } from './api/server.js';
import { getUsdPrice } from './utils/price.js';
let afkMode = false;
let positionManager;
async function notify(text) {
    if (!config.telegramNotifyUrl) {
        logger.info({ text }, 'Notify');
        return;
    }
    try {
        await axios.post(config.telegramNotifyUrl, { text });
    }
    catch (err) {
        logger.warn({ err }, 'Failed to notify');
    }
}
async function handleCandidateToken(tokenMint) {
    const filters = await runScamFilters(tokenMint);
    if (!filters.ok) {
        logger.info({ tokenMint, reasons: filters.reasons }, 'Skipped by filters');
        return;
    }
    await notify(`Buying token ${tokenMint} (liq: $${filters.liquidityUsd})`);
    try {
        const entryPrice = await getUsdPrice(tokenMint);
        const buy = await buyToken(tokenMint);
        await notify(`Bought ${tokenMint}. Tx: ${buy.signature}`);
        if (entryPrice) {
            positionManager.addPosition({
                tokenMint,
                amountRaw: buy.amountOutRaw,
                tokenDecimals: buy.tokenDecimals,
                entryPriceUsd: entryPrice,
                entryTs: Date.now(),
                runningMinPriceUsd: entryPrice,
            });
        }
    }
    catch (err) {
        await notify(`Buy failed for ${tokenMint}: ${String(err)}`);
    }
}
async function main() {
    loadKeypair();
    positionManager = new PositionManager(notify);
    positionManager.start();
    const smartWatcher = new SmartWalletWatcher(async (evt) => {
        if (!afkMode)
            return;
        await notify(`Smart wallet ${evt.wallet} bought ${evt.tokenMint}. Mirroring...`);
        await handleCandidateToken(evt.tokenMint);
    });
    const volumeWatcher = new VolumeWatcher(async (evt) => {
        if (!afkMode)
            return;
        await notify(`High volume token detected: ${evt.tokenMint} vol5m=$${evt.volume5mUsd}. Evaluating...`);
        await handleCandidateToken(evt.tokenMint);
    });
    smartWatcher.start();
    volumeWatcher.start();
    const server = startApiServer({
        startAfk() {
            afkMode = true;
        },
        stopAfk() {
            afkMode = false;
        },
        isAfk() {
            return afkMode;
        },
        getStatus() {
            return {
                smartWallets: config.smartWallets,
                minLiquidityUsd: config.minLiquidityUsd,
                positions: positionManager.getPositions(),
            };
        },
    });
    await notify('Trader service started. Use /afk_on to enable autonomous mode.');
    process.on('SIGINT', () => {
        server.close();
        process.exit(0);
    });
}
main().catch((err) => {
    logger.error({ err }, 'Fatal error');
    process.exit(1);
});
//# sourceMappingURL=index.js.map