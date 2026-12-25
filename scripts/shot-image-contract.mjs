import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const sha = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
export const sceneImagePath = id => `assets/scenes/${id}.png`;
export function shotIdentityErrors(id, scene) {
  const match = String(id).match(/^(S\d{2,})(?:T|s)(\d{2,})$/);
  if (!match || Number(match[1].slice(1)) < 1 || Number(match[2]) < 1)
    return [`${id}: shot ID must use scene+shot form S01T01`];
  return scene && scene !== match[1] ? [`${id}: scene prefix differs from ${scene}`] : [];
}

// Full production preflight: actual design, image files, generation requests and
// actual timeline are inspected. Naming alone does not prove visual quality.
export async function inspectShotImages({manifest, timeline, publicDir}) {
  const errors = [], rows = [];
  try {
    const file = path.resolve(manifest), base = path.dirname(file);
    const data = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (data.schemaVersion !== 1) errors.push('shot-image manifest schemaVersion must be 1');
    const {inspectVideoDesignLock} = await import('./validate-video-design-shots.mjs');
    const design = inspectVideoDesignLock(path.resolve(base, data.videoDesignLock));
    errors.push(...design.errors);
    const images = data.shots;
    if (!Array.isArray(images) || !images.length) throw Error('No per-shot image records');
    const ids = new Set(), paths = new Set(), hashes = new Map(), generations = new Map();
    const resolve = name => path.resolve(base, name);
    for (const row of images) {
      if (typeof row.sceneId !== 'string') errors.push(`${row.id}: missing sceneId`);
      errors.push(...shotIdentityErrors(row.id, row.sceneId));
      if (ids.has(row.id)) errors.push(`Duplicate image record: ${row.id}`);
      ids.add(row.id);
      if (!design.shotIds.includes(row.id)) errors.push(`Image shot absent from design: ${row.id}`);
      const image = resolve(row.image);
      if(row.existingImageReuse){
        const reuse=row.existingImageReuse,authFile=resolve(reuse.authorization.file);
        if(sha(authFile)!==reuse.authorization.sha256)throw Error(row.id+': stale user reuse authorization');
        const auth=JSON.parse(fs.readFileSync(authFile));
        if(auth.actor!=='user'||auth.allowExistingShotReuse!==true||!auth.evidence)throw Error(row.id+': explicit existing-shot reuse is not authorized');
        const generation=row.generation,requestFile=resolve(generation.requestFile),request=JSON.parse(fs.readFileSync(requestFile));
        if(sha(requestFile)!==generation.requestSha256||request.generationMode!=='new-full-generation'||request.shotId!==reuse.sourceShotId)throw Error(row.id+': reused source generation provenance differs');
        const reviewFile=resolve(reuse.review.file),review=JSON.parse(fs.readFileSync(reviewFile));
        if(sha(reviewFile)!==reuse.review.sha256||review.status!=='reviewed'||review.imageSha256!==sha(image)||!review.findings?.length)throw Error(row.id+': reused image lacks current scoped review');
        if(row.imageSha256!==sha(image))throw Error(row.id+': reused image content changed');
        if(request.visibleSpeakingRole!==design.shotSpeakers[row.id]||request.faceView!==design.shotFaceViews[row.id])throw Error(row.id+': reused speaking role/view differs');
        rows.push({id:row.id,file:fs.realpathSync(image),sha256:sha(image),generationId:generation.id,reusedSourceShotId:reuse.sourceShotId,independentNewGeneration:false});
        continue;
      }
      const canonicalName = path.basename(image) === row.id + '.png';
      let reviewedVersionedHero = false;
      if (canonicalName && row.id === design.openingContract?.shotId && row.generation?.heroBinding) {
        const binding = row.generation.heroBinding, masterFile = resolve(binding.file);
        if (sha(masterFile) === binding.sha256) {
          const masters = JSON.parse(fs.readFileSync(masterFile, 'utf8')), core = masters.coreMaster;
          if (core?.image?.file && core?.review?.file && masters.design?.file) {
            const mb = path.dirname(masterFile), reviewFile = path.resolve(mb, core.review.file);
            const review = JSON.parse(fs.readFileSync(reviewFile, 'utf8'));
            const requestFile = resolve(row.generation.requestFile), request = JSON.parse(fs.readFileSync(requestFile, 'utf8'));
            reviewedVersionedHero = core.kind === 'normal-perspective' && core.shotId === row.id
              && fs.realpathSync(path.resolve(mb, core.image.file)) === fs.realpathSync(image)
              && core.image.sha256 === sha(image) && row.imageSha256 === sha(image)
              && sha(reviewFile) === core.review.sha256 && review.status === 'reviewed'
              && review.imageSha256 === sha(image) && review.shotId === row.id
              && Array.isArray(review.unresolved) && review.unresolved.length === 0
              && review.generationId === row.generation.id
              && review.generationRequest?.sha256 === row.generation.requestSha256
              && path.resolve(path.dirname(reviewFile), review.generationRequest.file) === requestFile
              && sha(requestFile) === row.generation.requestSha256
              && request.shotId === row.id && request.spatialStage === 'core-master'
              && request.generationMode === 'new-full-generation' && request.sceneImage === sceneImagePath(row.id)
              && sha(path.resolve(mb, masters.design.file)) === design.sha256 && masters.design.sha256 === design.sha256
              && review.completeCast === true
              && masters.world?.file && sha(path.resolve(mb, masters.world.file)) === masters.world.sha256
              && review.worldSha256 === masters.world.sha256
              && masters.layoutMaster?.image?.file
              && sha(path.resolve(mb, masters.layoutMaster.image.file)) === masters.layoutMaster.image.sha256
              && review.layoutImageSha256 === masters.layoutMaster.image.sha256
              && request.actualImageInputs?.some(input => fs.realpathSync(path.resolve(path.dirname(requestFile), input)) === fs.realpathSync(path.resolve(mb, masters.layoutMaster.image.file)))
              && (design.openingContract.requiredVisibleRoles??design.openingContract.speakingRoles).every(role => request.visibleRoles?.includes(role) && review.identityRoles?.includes(role));
          }
        }
      }
      if (!canonicalName || (!path.relative(path.parse(image).root, path.dirname(image)).split(path.sep).includes(row.visualKind==='graphic'?'graphics':'scenes') && !reviewedVersionedHero))
        errors.push(`${row.id}: image must be scenes/${row.id}.png or an immutable version beneath scenes/ with the same shot ID`);
      const real = fs.realpathSync(image), digest = sha(image);
      if (!fs.readFileSync(image).subarray(0, 8).equals(Buffer.from([137,80,78,71,13,10,26,10])))
        errors.push(`${row.id}: scene image is not an actual PNG`);
      if (paths.has(real)) errors.push(`${row.id}: another shot uses the same image file`);
      paths.add(real);
      if (row.imageSha256 !== digest) errors.push(`${row.id}: actual image SHA differs`);
      if (hashes.has(digest)) errors.push(`${row.id}: renamed/copied image repeats ${hashes.get(digest)}`);
      hashes.set(digest, row.id);
      const generation = row.generation;
      if (!generation?.id) throw Error(`${row.id}: missing independent generation record`);
      if (generations.has(generation.id)) errors.push(`${row.id}: generation reused from ${generations.get(generation.id)}`);
      generations.set(generation.id, row.id);
      if (generation.kind === 'imagegen-full-generation') {
        const requestFile = resolve(generation.requestFile);
        if (sha(requestFile) !== generation.requestSha256) errors.push(`${row.id}: generation request SHA differs`);
        const request = JSON.parse(fs.readFileSync(requestFile, 'utf8'));
        let bindsShot = request.shotId === row.id && request.sceneImage === sceneImagePath(row.id);
        // The immutable preparation request may predate registration under the
        // actual opening ID. Require the exact reviewed Hero, never any alias.
        if (!bindsShot && request.shotId === 'CORE-MASTER' && request.spatialStage === 'core-master'
            && row.id === design.openingContract?.shotId && request.sceneImage === sceneImagePath(row.id)) {
          const binding = generation.heroBinding;
          if (binding?.file && binding.sha256) {
            const masterFile = resolve(binding.file);
            if (sha(masterFile) === binding.sha256) {
              const masters = JSON.parse(fs.readFileSync(masterFile, 'utf8')), core = masters.coreMaster;
              const mb = path.dirname(masterFile), ci = core?.image, cr = core?.review;
              if (ci?.file && cr?.file && core.kind === 'normal-perspective' && core.shotId === row.id) {
                const imageFile = path.resolve(mb, ci.file), reviewFile = path.resolve(mb, cr.file);
                if (fs.realpathSync(imageFile) === real && ci.sha256 === digest && sha(reviewFile) === cr.sha256) {
                  const review = JSON.parse(fs.readFileSync(reviewFile, 'utf8')), original = review.generationRequest;
                  bindsShot = review.status === 'reviewed' && review.imageSha256 === digest
                    && Array.isArray(review.unresolved) && review.unresolved.length === 0
                    && original?.sha256 === generation.requestSha256
                    && path.resolve(path.dirname(reviewFile), original.file) === requestFile
                    && (design.openingContract.requiredVisibleRoles??design.openingContract.speakingRoles).every(role => request.visibleRoles?.includes(role));
                }
              }
            }
          }
        }
        if (!bindsShot)
          errors.push(`${row.id}: request does not bind this independent shot image`);
        if (request.generationMode !== 'new-full-generation') errors.push(`${row.id}: request is not full generation`);
      } else if (generation.kind === 'authored-graphic') {
        // News tables/captions remain locally typeset rather than AI lettering.
        if (row.visualKind !== 'graphic' || design.shotVisualKinds[row.id] !== 'graphic') errors.push(`${row.id}: authored graphic cannot stand in for a scene image`);
        if (sha(resolve(generation.producerFile)) !== generation.producerSha256)
          errors.push(`${row.id}: graphic producer differs`);
      } else errors.push(`${row.id}: unsupported generation kind`);
      rows.push({id: row.id, file: real, sha256: digest, generationId: generation.id});
    }
    for (const id of design.shotIds) if (!ids.has(id)) errors.push(`Design shot has no independent image: ${id}`);
    let timelineSha256 = null;
    if (timeline) {
      const timelineFile = path.resolve(timeline), spec = JSON.parse(fs.readFileSync(timelineFile, 'utf8'));
      const root = publicDir ? path.resolve(publicDir) : path.join(path.dirname(timelineFile), 'public');
      timelineSha256 = sha(timelineFile);
      if(design.openingContract){
        const first=spec.shots?.[0],expected=design.openingContract;
        const expectedMaster = expected.workflowProfile==='news-story-v5' ? 'normal-perspective-hero' : 'relationship-core';
        if(first?.id!==expected.shotId || first?.masterType!==expectedMaster) errors.push('Opening timeline does not consume its actual designed Hero/core first');
        for(const role of expected.speakingRoles)if(!spec.openingContract?.speakingRoles?.includes(role))errors.push('Opening timeline omits designed speaker '+role);
        for(const role of (expected.requiredVisibleRoles??expected.speakingRoles))if(!first?.visibleRoles?.includes(role)||(expected.workflowProfile==='news-story-v5'&&!spec.openingContract?.visibleRoles?.includes(role)))errors.push('Opening timeline omits designed visible cast '+role);
        if(expected.workflowProfile==='news-story-v5'&&!['front','three-quarter'].includes(first?.faceView))errors.push('Opening first speaker must be front or three-quarter');
      }

      const seen = new Set();
      for (const shot of spec.shots) {
        if (seen.has(shot.id)) errors.push(`Timeline repeats shot: ${shot.id}`);
        seen.add(shot.id);
        const record = rows.find(row => row.id === shot.id), source = shot.sceneImage ?? shot.image;
        if (!record || !source) { errors.push(`${shot.id}: timeline has no bound scene image`); continue; }
        if (fs.realpathSync(path.resolve(root, source)) !== record.file)
          errors.push(`${shot.id}: actual timeline image differs from the design-bound image`);
      }
      for (const id of ids) if (!seen.has(id)) errors.push(`Planned image not consumed by timeline: ${id}`);
    }
    return {passed: !errors.length, errors, shots: rows, timelineSha256,
      manifestSha256: sha(file), designSha256: design.sha256,
      limits: 'Actual design/file/request/timeline binding and exact-copy replay only. Independent generation provenance and visual/semantic QA remain required; modified duplicates are not detected by file SHA alone.'};
  } catch (error) {
    return {passed: false, errors: [...errors, error.message], shots: rows};
  }
}
