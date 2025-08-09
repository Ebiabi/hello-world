import axios from 'axios';
import { getMint } from '@solana/spl-token';
import { connection } from '../solana.js';
import { config } from '../config.js';
export async function checkDexscreenerLiquidity(pairAddress) {
    const { data } = await axios.get(`https://api.dexscreener.com/latest/dex/pairs/solana/${pairAddress}`);
    const pair = data?.pairs?.[0];
    return pair?.liquidity?.usd;
}
export async function findDexscreenerPairsByToken(tokenAddress) {
    const { data } = await axios.get(`https://api.dexscreener.com/latest/dex/tokens/${tokenAddress}`);
    return data?.pairs || [];
}
export async function getBirdeyeHolders(tokenAddress) {
    if (!config.birdeyeApiKey)
        return undefined;
    try {
        const headers = { 'X-API-KEY': config.birdeyeApiKey };
        const [metaRes, holdersRes] = await Promise.all([
            axios.get(`https://public-api.birdeye.so/defi/token_overview?address=${tokenAddress}`, { headers }),
            axios.get(`https://public-api.birdeye.so/defi/token_holders?address=${tokenAddress}&offset=0&limit=10`, { headers }),
        ]);
        const holders = metaRes?.data?.data?.holder || metaRes?.data?.data?.holders || 0;
        const top = holdersRes?.data?.data?.items?.[0]?.percent || 0;
        return { holders, topHolderPercent: top };
    }
    catch {
        return undefined;
    }
}
export async function isMintAuthorityDisabled(tokenMint) {
    try {
        const mintInfo = await getMint(connection, new (await import('@solana/web3.js')).PublicKey(tokenMint));
        return mintInfo.mintAuthority === null;
    }
    catch {
        return undefined;
    }
}
export async function runScamFilters(tokenMint) {
    const reasons = [];
    let liquidityUsd;
    let holders;
    let largestHolderPercent;
    let mintAuthorityDisabled;
    // Liquidity from any pair
    const pairs = await findDexscreenerPairsByToken(tokenMint);
    if (pairs.length > 0) {
        liquidityUsd = Math.max(...pairs.map((p) => p?.liquidity?.usd || 0));
        if (liquidityUsd < config.minLiquidityUsd)
            reasons.push(`low_liquidity_${liquidityUsd}`);
    }
    else {
        reasons.push('no_pairs');
    }
    const birdeye = await getBirdeyeHolders(tokenMint);
    if (birdeye) {
        holders = birdeye.holders;
        largestHolderPercent = birdeye.topHolderPercent;
        if (holders < config.minHolders)
            reasons.push(`few_holders_${holders}`);
        if (largestHolderPercent > config.maxDevHoldPercent)
            reasons.push(`large_holder_${largestHolderPercent}`);
    }
    mintAuthorityDisabled = await isMintAuthorityDisabled(tokenMint);
    if (mintAuthorityDisabled === false)
        reasons.push('mint_authority_enabled');
    const ok = reasons.length === 0;
    return { ok, reasons, liquidityUsd, holders, largestHolderPercent, mintAuthorityDisabled };
}
//# sourceMappingURL=filters.js.map