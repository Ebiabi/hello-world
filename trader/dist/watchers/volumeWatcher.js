import axios from 'axios';
import { config } from '../config.js';
import { logger } from '../utils/logger.js';
export class VolumeWatcher {
    interval;
    onToken;
    constructor(onToken) {
        this.onToken = onToken;
    }
    start() {
        const poll = async () => {
            try {
                const { data } = await axios.get('https://api.dexscreener.com/latest/dex/trending');
                const pairs = data?.pairs || [];
                for (const p of pairs) {
                    if (p.chainId !== 'solana')
                        continue;
                    const vol5m = p.volume?.m5 || 0;
                    const liq = p.liquidity?.usd || 0;
                    if (vol5m >= 100_000 && liq >= config.minLiquidityUsd) {
                        const tokenMint = p.baseToken?.address;
                        const pairAddress = p.pairAddress || p.url;
                        if (tokenMint) {
                            await this.onToken({ tokenMint, pairAddress, volume5mUsd: vol5m, liquidityUsd: liq });
                        }
                    }
                }
            }
            catch (err) {
                logger.warn({ err }, 'VolumeWatcher error');
            }
        };
        poll();
        this.interval = setInterval(poll, 10_000);
        logger.info('VolumeWatcher started');
    }
    stop() {
        if (this.interval)
            clearInterval(this.interval);
    }
}
//# sourceMappingURL=volumeWatcher.js.map