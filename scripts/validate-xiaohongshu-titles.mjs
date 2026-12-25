#!/usr/bin/env node
import fs from 'node:fs';

const args = process.argv.slice(2);
const at = (flag) => {
  const i = args.indexOf(flag);
  return i >= 0 ? args[i + 1] : null;
};
const manifestPath = at('--manifest');
if (!manifestPath) {
  console.error('BLOCK: missing --manifest <xiaohongshu-title-plan.json>');
  process.exit(2);
}

let data;
try {
  data = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
} catch (error) {
  console.error(`BLOCK: cannot read title manifest: ${error.message}`);
  process.exit(2);
}

const errors = [];
const warnings = [];
const requiredText = (key) => {
  if (typeof data[key] !== 'string' || !data[key].trim()) errors.push(`${key} is required`);
};
for (const key of ['contentType', 'coreValue', 'coverTitle', 'postTitle', 'coverCoreValueSignal', 'postCoreValueSignal', 'titleRelationship', 'contrastMechanism', 'bodyPayoff']) requiredText(key);
if (data.schemaVersion !== 1) errors.push('schemaVersion must equal 1');

const contentTypes = new Set(['news', 'policy', 'hotspot', 'case', 'method', 'opinion', 'business']);
if (!contentTypes.has(data.contentType)) errors.push('contentType is invalid');
if (['news', 'policy', 'hotspot'].includes(data.contentType)) {
  for (const key of ['whatHappened', 'affectedWho', 'whyItMatters', 'sourceBoundary']) {
    if (typeof data.newsCore?.[key] !== 'string' || !data.newsCore[key].trim()) errors.push(`newsCore.${key} is required for ${data.contentType}`);
  }
}

const countVisible = (value) => [...new Intl.Segmenter('zh-CN', {granularity: 'grapheme'}).segment(value || '')].length;
const postLength = countVisible(data.postTitle);
if (postLength > 20) errors.push(`postTitle has ${postLength} visible characters; maximum is 20`);
if (postLength > 0 && postLength < 15) warnings.push(`postTitle has ${postLength} visible characters; 15–20 is preferred unless shorter is clearer`);

const normalize = (value) => (value || '').normalize('NFKC').toLowerCase().replace(/[\p{P}\p{S}\s]/gu, '');
if (normalize(data.coverTitle) && normalize(data.coverTitle) === normalize(data.postTitle)) {
  errors.push('coverTitle and postTitle are effectively identical');
}
if (data.coverCoreValueSignal && !data.coverTitle?.includes(data.coverCoreValueSignal)) errors.push('coverCoreValueSignal must appear verbatim in coverTitle');
if (data.postCoreValueSignal && !data.postTitle?.includes(data.postCoreValueSignal)) errors.push('postCoreValueSignal must appear verbatim in postTitle');

const anchor = data.coverAnchor;
if (!anchor || !['used', 'not-applicable'].includes(anchor.status)) {
  errors.push('coverAnchor.status must be used or not-applicable');
} else if (anchor.status === 'used') {
  if (!['place', 'proper-noun', 'event', 'institution', 'project'].includes(anchor.type)) errors.push('coverAnchor.type is invalid');
  for (const key of ['text', 'relevance', 'verification']) {
    if (typeof anchor[key] !== 'string' || !anchor[key].trim()) errors.push(`coverAnchor.${key} is required when used`);
  }
  if (anchor.text && !data.coverTitle?.includes(anchor.text)) errors.push('coverAnchor.text must appear verbatim in coverTitle');
  if (anchor.text && normalize(anchor.text) === normalize(data.coverCoreValueSignal)) errors.push('coverCoreValueSignal cannot be only the place/proper-noun anchor');
} else if (typeof anchor.rationale !== 'string' || !anchor.rationale.trim()) {
  errors.push('coverAnchor.rationale is required when no truthful anchor applies');
}

const modes = new Set(['experience', 'question', 'judgment', 'method']);
if (!modes.has(data.postTitleMode)) errors.push('postTitleMode must be experience, question, judgment or method');
if (data.postTitleMode === 'experience') {
  if (typeof data.experienceBasis !== 'string' || !data.experienceBasis.trim()) errors.push('experienceBasis is required for experience titles');
}
if (data.postTitleMode === 'question') {
  if (typeof data.answerInBody !== 'string' || !data.answerInBody.trim()) errors.push('answerInBody is required for question titles');
  if (!/[？?]/.test(data.postTitle || '')) warnings.push('question title has no question mark; confirm that it still reads as a real question');
}
if (['judgment', 'method'].includes(data.postTitleMode) && (typeof data.priorityReason !== 'string' || !data.priorityReason.trim())) {
  errors.push('priorityReason is required when not using the preferred experience/question modes');
}

if (['news', 'policy', 'hotspot'].includes(data.contentType)) {
  const excerpt = typeof data.sourceExcerpt === 'string' ? data.sourceExcerpt : '';
  if (!excerpt.trim()) errors.push('sourceExcerpt is required and must be copied from the source');
  const nouns = Array.isArray(data.coverProperNouns) ? data.coverProperNouns : null;
  if (!nouns?.length || nouns.some((item) => typeof item !== 'string' || !item.trim())) {
    errors.push('coverProperNouns must list the source proper nouns in title order');
  } else {
    for (const noun of nouns) {
      if (!excerpt.includes(noun)) errors.push(`coverProperNouns item is not in the source excerpt: ${noun}`);
      if (!data.coverTitle?.includes(noun)) errors.push(`coverProperNouns item must appear verbatim in coverTitle: ${noun}`);
    }
  }
  if (typeof data.coverConclusion !== 'string' || !data.coverConclusion.trim()) errors.push('coverConclusion is required');
  else if (!data.coverTitle?.includes(data.coverConclusion)) errors.push('coverConclusion must appear verbatim in coverTitle');
  else if (nouns?.some((noun) => normalize(noun) === normalize(data.coverConclusion))) errors.push('coverConclusion cannot be only a proper noun');
  const parts = [...(nouns || []), data.coverConclusion].filter((item) => typeof item === 'string' && item);
  let leftover = data.coverTitle || '';
  for (const part of [...parts].sort((a, b) => b.length - a.length)) leftover = leftover.split(part).join('');
  if (!leftover.replace(/[\p{P}\p{S}\s]/gu, '')) errors.push('coverTitle must be one sentence, not the proper nouns and conclusion stuck together');
  const landing = data.postLanding;
  if (!landing || !['next-action', 'discussion-direction'].includes(landing.kind)) errors.push('postLanding.kind must be next-action or discussion-direction');
  if (typeof landing?.text !== 'string' || !landing.text.trim()) errors.push('postLanding.text is required');
  else if (!data.postTitle?.includes(landing.text)) errors.push('postLanding.text must appear verbatim in postTitle');
}

if (errors.length) {
  console.error('BLOCK: Xiaohongshu title strategy failed');
  for (const error of errors) console.error(`- ${error}`);
  for (const warning of warnings) console.error(`WARN: ${warning}`);
  process.exit(1);
}
console.log(`PASS: cover/post title strategy valid; postTitle=${postLength} visible characters`);
for (const warning of warnings) console.log(`WARN: ${warning}`);
