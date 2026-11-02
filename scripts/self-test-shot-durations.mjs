#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const validator = fileURLToPath(new URL('./validate-shot-durations.mjs', import.meta.url));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'motion-comic-shot-duration-'));
const run = (name, shots, expected, stage = 'prepare') => {
  const file = path.join(dir, `${name}.json`);
  fs.writeFileSync(file, JSON.stringify({shots}, null, 2));
  const result = spawnSync(process.execPath, [validator, '--timeline', file, '--stage', stage], {encoding: 'utf8'});
  if ((result.status === 0) !== expected) {
    throw new Error(`${name}: expected ${expected ? 'pass' : 'fail'}\n${result.stdout}${result.stderr}`);
  }
};

run('boundaries-pass', [
  {id: 'A', startSeconds: 0, endSeconds: 2.5, durationSeconds: 2.5, shotSize: 'medium'},
  {id: 'B', startSeconds: 2.5, endSeconds: 5.5, durationSeconds: 3, shotSize: 'close-up'},
  {id: 'C', startSeconds: 5.5, endSeconds: 10.5, durationSeconds: 5, shotSize: 'wide'}
], true);
run('too-short', [{id: 'A', startSeconds: 0, endSeconds: 2.49, shotSize: 'medium'}], false);
run('too-long', [{id: 'A', startSeconds: 0, endSeconds: 5.01, shotSize: 'medium'}], false);
run('close-no-exception', [{id: 'A', startSeconds: 0, endSeconds: 4, shotSize: '特写'}], false);
run('close-exception-pass', [{id: 'A', startSeconds: 0, endSeconds: 4, shotSize: 'extreme-close-up', durationException: {reason: '证据细节需要完整停留', normalSpeedReview: {status: 'planned'}}}], true);
run('close-delivery-needs-review', [{id: 'A', startSeconds: 0, endSeconds: 4, shotSize: 'close-up', durationException: {reason: '证据细节需要完整停留', normalSpeedReview: {status: 'planned'}}}], false, 'delivery');
run('close-delivery-reviewed', [{id: 'A', startSeconds: 0, endSeconds: 4, shotSize: 'close-up', durationException: {reason: '证据细节需要完整停留', normalSpeedReview: {status: 'passed'}}}], true, 'delivery');
run('gap-fails', [
  {id: 'A', startSeconds: 0, endSeconds: 3, shotSize: 'medium'},
  {id: 'B', startSeconds: 3.1, endSeconds: 6.1, shotSize: 'medium'}
], false);

fs.rmSync(dir, {recursive: true, force: true});
console.log('Shot duration behavioral checks passed: 8');
