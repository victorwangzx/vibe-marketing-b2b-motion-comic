#!/usr/bin/env node
import fs from 'node:fs';

const args = process.argv.slice(2);
const value = (flag) => {
  const i = args.indexOf(flag);
  return i >= 0 ? args[i + 1] : null;
};
const timelinePath = value('--timeline');
const stage = value('--stage') ?? 'prepare';
if (!timelinePath) {
  console.error('Usage: node validate-shot-durations.mjs --timeline <timeline.json> [--stage prepare|delivery]');
  process.exit(2);
}
if (!['prepare', 'delivery'].includes(stage)) {
  console.error('FAIL: --stage must be prepare or delivery');
  process.exit(2);
}

const timeline = JSON.parse(fs.readFileSync(timelinePath, 'utf8'));
const shots = Array.isArray(timeline) ? timeline : timeline.shots;
if (!Array.isArray(shots) || shots.length === 0) {
  console.error('FAIL: timeline must contain a non-empty shots array');
  process.exit(1);
}

const closeNames = new Set(['close-up', 'extreme-close-up', 'closeup', 'extreme-closeup', '特写', '大特写']);
const errors = [];
const warnings = [];
for (const [index, shot] of shots.entries()) {
  const id = String(shot.id ?? `shot-${index + 1}`);
  const start = Number(shot.startSeconds);
  const end = Number(shot.endSeconds);
  const declared = shot.durationSeconds == null ? null : Number(shot.durationSeconds);
  if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) {
    errors.push(`${id}: invalid startSeconds/endSeconds`);
    continue;
  }
  const duration = end - start;
  if (declared != null && (!Number.isFinite(declared) || Math.abs(declared - duration) > 0.001)) {
    errors.push(`${id}: durationSeconds does not match endSeconds-startSeconds`);
  }
  if (duration < 2.5 - 1e-6) {
    const approval = shot.durationException?.userApprovedShortfall;
    if (approval?.authority === 'user' && typeof approval.evidence === 'string'
        && approval.evidence.trim().length >= 10
        && Number.isFinite(approval.minimumSeconds)
        && approval.minimumSeconds > 0
        && duration >= approval.minimumSeconds - 1e-6) {
      warnings.push(`${id}: ${duration.toFixed(3)}s retained under explicit user timing correction; no silence added to satisfy the old threshold`);
    } else errors.push(`${id}: ${duration.toFixed(3)}s is shorter than 2.5s without an applicable explicit user exception`);
  }
  if (duration > 5.0 + 1e-6) errors.push(`${id}: ${duration.toFixed(3)}s is longer than 5.0s`);
  const size = String(shot.shotSize ?? '').trim().toLowerCase();
  if (!size) errors.push(`${id}: shotSize is required`);
  const isClose = closeNames.has(size);
  if (isClose && duration > 3.5 + 1e-6 && duration <= 5.0 + 1e-6) {
    const reason = shot.durationException?.reason;
    const review = shot.durationException?.normalSpeedReview;
    if (typeof reason !== 'string' || reason.trim().length < 4) {
      errors.push(`${id}: close-up above 3.5s requires durationException.reason`);
    }
    if (!review || !['planned', 'passed'].includes(review.status)) {
      errors.push(`${id}: close-up above 3.5s requires normalSpeedReview.status planned|passed`);
    } else if (stage === 'delivery' && review.status !== 'passed') {
      errors.push(`${id}: delivery requires passed normal-speed review for close-up above 3.5s`);
    } else if (review.status === 'planned') {
      warnings.push(`${id}: close-up exception still needs passed normal-speed review before delivery`);
    }
  }
}

for (let i = 1; i < shots.length; i++) {
  const previousEnd = Number(shots[i - 1].endSeconds);
  const currentStart = Number(shots[i].startSeconds);
  if (Number.isFinite(previousEnd) && Number.isFinite(currentStart) && Math.abs(previousEnd - currentStart) > 0.001) {
    errors.push(`${shots[i - 1].id ?? i}->${shots[i].id ?? i + 1}: unintended gap/overlap between shots`);
  }
}

warnings.forEach((item) => console.warn(`WARN: ${item}`));
if (errors.length) {
  errors.forEach((item) => console.error(`FAIL: ${item}`));
  process.exit(1);
}
console.log(`PASS: ${shots.length} shots satisfy motion-comic duration rules at ${stage} stage`);
