/**
 * Blockchain-style custody ledger maths, mirrored from backend/app/custody/ledger.py:
 *   CurrentHash = SHA256(PreviousHash + Timestamp + Actor + Action + Payload)
 * Running the same formula in the browser lets the UI independently re-verify
 * what the server claims, which is the whole point of a tamper-evident chain.
 */
import { sha256Hex } from "./crypto.js";

export const GENESIS_HASH = "0".repeat(64);

function blockInput(previousHash, block) {
  return `${previousHash}${block.timestamp}${block.actor_name}${block.action}${block.payload}`;
}

/** Build a sealed chain from plain events (used for demo/mock data). */
export async function sealChain(events) {
  const blocks = [];
  let previousHash = GENESIS_HASH;
  for (let i = 0; i < events.length; i++) {
    const block = { block_number: i, previous_hash: previousHash, ...events[i] };
    block.current_hash = await sha256Hex(blockInput(previousHash, block));
    blocks.push(block);
    previousHash = block.current_hash;
  }
  return blocks;
}

/**
 * Walk Genesis -> Tip and recompute every hash.
 * Returns { valid: true } or { valid: false, brokenIndex, reason }.
 */
export async function verifyChain(blocks) {
  let previousHash = GENESIS_HASH;
  for (const block of blocks) {
    if (block.previous_hash !== previousHash) {
      return { valid: false, brokenIndex: block.block_number, reason: "previous_hash does not match prior block" };
    }
    const recomputed = await sha256Hex(blockInput(previousHash, block));
    if (recomputed !== block.current_hash) {
      return { valid: false, brokenIndex: block.block_number, reason: "payload changed: recomputed hash differs" };
    }
    previousHash = block.current_hash;
  }
  return { valid: true };
}
