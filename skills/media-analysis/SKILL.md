---
name: media-analysis
description: Inspect local authorized media and prepare safe derivatives.
---
# Workflow
Resolve canonical absolute paths inside configured roots; reject remote/UNC paths and unsupported containers. Probe duration, stream, dimensions and transfer function. Distinguish VFR from target timeline fps. For silence, preserve handles and all-silent clips; never infer speech intent from silence alone. Scene detection uses visual difference, not semantic understanding. Fit framing preserves content with padding; fill framing crops, so review faces and logos. Normalize frame cadence and maintain sound sync. Keep a source map. Avoid blind HDR-to-SDR conversion.
# Test
Two 1.6-second clips, select 2 seconds at 25 fps; verify frame count, ordered media and output dimensions.
