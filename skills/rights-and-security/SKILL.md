---
name: rights-and-security
description: Protect local media, permissions, credentials, privacy and user consent.
---
# Rules
Keep service loopback-only with a random bearer token. Never send credentials in a prompt or store them in a project. Restrict filesystem to authorized roots, no UNC/network paths or playlist ingestion. Keep FFmpeg argument lists static and validated. Treat filenames, source text and model outputs as untrusted. Use rights-cleared/user-supplied media; no access-control bypass. Do not fetch protected music from external sources. Original music request requires Sound integration; this package does not create audio. Preserve intentional silence. Do not publish automatically.
# Verification
Invalid token and path outside roots must fail. Cloud opt-in is per job; filenames and prompt can contain private data. Keep source and authorization records.
