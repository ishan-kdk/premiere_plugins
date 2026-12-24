---
name: prompt-to-edit
description: Translate an editorial brief into bounded, validated operations.
---
# Decision rules
Use affirmative, explicit instructions. Parse duration, aspect, frame rate, selected media, and the intended order. Local prompt rules recognize reverse order, alphabetical, longest first, remove silence/pauses, split scenes, captions, warm/cool/monochrome, crop to fill and audio leveling. Prefer explicit UI constraints; inspect interpreted settings in edit-plan.json. Do not treat a negative wording or a generic cinematic brief as a reliable machine command. Complex semantic instructions require human planning or a verified vision tool.
# Workflow
Map IDs to inspected sources; select a consistent order; quantize segment boundaries to target frame units; budget target frames; flag insufficient media rather than duplicate footage; render individual segments; validate sequence.
# Test
A 2-second, 25-fps edit requires 50 output frames. With 30 usable frames in first shot, use 20 from next. The timeline must have no unintentional gap.
