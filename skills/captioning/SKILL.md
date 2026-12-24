---
name: captioning
description: Produce and review timed SRT captions from existing dialogue.
---
# Workflow
Use local optional Whisper transcription of prepared segments. Offset each cue by its timeline start, clip to the segment bounds, preserve spoken meaning, check language and names, and review readability. SRT is a separate file; import manually and inspect against the actual sequence. Avoid captions on non-speech unless accurately labeling relevant sounds. Do not invent dialogue from silent clips.
# Evaluation
Check start/end alignment at every cut, spelling, line length, reading speed, overlap, and placement against platform safe areas. Treat machine transcription as a draft.
