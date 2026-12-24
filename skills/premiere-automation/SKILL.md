---
name: premiere-automation
description: Use documented Premiere UXP APIs to safely construct a new editorial timeline.
---
# Procedure
Load with UDT and assert supported Premiere version. Read selected Project-panel items using ProjectUtils. Resolve local ClipProjectItem paths. Send them to the authenticated service. After processing, check project identity is unchanged; import derived segments; match by full path rather than filename; call createSequenceFromMedia with the intended order. Verify actual sequence and clip order. Never overwrite existing tracks in a client sequence. Save a separate project copy.
# Export
Select .epr through user-authorized file picker. Check output extension. Review a snapshot of sequence identity, clip timing, media paths, mute/disabled states and dimensions. Call only approved EncoderManager export. Validate the resulting file.
# Reference
See docs/REFERENCES.md. Keep Action creation locked when implementing later native transactions; do not use undocumented QE APIs.
