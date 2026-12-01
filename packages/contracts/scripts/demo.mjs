// Put the demo on the explorer: a page that meets every criterion, a page that meets
// two of three, and a card nobody answers, with the refusals.
//
//   pnpm demo:contract        (after pnpm deploy:contract)
//
// The two pages are files in this repository, read through raw.githubusercontent.com:
//   good_guide.md      installs, runs and says what to do when something goes wrong
//   partial_guide.md   installs and runs, and says nothing about what to do when it fails
//
// StudioNet charges a fee on every write, so a wallet's balance cannot show what it
// was paid. What each wallet received is read from the chain's own index.

import { readFileSync, writeFileSync } from "node:fs";
import { RECORD_FILE, accountFrom, clientFor, fundAccount, loadEnv, network, readRetry, recorder, sleep, sourceSha256 } from "./lib.mjs";

loadEnv();
const net = network();
const record = JSON.parse(readFileSync(RECORD_FILE, "utf8"));
if (record.source_sha256 !== sourceSha256()) throw new Error("scorecard.py changed since it was deployed; run pnpm deploy:contract first");
const address = record.contract;
const GEN = 10n ** 18n;
const RAW = "https://raw.githubusercontent.com/Elinajafari/scorecard/main/demo";
const GOOD = `${RAW}/good_guide.md`;
const PARTIAL = `${RAW}/partial_guide.md`;
const FEE = (3n * GEN) / 100n; // 0.03 GEN, so every criterion is worth 0.01
const CRITERIA = [
  "The page explains how to install the tool in at least two steps.",
  "The page gives the command that starts the local server.",
  "The page says what to do when something goes wrong.",
].join("\n");

const ROLES = ["funder", "worker", "stranger"];
const who = Object.fromEntries(ROLES.map((k) => [k, accountFrom(`${k.toUpperCase()}_PRIVATE_KEY`, net)]));
const as = Object.fromEntries(ROLES.map((k) => [k, clientFor(net, who[k])]));
const ro = clientFor(net, null);
const read = (fn, args = []) => readRetry(() => ro.readContract({ address, functionName: fn, args }));
const plain = (v) => JSON.parse(JSON.stringify(v, (_, x) => (typeof x === "bigint" ? Number(x) : x instanceof Map ? Object.fromEntries(x) : x)));
const rec = recorder();

async function waitUntil(stamp, label) {
  const left = Date.parse(stamp) + 15_000 - Date.now();
  if (left > 0) { console.log(`  waiting ${Math.ceil(left / 1000)}s for ${label}`); await sleep(left); }
}

/** The finalized transfers the contract sent `to`, from the chain's own index. */
async function incoming(to) {
  const rows = await readRetry(() => ro.request({ method: "sim_getTransactionsForAddress", params: [to] }));
  return rows.filter((r) => String(r.from_address ?? "").toLowerCase() === address.toLowerCase()
    && String(r.to_address ?? "").toLowerCase() === to.toLowerCase() && String(r.status) === "FINALIZED")
    .sort((a, b) => String(a.created_at).localeCompare(String(b.created_at)));
}

console.log(`\ncontract ${address}`);
if (Number(await read("count")) !== 0) throw new Error("the demo expects a fresh contract");
if (net.name === "studionet") for (const k of ROLES) await fundAccount(net, ro, who[k].address, 2n * GEN);

const w = (k, fn, args, opts) => rec.write(as[k], who[k], address, fn, args, opts);
const worker = who.worker.address;

await w("funder", "open", [worker, "Quickstart guide", CRITERIA, 1200n], { step: "card 0 opened: three criteria, 0.03 GEN", value: FEE });
await w("stranger", "submit", [0n, GOOD], { step: "someone other than the worker submits: refused", expect: "refused" });
await w("worker", "submit", [0n, GOOD], { step: "card 0: the page is fetched and every criterion judged alone: all met, paid in full" });
await w("worker", "submit", [0n, GOOD], { step: "a second submission on a scored card: refused", expect: "refused" });

await w("funder", "open", [worker, "Quickstart guide, shorter", CRITERIA, 1200n], { step: "card 1 opened: the same three criteria", value: FEE });
await w("worker", "submit", [1n, PARTIAL], { step: "card 1: a page that meets two of the three: paid two thirds, one third back" });

await w("funder", "open", [worker, "Quickstart guide, never written", CRITERIA, 300n], { step: "card 2 opened: nobody will submit", value: FEE });
await w("stranger", "settle", [2n], { step: "a settlement while card 2 is still open: refused", expect: "refused" });
await waitUntil((await read("card", [2n])).deadline, "card 2's deadline");
await w("worker", "submit", [2n, GOOD], { step: "a submission after card 2's deadline: refused", expect: "refused" });
await w("stranger", "settle", [2n], { step: "card 2 settled: nothing was submitted, the whole fee returns to the funder" });

const n = Number(await read("count"));
const cards = [];
for (let k = 0; k < n; k++) cards.push(plain(await read("card", [BigInt(k)])));
const owed = { funder: 0n, worker: 0n };
for (const c of cards) { owed.funder += BigInt(c.paid_funder); owed.worker += BigInt(c.paid_worker); }

const payouts = {}, received = {};
for (const k of ["funder", "worker"]) {
  let rows = [];
  for (let i = 0; i < 40; i++) {
    rows = await incoming(who[k].address);
    if (rows.reduce((s, r) => s + BigInt(r.value), 0n) >= owed[k]) break;
    await sleep(8_000);
  }
  payouts[k] = rows.map((r) => ({ tx: r.hash, value: String(BigInt(r.value)), created_at: String(r.created_at) }));
  received[k] = String(rows.reduce((s, r) => s + BigInt(r.value), 0n));
}

record.steps.push(...rec.steps);
record.demo = {
  pages: { good_guide: GOOD, partial_guide: PARTIAL }, fee_wei: String(FEE), cards,
  owed: Object.fromEntries(Object.entries(owed).map(([k, v]) => [k, String(v)])),
  received, payouts,
  held_after: String(await read("held_total")),
  accounts: Object.fromEntries(ROLES.map((k) => [k, who[k].address])),
};
writeFileSync(RECORD_FILE, JSON.stringify(record, null, 2) + "\n");
console.log(`\nfunder received ${received.funder} (owed ${owed.funder}); worker received ${received.worker} (owed ${owed.worker}); record written to ${RECORD_FILE}\n`);