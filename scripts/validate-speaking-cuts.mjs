#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const option = (name) => {
  const index = args.indexOf(name);
  return index >= 0 ? args[index + 1] : undefined;
};
const fail = (message) => {
  console.error(`FAIL ${message}`);
  process.exitCode = 1;
};
const timelinePath = option('--timeline');
const planPath = option('--plan');
if (!timelinePath || !planPath) {
  console.error('Usage: validate-speaking-cuts.mjs --timeline <candidate-viseme-timeline.json> --plan <camera-speech-plan.json>');
  process.exit(2);
}
const timeline = JSON.parse(fs.readFileSync(timelinePath, 'utf8'));
const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const captions = timeline.captions ?? [];
const frames = timeline.frames ?? [];
const fps = plan.fps ?? 30;
const rate = timeline.sampleRate;
if (!Number.isFinite(rate) || !frames.length || !captions.length) fail('timeline must contain sampleRate, frames and captions');
if (!Array.isArray(plan.turns) || !plan.turns.length) fail('plan.turns is required');
const isSpeaking = (sampleStart, sampleEnd) => {
  const start = Math.max(0, Math.floor(sampleStart / rate * fps));
  const end = Math.min(frames.length, Math.ceil(sampleEnd / rate * fps));
  return frames.slice(start, end).some((state) => state !== 'REST');
};
for (const turn of plan.turns ?? []) {
  const prefix = `${turn.id ?? 'unknown turn'}:`;
  if (!turn.a || !turn.b) { fail(`${prefix} needs both A and B speaking views`); continue; }
  for (const [label, view] of Object.entries({A: turn.a, B: turn.b})) {
    for (const field of ['plate', 'componentRoot']) {
      if (!view[field]) fail(`${prefix} ${label}.${field} missing`);
      else if (!fs.existsSync(path.resolve(path.dirname(planPath), view[field]))) fail(`${prefix} ${label}.${field} not found: ${view[field]}`);
    }
  }
  const turnCaptions = captions.filter((cue) => cue.turn === turn.id);
  const cut = turn.a.endSample;
  if (!Number.isFinite(cut)) { fail(`${prefix} A.endSample missing`); continue; }
  const cueBoundary = turnCaptions.some((cue) => cue.endSample === cut);
  if (!cueBoundary) fail(`${prefix} A.endSample ${cut} is not an actual cue boundary`);
  const turnStart = turn.a.startSample ?? turnCaptions[0]?.startSample;
  const turnEnd = turn.b.endSample ?? turnCaptions.at(-1)?.endSample;
  if (!(turnStart >= turnCaptions[0]?.startSample && turnEnd <= turnCaptions.at(-1)?.endSample)) fail(`${prefix} explicit A/B range exceeds actual turn`);
  if (!(turnStart < cut && cut < turnEnd)) fail(`${prefix} cut must leave speaking audio for both A and B`);
  if (!isSpeaking(turnStart, cut)) fail(`${prefix} A has no actual non-REST speaking frames`);
  if (!isSpeaking(cut, turnEnd)) fail(`${prefix} B has no actual non-REST speaking frames`);
  console.log(`PASS ${turn.id} A ${turnStart}-${cut}; B ${cut}-${turnEnd}`);
}
if (process.exitCode) process.exit(1);
console.log('PASS speaking-cut QA: every A→B cut has two actual speaking sides at a cue boundary.');
