# Architecture
UXP UI -> authenticated FastAPI (loopback) -> selected paths validated -> FFprobe / optional silence/scene detection -> local or cloud metadata order -> frame-bounded EDL -> FFmpeg per-segment preparation -> UXP import and new sequence -> review snapshot -> approval -> single-use authorization -> Adobe encoder -> verification.

Jobs: QUEUED → PROCESSING → READY → AWAITING_APPROVAL → APPROVED → EXPORTING → VERIFYING → COMPLETED. Failures/rejections are explicit. The server serializes worker jobs and uses SQLite for durable records, local locks for approval state. This is a single-process desktop service. No arbitrary model-generated JS, shell or FFmpeg filters are executed. Prompt and model output are data; cloud output is constrained to clip IDs.

Future modules: implement a native subclip/source-in-out pipeline, semantic transcription/vision, music edits using authorized files, marker and MOGRT APIs, color-managed finishing, authorized URL ingestion and references, provider adapters, and host-tested session recovery. Keep these behind separate capabilities and never label an untested feature implemented.
