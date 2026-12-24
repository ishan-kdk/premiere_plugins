# Testing and acceptance
## Automated
Run scripts/test.ps1 after setup. The tests use temporary silent synthetic video fixtures and exercise API authentication, path security, prompt parsing, frame accounting, cloud-order validation, actual FFmpeg segment encoding, stale/missing approval rejection, one-time export permit and FFmpeg output verification. Adobe is simulated only for the final render; real Premiere is not opened.

## Windows/Premiere smoke test (required before production)
1. Verify UDT loads the manifest for 27.x. Confirm the token and health endpoint.
2. In a duplicate saved project, import three authorized SDR video clips from the allowed folder. Select them in Project panel.
3. Enter "Create a 5-second square montage, reverse order"; build. Check correct order, separate clips, a new sequence, old sequence unchanged, actual timeline 1080x1080.
4. Repeat with portrait and landscape. Check letterboxing/crop.
5. Use a dialogue clip with obvious long quiet gaps; compare silence option on/off. Listen for clipped words, missing context, sync and abrupt cuts.
6. If speech dependency installed, test SRT and import it manually. Check names, spelling, timing and placement.
7. Turn cloud on only for a test project and verify that order uses allowed IDs and no raw media upload. Turn it off again.
8. Choose a matching Adobe MP4 preset. Before review and approval verify export is unavailable. Reject then prepare a new review. Modify clip timing after review; confirm export is blocked. Restore and review again.
9. Approve and export. After Adobe completion, verify output; inspect playback, frame size, audio and duration.
10. Cancel an export and mark failed. Re-review to retry. Close and reopen the Premiere project; verify linked prepared clips from work directory remain online.
11. Test bad token, missing FFmpeg, unsupported source, media outside configured directories, cloud failure, and backend restart. Confirm clear errors and no destructive editing.

## Troubleshooting
- Panel missing: confirm host application identifier in manifest matches Adobe's current 27.x UDT-generated sample. Use Add Plugin, not Create Plugin. Check UDT console.
- Connection failed: run backend on 8765; confirm token and UXP network allowlist. Do not expose backend or add wildcard CORS.
- No clips found: select imported source videos in Project panel. Root-level import of prepared output is expected. If import returns false, inspect Premiere's Project panel and UDT logs.
- Sequence create or snapshot fails: check exact UXP version, supported clip types, Guid, TickTime and RectF API results. Capture exception from UDT; no export should be enabled.
- EPR rejected: select a real preset exported in Adobe that outputs MP4. Test matching dimensions/frame rate.
- Verification pending: wait for Adobe to finish; if verification reports repeated error, inspect dimensions/duration or decode errors and mark export failed.
- FFmpeg HDR error: supply an SDR conversion made with a color-managed workflow. Do not apply arbitrary LUTs to HDR footage.
