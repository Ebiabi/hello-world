import axios from "axios";
import fs from "fs-extra";
import path from "path";
import { v4 as uuidv4 } from "uuid";
import dotenv from "dotenv";

dotenv.config();

const EVENT_DIR = process.env.EVENT_DIR || path.resolve("events");
const VOLUME_SCAN_INTERVAL_MS = Number(process.env.VOLUME_SCAN_INTERVAL_MS || 30000);
const MIN_VOLUME_USD = Number(process.env.MIN_VOLUME_USD || 100000);
const MIN_LIQUIDITY_USD = Number(process.env.MIN_LIQUIDITY_USD || 25000);
const MIN_HOLDERS = Number(process.env.MIN_HOLDERS || 50);

export default class VolumeScanner {
  constructor() {}

  async fetchTrendingTokens() {
    // Placeholder: Use Birdeye trending API
    const url = `https://public-api.birdeye.so/public/defi/trending?timeRange=5m&sort=volume&sortType=desc&offset=0&limit=50`;
    try {
      const { data } = await axios.get(url, { timeout: 5000 });
      return data.data || [];
    } catch (e) {
      console.error("Volume scan error", e.message);
      return [];
    }
  }

  filterToken(token) {
    return (
      token.volume_usd_5m >= MIN_VOLUME_USD &&
      token.liquidity_usd >= MIN_LIQUIDITY_USD &&
      token.holder_count >= MIN_HOLDERS
    );
  }

  async pollOnce() {
    const tokens = await this.fetchTrendingTokens();
    const filtered = tokens.filter((t) => this.filterToken(t));
    for (const t of filtered) {
      this.emitBuySignal(t);
    }
  }

  emitBuySignal(token) {
    const event = {
      id: uuidv4(),
      type: "BUY_SIGNAL_VOLUME",
      timestamp: Date.now(),
      token,
    };
    const filePath = path.join(EVENT_DIR, `${event.id}.json`);
    fs.writeJSON(filePath, event).catch(console.error);
  }

  start() {
    setInterval(() => this.pollOnce().catch(console.error), VOLUME_SCAN_INTERVAL_MS);
  }
}