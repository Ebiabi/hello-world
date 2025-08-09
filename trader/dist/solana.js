import { Connection, Keypair, PublicKey } from '@solana/web3.js';
import { config } from './config.js';
import { logger } from './utils/logger.js';
export const connection = new Connection(config.rpcUrl, {
    commitment: 'confirmed',
    wsEndpoint: config.wsUrl,
});
export let traderKeypair;
export function loadKeypair() {
    if (!config.walletSecretKey) {
        throw new Error('WALLET_SECRET_KEY is required (base58 array or JSON)');
    }
    try {
        const arr = JSON.parse(config.walletSecretKey);
        traderKeypair = Keypair.fromSecretKey(Uint8Array.from(arr));
    }
    catch (e) {
        const base58 = config.walletSecretKey;
        const bytes = Uint8Array.from(base58.split(',').map((n) => Number(n.trim())));
        traderKeypair = Keypair.fromSecretKey(bytes);
    }
    logger.info({ pubkey: traderKeypair.publicKey.toBase58() }, 'Loaded trading keypair');
}
export function pubkey(input) {
    return new PublicKey(input);
}
//# sourceMappingURL=solana.js.map