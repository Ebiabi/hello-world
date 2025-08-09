import axios from "axios";
import fs from "fs-extra";
import path from "path";
import { v4 as uuidv4 } from "uuid";
import dotenv from "dotenv";

dotenv.config();

const EVENT_DIR = process.env.EVENT_DIR || path.resolve("events");
const PRICE_POLL_INTERVAL_MS = Number(process.env.PRICE_POLL_INTERVAL_MS || 5000);
const PRICE_JUMP_THRESHOLD_PERCENT = Number(process.env.PRICE_JUMP_THRESHOLD_PERCENT || 10);
const PRICE_JUMP_WINDOW_MS = Number(process.env.PRICE_JUMP_WINDOW_MS || 10000);
const PROFIT_TARGET_USD = Number(process.env.PROFIT_TARGET_USD || 10);

export default class PriceMonitor {
  constructor(tradeExecutor) {
    this.tradeExecutor = tradeExecutor;
    this.positions = new Map(); // mint -> {entryPrice, amount, timestamp}
    this.priceHistory = new Map(); // mint -> [{ts, price}]
  }

  addPosition(mint, entryPrice, amount) {
    this.positions.set(mint, { entryPrice, amount, timestamp: Date.now() });
  }

  removePosition(mint) {
    this.positions.delete(mint);
    this.priceHistory.delete(mint);
  }

  async fetchPrice(mint) {
    // Use Jupiter quote API to fetch price in SOL then convert to USD (~ placeholder)
    try {
      const url = `https://price.jup.ag/v4/price?ids=${mint}`;
      const { data } = await axios.get(url, { timeout: 5000 });
      if (data && data.data && data.data[mint]) {
        return data.data[mint].price; // USD price
      }
    } catch (e) {
      console.error("Price fetch error", e.message);
    }
    return null;
  }

  async pollOnce() {
    for (const [mint, position] of this.positions.entries()) {
      const price = await this.fetchPrice(mint);
      if (!price) continue;
      const now = Date.now();
      // add to history
      const hist = this.priceHistory.get(mint) || [];
      hist.push({ ts: now, price });
      // prune old history
      while (hist.length && now - hist[0].ts > PRICE_JUMP_WINDOW_MS) {
        hist.shift();
      }
      this.priceHistory.set(mint, hist);

      // Check price jump
      if (hist.length > 1) {
        const oldest = hist[0];
        const pctChange = ((price - oldest.price) / oldest.price) * 100;
        if (pctChange >= PRICE_JUMP_THRESHOLD_PERCENT) {
          await this.triggerSell(mint, position, price, "PRICE_JUMP");
          continue;
        }
      }

      // Check profit target
      const profit = (price - position.entryPrice) * position.amount;
      if (profit >= PROFIT_TARGET_USD) {
        await this.triggerSell(mint, position, price, "PROFIT_TARGET");
        continue;
      }
    }
  }

  async triggerSell(mint, position, currentPrice, reason) {
    console.log(`Selling ${mint} due to ${reason}`);
    // Execute sell via trade executor
    await this.tradeExecutor.swapTokenForSol(mint, position.amount);
    this.removePosition(mint);
    this.emitEvent("SELL_SIGNAL", { mint, reason, currentPrice });
  }

  emitEvent(type, payload) {
    const event = {
      id: uuidv4(),
      type,
      timestamp: Date.now(),
      ...payload,
    };
    const filePath = path.join(EVENT_DIR, `${event.id}.json`);
    fs.writeJSON(filePath, event).catch(console.error);
  }

  start() {
    setInterval(() => {
      this.pollOnce().catch(console.error);
    }, PRICE_POLL_INTERVAL_MS);
  }
}