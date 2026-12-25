#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const args = Object.fromEntries(process.argv.slice(2).reduce((rows, value, index, all) => {
  if (value.startsWith('--')) rows.push([value.slice(2), all[index + 1] && !all[index + 1].startsWith('--') ? all[index + 1] : true]);
  return rows;
}, []));

if (!args.project) {
  console.error('Usage: node cleanup-project-intermediates.mjs --project <项目> [--trash-dir <目录>]');
  process.exit(2);
}

const project = path.resolve(args.project);
const finalDir = path.join(project, 'final');
if (!fs.existsSync(finalDir) || !fs.statSync(finalDir).isDirectory()) {
  console.error('final/ must exist before cleanup');
  process.exit(1);
}
const finals = fs.readdirSync(finalDir).filter((name) => !name.startsWith('.'));
if (!finals.length) {
  console.error('final/ has no audience files; cleanup waits until delivery is in final/');
  process.exit(1);
}

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..+/, '').replace('T', '-');
const trashRoot = path.resolve(args['trash-dir'] || path.join(os.homedir(), '.Trash'));
const dest = path.join(trashRoot, `${path.basename(project)}-中间态-${stamp}`);

function bytesOf(target) {
  const stat = fs.lstatSync(target);
  if (!stat.isDirectory()) return stat.size;
  let total = 0;
  for (const name of fs.readdirSync(target)) total += bytesOf(path.join(target, name));
  return total;
}

function referencedRegistered() {
  const ids = new Set();
  const files = [
    path.join(project, 'source', 'film-payload.json'),
    path.join(project, 'scripts', 'Film.tsx'),
  ];
  for (const file of files) {
    if (!fs.existsSync(file)) continue;
    const text = fs.readFileSync(file, 'utf8');
    for (const match of text.matchAll(/assets\/registered\/([^/"'\\]+)/g)) ids.add(match[1]);
  }
  return ids;
}

const moves = [];
const cache = path.join(project, '.cache');
if (fs.existsSync(cache)) moves.push(cache);

const renders = path.join(project, 'renders');
if (fs.existsSync(renders)) {
  for (const name of fs.readdirSync(renders)) {
    if (name.startsWith('state-render-') || name.startsWith('remotion-bundle-') || name === 'remotion-public' || name.startsWith('proof-') || name.endsWith('.silent.mp4')) {
      moves.push(path.join(renders, name));
    }
  }
}

const qa = path.join(project, 'qa');
if (fs.existsSync(qa)) moves.push(qa);

const registered = path.join(project, 'assets', 'registered');
const keepRegistered = referencedRegistered();
if (fs.existsSync(registered) && keepRegistered.size) {
  for (const name of fs.readdirSync(registered)) {
    if (!keepRegistered.has(name)) moves.push(path.join(registered, name));
  }
}

const moved = [];
if (moves.length) fs.mkdirSync(dest, { recursive: true });
for (const src of moves) {
  if (!fs.existsSync(src)) continue;
  const rel = path.relative(project, src);
  const target = path.join(dest, rel);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const size = bytesOf(src);
  fs.renameSync(src, target);
  moved.push({ path: rel, bytes: size });
}

fs.mkdirSync(path.join(project, 'notes'), { recursive: true });
const receipt = {
  schemaVersion: 1,
  status: 'complete',
  cleanedAt: new Date().toISOString(),
  trashDir: moves.length ? dest : null,
  moved,
  kept: [
    'final/',
    'source/',
    'notes/',
    'scripts/',
    'video-design/',
    'infographics/',
    'assets/scenes/',
    'assets/covers/',
    'assets/audio/',
    'assets/typography/',
    'renders/*有声母版*',
    ...[...keepRegistered].map((id) => `assets/registered/${id}/`),
  ],
};
const receiptPath = path.join(project, 'notes', 'cleanup-receipt.json');
fs.writeFileSync(receiptPath, JSON.stringify(receipt, null, 2) + '\n');
console.log(JSON.stringify({ ok: true, receipt: receiptPath, moved: moved.length, trashDir: receipt.trashDir }, null, 2));
