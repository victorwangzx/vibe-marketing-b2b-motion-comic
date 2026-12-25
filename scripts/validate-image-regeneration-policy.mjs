#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const at = (flag) => {
  const i = args.indexOf(flag);
  return i >= 0 ? args[i + 1] : null;
};
const manifestPath = at('--manifest');
if (!manifestPath) {
  console.error('BLOCK: missing --manifest <image-generation-attempts.json>');
  process.exit(2);
}

let manifest;
try {
  manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
} catch (error) {
  console.error(`BLOCK: cannot read manifest: ${error.message}`);
  process.exit(2);
}

const errors = [];
if (manifest.schemaVersion !== 1) errors.push('schemaVersion must equal 1');
if (!Array.isArray(manifest.attempts) || manifest.attempts.length === 0) {
  errors.push('attempts must be a non-empty array when ImageGen is used');
}

const forbidden = new Set(['edit', 'image-edit', 'inpaint', 'outpaint', 'repair', 'variation-from-rejected']);
const allowed = new Set(['new-generation', 'reference-guided-generation']);
const attempts = Array.isArray(manifest.attempts) ? manifest.attempts : [];
const byId = new Map();

for (const [index, item] of attempts.entries()) {
  const label = item?.id || `attempt[${index}]`;
  if (!item?.id) errors.push(`${label}: id is required`);
  else if (byId.has(item.id)) errors.push(`${label}: duplicate id`);
  else byId.set(item.id, item);
  if (forbidden.has(item?.mode)) errors.push(`${label}: forbidden ImageGen mode ${item.mode}`);
  else if (!allowed.has(item?.mode)) errors.push(`${label}: mode must be new-generation or reference-guided-generation`);
  if (!['accepted', 'rejected', 'candidate'].includes(item?.status)) errors.push(`${label}: invalid status`);
  if (item?.status === 'rejected' && (!Array.isArray(item.rejectionReasons) || item.rejectionReasons.length === 0)) {
    errors.push(`${label}: rejected attempt requires rejectionReasons`);
  }
  if (!item?.prompt && !item?.promptPath) errors.push(`${label}: prompt or promptPath is required`);
  if (!item?.outputPath || !item?.outputSha256) errors.push(`${label}: outputPath and outputSha256 are required`);
}

for (const item of attempts) {
  const inputs = [...(item.inputAttemptIds || []), ...(item.referenceAttemptIds || [])];
  for (const inputId of inputs) {
    const input = byId.get(inputId);
    if (!input) errors.push(`${item.id}: unknown input attempt ${inputId}`);
    else if (input.status === 'rejected') errors.push(`${item.id}: references rejected attempt ${inputId}`);
  }
  if (item.replaces) {
    const previous = byId.get(item.replaces);
    if (!previous) errors.push(`${item.id}: replaces unknown attempt ${item.replaces}`);
    if (previous?.status === 'rejected' && item.mode !== 'new-generation' && item.mode !== 'reference-guided-generation') {
      errors.push(`${item.id}: rejected predecessor must be replaced by a fresh generation`);
    }
  }
}

if (errors.length) {
  console.error('BLOCK: ImageGen regeneration policy failed');
  for (const error of errors) console.error(`- ${error}`);
  process.exit(1);
}

console.log(`PASS: ${attempts.length} ImageGen attempt record(s) contain no forbidden repair chain`);
