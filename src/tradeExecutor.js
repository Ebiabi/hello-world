import { Connection, Keypair, SystemProgram } from "@solana/web3.js";
import { computeRoutes, executeSwap } from "@jup-ag/core";
import fs from "fs-extra";
import path from "path";
import dotenv from "dotenv";
import { v4 as uuidv4 } from "uuid";
import { ComputeBudgetProgram } from "@solana/web3.js";

dotenv.config();

const RPC_ENDPOINT = process.env.SOLANA_RPC || "https://api.mainnet-beta.solana.com";
const EVENT_DIR = process.env.EVENT_DIR || path.resolve("events");
const SLIPPAGE_BPS = Number(process.env.SLIPPAGE_BPS || 500); // 5%
const BUY_AMOUNT_SOL = Number(process.env.BUY_AMOUNT_SOL || 0.1);
const PRIORITY_FEE_LAMPORTS = Number(process.env.PRIORITY_FEE_LAMPORTS || 0.01 * 1e9); // 0.01 SOL
const KEYPAIR_PATH = process.env.KEYPAIR || path.resolve("keys", "trading.json");

fs.ensureDirSync(EVENT_DIR);
fs.ensureDirSync(path.dirname(KEYPAIR_PATH));

function loadKeypair() {
  if (!fs.existsSync(KEYPAIR_PATH)) {
    throw new Error(`Trading keypair not found at ${KEYPAIR_PATH}`);
  }
  const secret = JSON.parse(fs.readFileSync(KEYPAIR_PATH, "utf8"));
  return Keypair.fromSecretKey(new Uint8Array(secret));
}

export default class TradeExecutor {
  constructor(connection, keypair) {
    this.connection = connection;
    this.keypair = keypair;
  }

  async swapSolForToken(mintAddress, amountSol = BUY_AMOUNT_SOL) {
    // Convert to lamports
    const amountLamports = amountSol * 1e9;

    // Retrieve best route from Jupiter API
    const routes = await computeRoutes({
      connection: this.connection,
      inputMint: "So11111111111111111111111111111111111111112", // wrapped SOL
      outputMint: mintAddress,
      amount: amountLamports,
      slippageBps: SLIPPAGE_BPS,
    });

    if (!routes || routes.length === 0) throw new Error("No swap route found");
    const route = routes[0];

    // Build transaction
    const { swapTransaction } = await executeSwap({
      connection: this.connection,
      wallet: {
        publicKey: this.keypair.publicKey,
        signTransaction: async (tx) => {
          // Insert compute budget with priority fee
          tx.add(
            ComputeBudgetProgram.setComputeUnitPrice({
              microLamports: PRIORITY_FEE_LAMPORTS,
            })
          );
          tx.partialSign(this.keypair);
          return tx;
        },
      },
      route,
    });

    const txid = await this.connection.sendRawTransaction(swapTransaction.serialize());
    await this.connection.confirmTransaction(txid, "confirmed");
    this.emitEvent("PURCHASED", { mint: mintAddress, amountSol, txid, route });
    return txid;
  }

  async swapTokenForSol(mintAddress, tokenAmount) {
    // Placeholder – symmetrical to swapSolForToken but reversed.
    // TODO: implement exact-out swap handling.
    this.emitEvent("SOLD", { mint: mintAddress, tokenAmount, txid: "UNIMPLEMENTED" });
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
}

// If executed directly, demo swap (DEVNET recommended)
if (import.meta.url === `file://${process.argv[1]}`) {
  (async () => {
    const connection = new Connection(RPC_ENDPOINT, "confirmed");
    const keypair = loadKeypair();
    const executor = new TradeExecutor(connection, keypair);
    console.log("Demo swap not executed. Provide mint address as CLI argument to test.");
  })();
}