import axios from 'axios';
import dayjs from 'dayjs';
import { config } from '../config.js';
import { logger } from '../utils/logger.js';

export type SmartBuyEvent = {
  wallet: string;
  tokenMint: string;
  amountToken: number;
  timestamp: number;
};

export class SmartWalletWatcher {
  private lastSeenTxTimeByWallet = new Map<string, number>();
  private interval?: NodeJS.Timeout;
  private onBuy: (event: SmartBuyEvent) => Promise<void>;

  constructor(onBuy: (event: SmartBuyEvent) => Promise<void>) {
    this.onBuy = onBuy;
  }

  start() {
    const poll = async () => {
      for (const wallet of config.smartWallets) {
        try {
          await this.checkWallet(wallet);
        } catch (err) {
          logger.warn({ wallet, err }, 'SmartWalletWatcher error');
        }
      }
    };
    poll();
    this.interval = setInterval(poll, 3000);
    logger.info({ wallets: config.smartWallets.length }, 'SmartWalletWatcher started');
  }

  stop() {
    if (this.interval) clearInterval(this.interval);
  }

  private async checkWallet(wallet: string) {
    if (!config.birdeyeApiKey) return;
    const headers = { 'X-API-KEY': config.birdeyeApiKey };
    const { data } = await axios.get(`https://public-api.birdeye.so/defi/wallet_trades?wallet=${wallet}&chain=solana&limit=10`, { headers });
    const trades: any[] = data?.data?.items || [];
    if (trades.length === 0) return;
    const lastTime = this.lastSeenTxTimeByWallet.get(wallet) || 0;
    for (const t of trades.reverse()) {
      const ts = Number(t.blockTimestamp || t.ts || 0) * 1000;
      if (ts <= lastTime) continue;
      const isBuy = t.side?.toLowerCase() === 'buy' || t.inOrOut === 'in';
      const tokenMint = t.tokenAddress || t.mint || t.symbolAddress;
      if (isBuy && tokenMint) {
        const evt: SmartBuyEvent = {
          wallet,
          tokenMint,
          amountToken: Number(t.amount || t.uiAmount || 0),
          timestamp: ts,
        };
        await this.onBuy(evt);
      }
      this.lastSeenTxTimeByWallet.set(wallet, ts);
    }
  }
}