import { config } from '../config.js';
import { logger } from '../utils/logger.js';
import { sellToken } from './executor.js';
import { getUsdPrice } from '../utils/price.js';
export class PositionManager {
    positions = new Map();
    interval;
    notify;
    constructor(notify) {
        this.notify = notify;
    }
    addPosition(pos) {
        this.positions.set(pos.tokenMint, pos);
    }
    getPositions() {
        return Array.from(this.positions.values());
    }
    start() {
        const tick = async () => {
            for (const pos of this.positions.values()) {
                try {
                    await this.evaluate(pos);
                }
                catch (err) {
                    logger.warn({ token: pos.tokenMint, err }, 'Position evaluate error');
                }
            }
        };
        tick();
        this.interval = setInterval(tick, 1500);
    }
    stop() {
        if (this.interval)
            clearInterval(this.interval);
    }
    getTokenAmount(pos) {
        return Number(pos.amountRaw) / Math.pow(10, pos.tokenDecimals);
    }
    async evaluate(pos) {
        const price = await getUsdPrice(pos.tokenMint);
        if (!price)
            return;
        // Update running min within window
        const since = (Date.now() - pos.entryTs) / 1000;
        if (since <= config.spikeWindowSeconds) {
            pos.runningMinPriceUsd = Math.min(pos.runningMinPriceUsd, price);
            const risePct = ((price - pos.runningMinPriceUsd) / pos.runningMinPriceUsd) * 100;
            if (risePct >= config.spikeThresholdPercent) {
                await this.notify(`Spike ${risePct.toFixed(2)}% for ${pos.tokenMint}. Selling now.`);
                const sig = await sellToken(pos.tokenMint, pos.amountRaw);
                await this.notify(`Sold ${pos.tokenMint} (spike). Tx: ${sig}`);
                this.positions.delete(pos.tokenMint);
                return;
            }
        }
        // Take profit absolute $
        const amount = this.getTokenAmount(pos);
        const currentValueUsd = amount * price;
        const entryValueUsd = amount * pos.entryPriceUsd;
        const estFeesUsd = 0.02; // rough buffer for buy+sell+priority
        const profitUsd = currentValueUsd - entryValueUsd - estFeesUsd;
        if (profitUsd >= config.takeProfitUsd) {
            await this.notify(`Take-profit reached +$${profitUsd.toFixed(2)} on ${pos.tokenMint}. Selling...`);
            const sig = await sellToken(pos.tokenMint, pos.amountRaw);
            await this.notify(`Sold ${pos.tokenMint} (TP). Tx: ${sig}`);
            this.positions.delete(pos.tokenMint);
            return;
        }
    }
}
//# sourceMappingURL=positionManager.js.map