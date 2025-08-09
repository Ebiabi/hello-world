import { Connection } from "@solana/web3.js";
import fs from "fs-extra";
import path from "path";
import dotenv from "dotenv";
import WalletMonitor from "./src/walletMonitor.js";
import VolumeScanner from "./src/volumeScanner.js";
import TradeExecutor from "./src/tradeExecutor.js";
import PriceMonitor from "./src/priceMonitor.js";
import isTokenSafe from "./src/scamFilter.js";

dotenv.config();

const RPC_ENDPOINT = process.env.SOLANA_RPC || "https://api.mainnet-beta.solana.com";
const EVENT_DIR = process.env.EVENT_DIR || path.resolve("events");
const KEYPAIR_PATH = process.env.KEYPAIR || path.resolve("keys", "trading.json");
const SMART_WALLETS = (process.env.SMART_WALLETS || "").split(",").filter(Boolean);

fs.ensureDirSync(EVENT_DIR);

async function main() {
  const connection = new Connection(RPC_ENDPOINT, "confirmed");
  const keypairJson = JSON.parse(fs.readFileSync(KEYPAIR_PATH, "utf8"));
  const keypair = (await import("@solana/web3.js")).Keypair.fromSecretKey(new Uint8Array(keypairJson));
  const executor = new TradeExecutor(connection, keypair);
  const priceMonitor = new PriceMonitor(executor);

  // Start monitors
  const walletMonitor = new WalletMonitor(connection, SMART_WALLETS);
  walletMonitor.start();

  const volumeScanner = new VolumeScanner();
  volumeScanner.start();

  priceMonitor.start();

  // Watch event dir for buy signals
  fs.watch(EVENT_DIR, async (eventType, filename) => {
    if (eventType !== "rename" || !filename.endsWith(".json")) return;
    const filePath = path.join(EVENT_DIR, filename);
    if (!(await fs.pathExists(filePath))) return; // only process added files
    try {
      const event = await fs.readJSON(filePath);
      if (event.type === "BUY_SIGNAL" || event.type === "BUY_SIGNAL_VOLUME") {
        const mint = event.buyInfo?.mint || event.token?.address;
        if (!mint) return;
        const safe = await isTokenSafe(mint);
        if (!safe) {
          console.log("Token failed scam filter", mint);
          return;
        }
        await executor.swapSolForToken(mint);
        // TODO: determine entry price and amount
        const entryPrice = 0; // placeholder
        const amountTokens = 0; // placeholder
        priceMonitor.addPosition(mint, entryPrice, amountTokens);
      }
    } catch (e) {
      console.error("Event processing error", e.message);
    }
  });

  console.log("Bot started and running in AFK mode 🚀");
}

main().catch((err) => console.error(err));