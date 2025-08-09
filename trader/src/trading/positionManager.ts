import axios from 'axios';
import dayjs from 'dayjs';
import { config } from '../config.js';
import { logger } from '../utils/logger.js';
import { sellToken } from './executor.js';
import { findDexscreenerPairsByToken } from '../utils/filters.js';
import { getUsdPrice, SOL_MINT } from '../utils/price.js';

export type Position = {
  tokenMint: string;
  amountRaw: string; // smallest units
  tokenDecimals: number;
  entryPriceUsd: number; // price per token at entry
  entryTs: number;
  runningMinPriceUsd: number; // for spike detection baseline
};

export class PositionManager {
  private positions = new Map<string, Position>();
  private interval?: NodeJS.Timeout;
  private notify: (msg: string) => Promise<void>;

  constructor(notify: (msg: string) => Promise<void>) {
    this.notify = notify;
  }

  addPosition(pos: Position) {
    this.positions.set(pos.tokenMint, pos);
  }

  getPositions(): Position[] {
    return Array.from(this.positions.values());
  }

  start() {
    const tick = async () => {
      for (const pos of this.positions.values()) {
        try {
          await this.evaluate(pos);
        } catch (err) {
          logger.warn({ token: pos.tokenMint, err }, 'Position evaluate error');
        }
      }
    };
    tick();
    this.interval = setInterval(tick, 1500);
  }

  stop() {
    if (this.interval) clearInterval(this.interval);
  }

  private getTokenAmount(pos: Position): number {
    return Number(pos.amountRaw) / Math.pow(10, pos.tokenDecimals);
  }

  private async evaluate(pos: Position) {
    const price = await getUsdPrice(pos.tokenMint);
    if (!price) return;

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