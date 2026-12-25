#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const skill = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'comic-cleanup-'));
const project = path.join(tmp, 'project');
const trash = path.join(tmp, 'trash');
const touch = (rel, body = 'x') => {
  const file = path.join(project, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, body);
};

touch('final/视频.mp4', 'master');
touch('renders/片_v1.0.mp4', 'keep-master');
touch('renders/片_v1.0.silent.mp4', 'silent');
touch('renders/proof-1.mp4', 'proof');
touch('renders/state-render-abc/frame.png', 'frame');
touch('renders/remotion-bundle-xyz/bundle.js', 'bundle');
touch('.cache/webpack/pack', 'cache');
touch('qa/check.jpg', 'qa');
touch('assets/scenes/hero.png', 'imagegen');
touch('assets/registered/KEEP/eyes-OPEN.png', 'keep-face');
touch('assets/registered/OLD/eyes-OPEN.png', 'old-face');
touch('source/film-payload.json', JSON.stringify({ image: 'assets/registered/KEEP/eyes-OPEN.png' }));
touch('notes/execution-state.json', '{}');

const run = spawnSync(process.execPath, [
  path.join(skill, 'scripts', 'cleanup-project-intermediates.mjs'),
  '--project', project,
  '--trash-dir', trash,
], { encoding: 'utf8' });
if (run.status !== 0) throw new Error(run.stdout + run.stderr);

const exists = (rel) => fs.existsSync(path.join(project, rel));
for (const rel of ['final/视频.mp4', 'renders/片_v1.0.mp4', 'assets/scenes/hero.png', 'assets/registered/KEEP/eyes-OPEN.png', 'source/film-payload.json', 'notes/cleanup-receipt.json']) {
  if (!exists(rel)) throw new Error('removed a kept file: ' + rel);
}
for (const rel of ['.cache', 'qa', 'renders/片_v1.0.silent.mp4', 'renders/proof-1.mp4', 'renders/state-render-abc', 'renders/remotion-bundle-xyz', 'assets/registered/OLD']) {
  if (exists(rel)) throw new Error('left an intermediate: ' + rel);
}
const receipt = JSON.parse(fs.readFileSync(path.join(project, 'notes', 'cleanup-receipt.json'), 'utf8'));
if (receipt.status !== 'complete' || receipt.moved.length < 6) throw new Error('receipt incomplete: ' + JSON.stringify(receipt));
const again = spawnSync(process.execPath, [
  path.join(skill, 'scripts', 'cleanup-project-intermediates.mjs'),
  '--project', project,
  '--trash-dir', trash,
], { encoding: 'utf8' });
if (again.status !== 0) throw new Error(again.stdout + again.stderr);
console.log(JSON.stringify({ ok: true, checks: ['keeps-final-master-scene-and-referenced-registration', 'moves-cache-qa-bundles-frames-silent-proof-and-unused-registration', 'writes-receipt', 'second-run'] }));
