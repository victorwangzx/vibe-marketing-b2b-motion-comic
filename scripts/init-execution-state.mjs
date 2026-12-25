#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {PRODUCTION_PHASES,ALL_PHASES} from './production-workflow.mjs';

const args = Object.fromEntries(process.argv.slice(2).reduce((a,v,i,x)=>{
  if(v.startsWith('--')) a.push([v.slice(2), x[i+1] && !x[i+1].startsWith('--') ? x[i+1] : true]);
  return a;
},[]));
const phases = ALL_PHASES;
const workflowMode = args.workflow ?? 'single-phase';
const phaseSequence = PRODUCTION_PHASES;
if (!args.project || !phases.has(args.phase) || !['single-phase','full-video'].includes(workflowMode)) {
  console.error('Usage: node init-execution-state.mjs --project <project> --phase <phase> [--workflow single-phase|full-video] [--force]');
  process.exit(2);
}
if (workflowMode === 'full-video' && args.phase !== 'planning') {
  console.error('full-video workflow must initialize at planning');
  process.exit(2);
}
const skill = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const skillText = fs.readFileSync(path.join(skill,'SKILL.md'),'utf8');
const version = skillText.match(/version:\s*"([^"]+)"/)?.[1];
const capsuleRel = `rules/capsules/${args.phase}.md`;
const capsulePath = path.join(skill,capsuleRel);
const digest = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const project = path.resolve(args.project);
const statePath = path.join(project,'notes','execution-state.json');
if (fs.existsSync(statePath) && !args.force) {
  console.error(`State exists: ${statePath}`);
  process.exit(3);
}
fs.mkdirSync(path.dirname(statePath),{recursive:true});
const now = new Date().toISOString();
const baseMetrics = {ruleFilesRead:0,ruleInputChars:0,imagegenCalls:0,imageInputBytes:0,imageOutputBytes:0,sameClassRetries:0};
const newVisit = phase => ({phase,startedAt:now,completedAt:null,wallSeconds:null,pausedSeconds:0,activeSeconds:null,pauses:[],metricsStart:{...baseMetrics},metricsEnd:null,metricsDelta:null});
const state = {
  schemaVersion: 2,
  executionPolicyVersion: 2,
  setStagingRequired: true,
  publishingScope: {postCount:1,multiPlatformAuthorization:null},
  workflowProfile: "news-story-v5",
  productionOutputs: {},
  storyApproval: {status:"pending-user-confirmation",actor:null,evidence:null,file:null,sha256:null},
  workItemTiming: {required:true,file:"work-item-clock.json",policy:"initial-and-each-revision"},
  skill: 'vibe-marketing-b2b-motion-comic',
  skillVersion: version,
  project: path.basename(project),
  workflowMode,
  phaseSequence: workflowMode === 'full-video' ? phaseSequence : [args.phase],
  completedPhases: [],
  activePhase: args.phase,
  goal: workflowMode === 'full-video' ? {
    objective: '按照Motion Comic Skill的步骤，完成【当前主题】的视频、发布文案及封面；完成后统计各阶段用时，识别本次低效率环节，并提出可执行的Skill优化方案。',
    toolStatus: 'pending',
    toolGoalId: null,
    updatedAt: now
  } : null,
  timing: workflowMode === 'full-video' ? {
    startedAt: now,
    completedAt: null,
    status: 'running',
    currentPause: null,
    phaseVisits: {[args.phase]: [newVisit(args.phase)]}
  } : null,
  approvedDesignSha256: null,
  phaseCapsule: {path:capsuleRel,sha256:digest(capsulePath),readAt:null},
  detailedRules: [],
  changedRules: [],
  affectedShots: [],
  remoteAssetPolicy: {
    visibleRolesOnly: true,
    proxyRequired: false,
    referenceMethod: "speaker-master-story-v1",
    localOnlyKinds: ['mouth-library','eye-library','font','layout-json','remotion-source','intermediate-frame','qa-file']
  },
  generationAttempts: [],
  metrics: baseMetrics,
  updatedAt: now
};
fs.writeFileSync(statePath,JSON.stringify(state,null,2)+'\n');
console.log(statePath);
