---
name: quality-and-approval
description: Inspect the edit and enforce revision-bound approval before the plugin exports.
---
# Gates
Technical: source availability, duration, frame size, fps, sequence order, audio and decode. Creative: opening purpose, continuity, pacing, composition, exposure, dialogue, captions and rights. Human review is mandatory even when automated checks pass.
Prepare a review snapshot with preset hash. Accept explicit approval only for matching current review. Consume authorization once. Re-read snapshot before exporting. A mismatch requires review. Do not imply complete effect-level revision detection: snapshots do not include every effect/keyframe or source byte.
# Acceptance test
Attempt export without approval, reject, approve stale snapshot, then approve current snapshot. Only the final case should authorize one export. A decode failure is not completed delivery.
