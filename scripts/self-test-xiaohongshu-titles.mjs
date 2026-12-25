#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'xhs-title-test-'));
const validator = new URL('./validate-xiaohongshu-titles.mjs', import.meta.url).pathname;
const run = (name, value) => {
  const file = path.join(dir, `${name}.json`);
  fs.writeFileSync(file, JSON.stringify(value));
  return spawnSync(process.execPath, [validator, '--manifest', file], {encoding: 'utf8'}).status;
};
const base = {
  schemaVersion: 1,
  contentType: 'case',
  coreValue: '社区成长中心经营一年后，增长不应以增加科目为唯一标准',
  coverTitle: '长沙成长中心：增长不只加课',
  postTitle: '做了一年后，我更看重什么？',
  coverCoreValueSignal: '增长不只加课',
  postCoreValueSignal: '更看重什么',
  coverAnchor: {status: 'used', type: 'place', text: '长沙', relevance: '案例发生地', verification: '项目记录'},
  postTitleMode: 'question',
  answerInBody: '正文第二段给出三项判断',
  titleRelationship: '地点识别到经营问题',
  contrastMechanism: '具体锚点→真实疑问',
  bodyPayoff: '第二至第四段'
};
if (run('pass', base) !== 0) throw new Error('valid title plan should pass');
if (run('same-title', {...base, postTitle: base.coverTitle}) === 0) throw new Error('identical titles should fail');
if (run('fake-anchor', {...base, coverAnchor: {...base.coverAnchor, text: '北京'}}) === 0) throw new Error('missing cover anchor should fail');
if (run('question-without-answer', {...base, answerInBody: ''}) === 0) throw new Error('unanswered question should fail');
if (run('anchor-only-value', {...base, coverCoreValueSignal: '长沙'}) === 0) throw new Error('anchor alone should not count as core value');
if (run('news-without-core', {...base, contentType: 'news'}) === 0) throw new Error('news title plan without newsCore should fail');
const news = {
  ...base,
  contentType: 'news',
  sourceExcerpt: '甲市召开研修会，提出先改一门',
  coverTitle: '甲市这场研修会，要先改一门',
  postTitle: '本校先从哪一门课看起？',
  coverCoreValueSignal: '先改一门',
  postCoreValueSignal: '哪一门课',
  coverAnchor: {status: 'used', type: 'place', text: '甲市', relevance: '来源地名', verification: '来源摘录'},
  coverProperNouns: ['甲市', '研修会'],
  coverConclusion: '先改一门',
  postLanding: {kind: 'discussion-direction', text: '哪一门课'},
  newsCore: {whatHappened: '召开研修会', affectedWho: '学校', whyItMatters: '先改一门', sourceBoundary: '来源摘录'},
};
if (run('news-sentence', news) !== 0) throw new Error('one-sentence news cover should pass');
if (run('news-word-pile', {...news, coverTitle: '甲市研修会，先改一门'}) === 0) throw new Error('proper nouns stuck together should fail');
if (run('news-noun-not-in-source', {...news, coverProperNouns: ['乙市', '研修会']}) === 0) throw new Error('a proper noun absent from the source excerpt should fail');
console.log('Xiaohongshu title behavioral checks passed: 9');
