# User decisions and exact-text gate

Mandatory before adaptation, synthesis, rendering, delivery, and after a resume, compaction or handoff. Keep project decisions in the task project, not this reusable skill.

## Authority and rejection

- Read original user edits and approvals plus the durable project decision history. Preserve exact accepted words, not an agent's summary of their meaning. Record turn ID, channel, source/evidence, confirmation time (or explicitly unknown), scope and status. If exact wording cannot be recovered, ask narrowly; do not replace it with an inferred version.
- Record each rejected alternative as prohibited for its turn/channel, with the rejection evidence. A rejected proposal cannot return because a design was regenerated, an old audio master was reused, or a new model continued the work. Preserve history; only an explicit user decision reinstating that alternative may supersede its rejection.
- Voice/timbre, pronunciation, pacing, layout, proof-render and wording approvals are distinct scopes. “Voice is usable” does not approve a rewritten sentence or cancel a wording rejection. Broad production approval does not silently reinstate rejected content.
- If facts, policy or compliance warrant a change, show the exact original/proposal/difference and reason. Until explicitly accepted, do not synthesize or render the disputed alternative. If the original cannot responsibly be used, pause that segment and explain; never silently substitute a supposedly safer wording.

## Machine-readable lock

Use an existing equivalent project schema if it already enforces these invariants. Otherwise create a `user-text-lock.json` with `schemaVersion: 1`, a nonempty `revision`, and `turns`. Each turn has a unique `id`, `status: "approved"`, nonempty `evidence`, and `channels`. Each channel (`voiceover`, `caption`, or `screen`) contains:

```json
{
  "text": "Exact accepted text for this channel.",
  "rejected": [
    {"text": "An explicitly rejected alternative.", "evidence": "Original user rejection reference"}
  ]
}
```

Do not invent approvals to satisfy this format. Keep additional provenance/time/scope in the same project record or linked decision ledger. Display and spoken forms can differ only when both forms are explicitly resolved; do not normalize AI to its spoken form silently.

Export a candidate JSON from the actual synthesis input, caption segments and on-screen text consumed by the renderer: `{"lockRevision":"…","turns":[{"id":"…","channels":{"voiceover":"…","caption":"…","screen":"…"}}]}`. Include every locked turn and exactly the locked channel set. Concatenate split captions in their actual order without adding/removing characters. The lock may represent deliberate line wrapping with newlines; the checker ignores whitespace only, not punctuation or words. Attach source paths/checksums in project QA to identify the inputs actually checked. Never construct candidate text by copying the lock.

Run with an already authorized Python 3 runtime:

```sh
python3 scripts/check_text_lock.py /absolute/project/user-text-lock.json /absolute/project/actual-input-text.json
```

The script rejects missing/unapproved turns, missing evidence, stale revisions, missing/extra channels, text differences and prohibited alternatives with nonzero exit. Wire it into the actual synthesis/render/package commands with fail-fast behavior. Run it at all three gates; do not describe the pipeline as enforced until wiring and a failing-case test have been verified. The script cannot authenticate user evidence or inspect MP4 sound/pixels; those remain separate checks.

## Changes and final verification

For any accepted wording change, update the lock revision with its evidence, synthesize the affected full continuous speaker turn, and invalidate dependent audio hashes, timing, captions, render lock and review approval. Preserve unaffected approved turns. Never relabel old assets as updated.

Before delivery, check the actual exported sound and visible captions against the lock, not merely against the synthesis plan. ASR may flag differences but cannot replace listening. If user listening is needed, request it and report pending status honestly. A user-reported content mismatch immediately invalidates the relevant final approval and blocks packaging; record the rejection without deleting earlier history. Technical pass status is not content acceptance.
