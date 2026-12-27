// Offline XDR construction check for the Freighter flow in index.html §4.
// Run: npm i @stellar/stellar-sdk@13.3.0 && node frontend/xdr_check.js
// Asserts create + claim XDR roundtrip with the exact predicate shapes.
const assert = require('node:assert');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { runInNewContext } = require('node:vm');
const S = require('@stellar/stellar-sdk');

const disputeAt = 1798335000;
const releaseAt = 1798336000;
const html = readFileSync(join(__dirname, 'index.html'), 'utf8');
const walletScript = html.match(/<script type="module">([^]*?)<\/script>/)[1];
const window = {};
runInNewContext(walletScript, {
  window,
  document: { getElementById: () => ({ value: '20', addEventListener() {} }) },
  unixNow: () => disputeAt - 30,
});

function assertBefore(predicate, timestamp) {
  assert.strictEqual(predicate.switch().name, 'claimPredicateBeforeAbsoluteTime');
  assert.strictEqual(predicate.absBefore().toString(), String(timestamp));
}

function assertNotBefore(predicate, timestamp) {
  assert.strictEqual(predicate.switch().name, 'claimPredicateNot');
  assertBefore(predicate.notPredicate(), timestamp);
}

const poster = 'GDA3Z4VJZQKVW3EPFC4T2RUBXKCEY3LRSTRFLB7YEBEFUOJTI2WFQETE';
const worker = 'GBMZLN7LTB5FHZGQNE3PDCNVN5UNZDFIV5YBLH7GWHFD3AV7Q5DPGBGV';
const tx = window.__orbitBuild(S, new S.Account(poster, '123456'), poster, worker,
  '25', disputeAt, releaseAt, 'orbit:0123456789abcdef0123');
const back = S.TransactionBuilder.fromXDR(tx.toXDR(), S.Networks.TESTNET);
assert.strictEqual(back.operations[0].type, 'createClaimableBalance');
assert.strictEqual(back.operations[0].amount, '25.0000000');
const claimants = back.operations[0].claimants;
assert.strictEqual(claimants.length, 2);
const [workerClaimant, posterClaimant] = claimants;
assert.strictEqual(workerClaimant.destination, worker);
assertNotBefore(workerClaimant.predicate, releaseAt);
assert.strictEqual(posterClaimant.destination, poster);
assert.strictEqual(posterClaimant.predicate.switch().name, 'claimPredicateAnd');
const reviewPredicates = posterClaimant.predicate.andPredicates();
assert.strictEqual(reviewPredicates.length, 2);
assertNotBefore(reviewPredicates[0], disputeAt);
assertBefore(reviewPredicates[1], releaseAt);
assert.strictEqual(Number(back.timeBounds.maxTime), disputeAt - 1);
assert.strictEqual(back.memo.value.toString(), 'orbit:0123456789abcdef0123');
const balanceId = '000000003215165f95a38f6d2e8fa696e323aab7b462b541a3c04ff521538bfb6f97e2c3';
const claim = window.__orbitClaim(S, new S.Account(worker, '999'), balanceId);
const claimBack = S.TransactionBuilder.fromXDR(claim.toXDR(), S.Networks.TESTNET);
assert.strictEqual(claimBack.operations[0].type, 'claimClaimableBalance');
assert.strictEqual(claimBack.operations[0].balanceId, balanceId);
console.log('xdr_check OK: create+claim roundtrip, predicates, memo, time bounds, balance ID');
