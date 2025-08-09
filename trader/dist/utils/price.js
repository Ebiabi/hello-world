import axios from 'axios';
import { config } from '../config.js';
export const SOL_MINT = 'So11111111111111111111111111111111111111112';
let lastFetchedAt = {};
let lastPrice = {};
export async function getUsdPrice(mint) {
    const now = Date.now();
    const lastTs = lastFetchedAt[mint] || 0;
    if (now - lastTs < config.tokenPriceCacheSeconds * 1000 && lastPrice[mint] !== undefined) {
        return lastPrice[mint];
    }
    try {
        const { data } = await axios.get(`https://price.jup.ag/v6/price?ids=${mint}`);
        const p = data?.data?.[mint]?.price;
        if (typeof p === 'number') {
            lastFetchedAt[mint] = now;
            lastPrice[mint] = p;
            return p;
        }
    }
    catch {
        // ignore
    }
    return undefined;
}
//# sourceMappingURL=price.js.map