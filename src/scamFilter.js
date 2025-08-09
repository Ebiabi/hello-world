import axios from "axios";

export default async function isTokenSafe(mint) {
  try {
    // Placeholder: call Birdeye token info API
    const url = `https://public-api.birdeye.so/public/token/${mint}`;
    const { data } = await axios.get(url, { timeout: 5000 });
    if (!data || !data.data) return false;
    const info = data.data;
    // Check conditions
    const devHoldingPct = info.owner_percent || 100; // field placeholder
    const hasMintAuth = info.mint_authority !== null;
    const liquidityUsd = info.liquidity_usd || 0;
    const holderCount = info.holder_count || 0;
    if (devHoldingPct > 5) return false;
    if (hasMintAuth) return false;
    if (liquidityUsd < 25000) return false;
    if (holderCount < 50) return false;
    return true;
  } catch (e) {
    console.error("Scam filter error", e.message);
    return false;
  }
}