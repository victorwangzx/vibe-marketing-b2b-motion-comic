#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import {inspectShotImages} from './shot-image-contract.mjs';
const args = process.argv.slice(2), get = key => args[args.indexOf(key) + 1];
if (args.includes('--help')) {
  console.log('Usage: validate-shot-images.mjs --manifest FILE --timeline FILE [--public-dir DIR] [--report FILE]');
} else if (!args.includes('--manifest') || !args.includes('--timeline')) {
  console.error('Require --manifest and the actual --timeline'); process.exitCode = 2;
} else {
  const result = await inspectShotImages({manifest: get('--manifest'), timeline: get('--timeline'), publicDir: args.includes('--public-dir') ? get('--public-dir') : undefined});
  if (args.includes('--report')) { const file = path.resolve(get('--report')); fs.mkdirSync(path.dirname(file), {recursive: true}); fs.writeFileSync(file, JSON.stringify(result, null, 2) + '\n'); }
  console.log(JSON.stringify(result, null, 2)); process.exitCode = result.passed ? 0 : 1;
}
