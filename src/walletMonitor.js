import { Connection, PublicKey } from "@solana/web3.js";
import fs from "fs-extra";
import path from "path";
import { v4 as uuidv4 } from "uuid";
import dotenv from "dotenv";

dotenv.config();

const RPC_ENDPOINT = process.env.SOLANA_RPC || "https://api.mainnet-beta.solana.com";
const SMART_WALLETS = (process.env.SMART_WALLETS || "").split(",").filter(Boolean); // comma separated addresses
const POLL_INTERVAL_MS = Number(process.env.WALLET_POLL_INTERVAL_MS || 5000);
const EVENT_DIR = process.env.EVENT_DIR || path.resolve("events");

// Ensure event dir exists
fs.ensureDirSync(EVENT_DIR);

export default class WalletMonitor {
  constructor(connection, smartWallets = []) {
    this.connection = connection;
    this.smartWallets = smartWallets.map((addr) => new PublicKey(addr));
    // Map wallet -> last observed signature
    this.lastSignatures = new Map();
  }

  async init() {
    // Prime lastSignatures with most recent signature to avoid historical spam
    for (const wallet of this.smartWallets) {
      const sigs = await this.connection.getSignaturesForAddress(wallet, { limit: 1 });
      if (sigs.length) {
        this.lastSignatures.set(wallet.toBase58(), sigs[0].signature);
      }
    }
  }

  async pollOnce() {
    for (const wallet of this.smartWallets) {
      const lastSig = this.lastSignatures.get(wallet.toBase58());
      const options = lastSig ? { until: lastSig, limit: 10 } : { limit: 10 };
      const sigs = await this.connection.getSignaturesForAddress(wallet, options);
      if (sigs.length === 0) continue;
      // signatures are newest -> oldest. Process reverse to go chronological
      for (let i = sigs.length - 1; i >= 0; i--) {
        const sigInfo = sigs[i];
        if (sigInfo.signature === lastSig) continue;
        const tx = await this.connection.getTransaction(sigInfo.signature, {
          commitment: "confirmed",
          maxSupportedTransactionVersion: 0,
        });
        if (!tx) continue;
        const maybeTokenBuys = this.parseTokenBuys(tx);
        for (const buy of maybeTokenBuys) {
          this.emitBuySignal(wallet, buy, sigInfo.signature);
        }
      }
      // update lastSig to newest processed
      this.lastSignatures.set(wallet.toBase58(), sigs[0].signature);
    }
  }

  parseTokenBuys(transaction) {
    // Very naive implementation: detect SPL token account creations associated with transaction message's account keys.
    // This is a heuristic; production implementation should parse swap program IDs.
    const result = [];
    const { transaction: tx } = transaction;
    const accountKeys = tx.message.accountKeys.map((k) => k.toBase58());
    // check if any account created is a token account (32 + 32 + 8 bytes) maybe using instruction ProgramId SYSTEM_CREATE? We'll skip.
    // Placeholder: mark any tx as token buy.
    // TODO: implement real parsing of swap instructions for Raydium, Orca, Jupiter, Pump.fun.
    if (accountKeys.length > 0) {
      result.push({
        mint: "UNKNOWN",
        amount: 0,
      });
    }
    return result;
  }

  emitBuySignal(wallet, buyInfo, signature) {
    const event = {
      id: uuidv4(),
      type: "BUY_SIGNAL",
      timestamp: Date.now(),
      wallet: wallet.toBase58(),
      signature,
      buyInfo,
    };
    const filePath = path.join(EVENT_DIR, `${event.id}.json`);
    fs.writeJSON(filePath, event).catch(console.error);
  }

  start() {
    this.init().then(() => {
      setInterval(() => {
        this.pollOnce().catch((err) => console.error("WalletMonitor error", err));
      }, POLL_INTERVAL_MS);
    });
  }
}

// If executed directly, start monitor
if (import.meta.url === `file://${process.argv[1]}`) {
  const connection = new Connection(RPC_ENDPOINT, "confirmed");
  const monitor = new WalletMonitor(connection, SMART_WALLETS);
  console.log("Starting WalletMonitor for", SMART_WALLETS);
  monitor.start();
}