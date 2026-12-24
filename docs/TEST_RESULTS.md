# Build verification (2026-12-24)
Environment: Linux build workspace, Python 3.12.16, Node 24.24.0, FFmpeg 7.1.6.
Passed:
- JavaScript parse (node --check premiere-plugin/main.js)
- JSON manifest parse
- Python compile
- Six unittest tests: auth/path, frame budget, integration, model validation, prompt parsing, silence range logic.
- Integration: generate silent source fixtures, real FFmpeg individual segment encoding, 2-second 1080×1080 output, one-use approval guard, stale approval rejection, simulated final output full decode and metadata check.
Not tested: Windows PowerShell execution, installed Premiere / UDT UI, actual EncoderManager rendering, EPR file compatibility, cloud API call, local Whisper model download/transcription, HDR workflow, complex timelines. Host tests are mandatory. The included synthetic test source and mock EPR are temporary and are not packaged.
