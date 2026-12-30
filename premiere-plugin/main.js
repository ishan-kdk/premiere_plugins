
"use strict";

const ppro = require("premierepro");
const uxp = require("uxp");

const $ = id => document.getElementById(id);

// IMPORTANT: Use a normal URL, not Markdown link syntax.
const API = "http://127.0.0.1:8765";

let job = null;
let project = null;
let sequence = null;
let preset = null;
let reviewed = null;
let busy = false;
let exporting = false;
let connected = false;

// --------------------------------------------------
// UI HELPERS
// --------------------------------------------------

function status(message) {
  const el = $("status");
  if (el) el.textContent = String(message);
}

function output(value) {
  const el = $("out");

  if (!el) return;

  el.textContent =
    typeof value === "string"
      ? value
      : JSON.stringify(value, null, 2);
}

function setText(id, value) {
  const el = $(id);
  if (el) el.textContent = String(value);
}

function setDisabled(id, disabled) {
  const el = $(id);
  if (el) el.disabled = Boolean(disabled);
}

function requireElement(id) {
  const el = $(id);

  if (!el) {
    throw new Error(
      `Missing UI element "${id}". Check index.html.`
    );
  }

  return el;
}

// --------------------------------------------------
// GLOBAL ERROR HANDLING
// --------------------------------------------------

window.addEventListener("error", ev => {
  try {
    status(
      "Script error: " +
      (ev.message || "Unknown error")
    );

    output(
      String(
        ev.error?.stack ||
        ev.message ||
        ev
      )
    );
  } catch (_) {}
});

window.addEventListener("unhandledrejection", ev => {
  try {
    const reason = ev.reason;

    status(
      "Promise error: " +
      (reason?.message || String(reason))
    );

    output(
      String(
        reason?.stack ||
        reason
      )
    );
  } catch (_) {}
});

// --------------------------------------------------
// PREMIERE HOST INFORMATION
// --------------------------------------------------

try {
  const hostVersion = uxp.host.version;

  setText(
    "host",
    "Premiere " + hostVersion + " · Local + optional cloud"
  );
} catch (error) {
  status("Unable to read Premiere host version.");
  output(error.message);
}

// --------------------------------------------------
// BUTTON STATES
// --------------------------------------------------

function invalidate() {
  reviewed = null;

  const confirm = $("confirm");

  if (confirm) {
    confirm.checked = false;
  }

  buttons();
}

function buttons() {
  setDisabled("build", busy || exporting || !connected);
  setDisabled("export", busy || exporting || !connected);
  setDisabled("preset", busy || exporting || !connected);

  setDisabled(
    "review",
    busy || exporting ||
    !job ||
    !sequence ||
    !preset
  );

  setDisabled(
    "reject",
    busy ||
    !reviewed ||
    exporting
  );

  const confirm = $("confirm");

  setDisabled(
    "export",
    busy ||
    !reviewed ||
    !confirm ||
    !confirm.checked ||
    exporting
  );

  setDisabled(
    "verify",
    busy || !exporting
  );

  setDisabled(
    "failed",
    busy || !exporting
  );
}

// --------------------------------------------------
// BACKEND API
// --------------------------------------------------

async function api(path, body) {
  const token = requireElement("token").value.trim();

  if (!token) {
    throw new Error("Enter your backend authentication token.");
  }

  if (typeof path !== "string" || !path.startsWith("/")) {
    throw new Error("Invalid API endpoint.");
  }

  const controller = new AbortController();

  // Longer timeout for backend operations.
  const timeoutMs = 30000;

  const timer = setTimeout(() => {
    controller.abort();
  }, timeoutMs);

  const options = {
    method: body === undefined ? "GET" : "POST",

    headers: {
      Authorization: "Bearer " + token,
      Accept: "application/json"
    },

    signal: controller.signal
  };

  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  try {
    const response = await fetch(
      API + path,
      options
    );

    const raw = await response.text();

    let data = {};

    if (raw) {
      try {
        data = JSON.parse(raw);
      } catch (_) {
        data = {
          detail: raw
        };
      }
    }

    if (!response.ok) {
      let message = "";

      if (typeof data.detail === "string") {
        message = data.detail;
      } else {
        message = JSON.stringify(
          data.detail || data
        );
      }

      throw new Error(
        `HTTP ${response.status}: ${message}`
      );
    }

    return data;

  } catch (error) {
    if (error?.name === "AbortError") {
      throw new Error(
        `Backend request timed out: ${API + path}`
      );
    }

    if (
      error?.name === "TypeError" ||
      String(error?.message || "").toLowerCase().includes("fetch")
    ) {
      throw new Error(
        "Cannot connect to EDITOR AI backend. " +
        "Check that FastAPI is running at " + API
      );
    }

    throw error;

  } finally {
    clearTimeout(timer);
  }
}

// --------------------------------------------------
// ACTION WRAPPER
// --------------------------------------------------

async function action(fn) {
  if (busy) return;

  busy = true;
  buttons();

  try {
    await fn();

  } catch (error) {
    status("Error: " + (error?.message || String(error)));

    output(
      String(
        error?.stack ||
        error
      )
    );

  } finally {
    busy = false;
    buttons();
  }
}

// --------------------------------------------------
// MEDIA PATH HELPERS
// --------------------------------------------------

function pathKey(path) {
  return String(path)
    .replace(/\\/g, "/")
    .toLowerCase();
}

// --------------------------------------------------
// GET SELECTED PROJECT MEDIA
// --------------------------------------------------

async function selected(p) {
  const selection =
    await ppro.ProjectUtils.getSelection(p);

  const candidates =
    await selection.getItems();

  const clips = [];
  const seen = new Set();

  for (const item of candidates) {
    try {
      const clip =
        ppro.ClipProjectItem.cast(item);

      if (!clip) continue;

      const path =
        await clip.getMediaFilePath();

      if (!path) continue;

      const key = pathKey(path);

      if (!seen.has(key)) {
        seen.add(key);

        clips.push({
          id: "c" + clips.length,
          path
        });
      }

    } catch (_) {
      // Ignore non-media project items.
    }
  }

  if (!clips.length) {
    throw new Error(
      "Select imported VIDEO files in the Premiere Project panel. " +
      "Do not select timeline clips."
    );
  }

  return clips;
}

// --------------------------------------------------
// WAIT FOR BACKEND JOB
// --------------------------------------------------

async function waitJob(id) {
  const maxAttempts = 7200;
  const intervalMs = 1250;

  for (let i = 0; i < maxAttempts; i++) {
    const data = await api(
      "/api/jobs/" + encodeURIComponent(id)
    );

    status(
      data.progress ||
      data.state ||
      "Processing..."
    );

    if (data.state === "READY") {
      if (!data.plan) {
        throw new Error(
          "Backend job completed without an editing plan."
        );
      }

      return data.plan;
    }

    if (data.state === "FAILED") {
      throw new Error(
        data.error ||
        "Backend job failed. Start a new job."
      );
    }

    await new Promise(resolve => {
      setTimeout(resolve, intervalMs);
    });
  }

  throw new Error(
    "Job polling timed out. Backend job ID: " + id
  );
}

// --------------------------------------------------
// FIND IMPORTED CLIPS
// --------------------------------------------------

async function importedClips(root, paths) {
  const lookup = new Map();

  const items = await root.getItems();

  for (const item of items) {
    try {
      const clip =
        ppro.ClipProjectItem.cast(item);

      if (!clip) continue;

      const mediaPath =
        await clip.getMediaFilePath();

      const key = pathKey(mediaPath);

      if (
        paths.some(path => pathKey(path) === key)
      ) {
        lookup.set(key, clip);
      }

    } catch (_) {}
  }

  return paths.map(path => {
    const clip = lookup.get(pathKey(path));

    if (!clip) {
      throw new Error(
        "Imported clip not found: " + path
      );
    }

    return clip;
  });
}

// --------------------------------------------------
// BUILD EDITING SEQUENCE
// --------------------------------------------------

async function build() {
  if (!String(uxp.host.version).startsWith("27.")) {
    throw new Error(
      "This build targets Premiere Pro 27.x."
    );
  }

  invalidate();

  job = null;
  sequence = null;
  project = null;

  const p =
    await ppro.Project.getActiveProject();

  if (!p || !p.path) {
    throw new Error(
      "Open a saved Premiere project before editing."
    );
  }

  status("Reading selected media...");

  const clips = await selected(p);

  const request = {
    prompt: $("prompt").value.trim(),

    clips,

    ratio: $("ratio").value,

    fps: Number($("fps").value),

    target_seconds:
      $("target").value
        ? Number($("target").value)
        : null,

    remove_silence:
      $("silence").checked,

    split_scenes:
      $("scenes").checked,

    captions:
      $("captions").checked,

    level_audio:
      $("audio").checked,

    cloud:
      $("cloud").checked
  };

  if (
    !Number.isFinite(request.fps) ||
    request.fps <= 0
  ) {
    throw new Error("Enter a valid FPS value.");
  }

  if (
    request.target_seconds !== null &&
    (
      !Number.isFinite(request.target_seconds) ||
      request.target_seconds <= 0
    )
  ) {
    throw new Error(
      "Target duration must be greater than zero."
    );
  }

  status("Submitting editing job...");

  const acknowledgement =
    await api("/api/jobs", request);

  if (!acknowledgement.id) {
    throw new Error(
      "Backend did not return a job ID."
    );
  }

  job = acknowledgement.id;

  status("AI is preparing your editing plan...");

  const plan = await waitJob(job);

  // Verify the active project has not changed.
  const current =
    await ppro.Project.getActiveProject();

  if (
    !current ||
    String(current.guid) !== String(p.guid) ||
    current.name !== p.name ||
    current.path !== p.path
  ) {
    throw new Error(
      "Active Premiere project changed during processing. " +
      "Reopen the original project and start again."
    );
  }

  project = p;

  const root = await p.getRootItem();

  const target =
    ppro.ProjectItem.cast(root);

  if (!Array.isArray(plan.segments) || !plan.segments.length) {
    throw new Error(
      "Editing plan contains no usable segments."
    );
  }

  const paths = plan.segments.map(segment => {
    if (!segment.path) {
      throw new Error(
        "Editing plan contains a segment without a media path."
      );
    }

    return segment.path;
  });

  status("Importing prepared media into Premiere...");

  const imported = await p.importFiles(
    paths,
    true,
    target,
    false
  );

  if (!imported) {
    throw new Error(
      "Premiere media import failed."
    );
  }

  const ordered =
    await importedClips(root, paths);

  status("Creating Premiere sequence...");

  sequence = await p.createSequenceFromMedia(
    "EDITOR AI " + String(job).slice(0, 8),
    ordered,
    target
  );

  if (!sequence) {
    throw new Error(
      "Premiere sequence creation failed."
    );
  }

  if (!await p.openSequence(sequence)) {
    throw new Error(
      "Could not open generated sequence. Open it manually."
    );
  }

  // Verify sequence ordering.
  const snap = JSON.parse(
    await snapshot()
  );

  const videoItems = snap.tracks
    .filter(track => track.kind === "video")
    .flatMap(track => track.items)
    .sort((a, b) => a.start - b.start);

  const actualPaths =
    videoItems.map(item => pathKey(item.path));

  const expectedPaths =
    paths.map(path => pathKey(path));

  if (
    JSON.stringify(actualPaths) !==
    JSON.stringify(expectedPaths)
  ) {
    throw new Error(
      "Premiere sequence order differs from the AI plan. " +
      "Inspect the sequence. Export remains locked."
    );
  }

  status(
    "Sequence created. Save your project, review playback, and choose an export preset."
  );

  output({
    job,

    method: plan.method,

    seconds: plan.total_seconds,

    size: [
      plan.width,
      plan.height
    ],

    captions: plan.captions,

    warnings: plan.warnings,

    planFile:
      paths[0].replace(
        /[^/\\]+$/,
        "edit-plan.json"
      )
  });
}

// --------------------------------------------------
// TIMELINE SNAPSHOT
// --------------------------------------------------

async function snapshot() {
  const current =
    await ppro.Project.getActiveProject();

  const active =
    current &&
    await current.getActiveSequence();

  if (
    !current ||
    !active ||
    !sequence ||
    !project ||
    String(active.guid) !== String(sequence.guid) ||
    String(current.guid) !== String(project.guid) ||
    current.name !== project.name ||
    current.path !== project.path
  ) {
    throw new Error(
      "Open the generated EDITOR AI sequence in its original project."
    );
  }

  const tracks = [];

  for (const kind of ["video", "audio"]) {
    const count =
      kind === "video"
        ? await active.getVideoTrackCount()
        : await active.getAudioTrackCount();

    for (let i = 0; i < count; i++) {
      const track =
        kind === "video"
          ? await active.getVideoTrack(i)
          : await active.getAudioTrack(i);

      const items = [];

      const trackItems =
        await track.getTrackItems(1, false);

      for (const item of trackItems) {
        const projectItem =
          ppro.ClipProjectItem.cast(
            await item.getProjectItem()
          );

        if (!projectItem) {
          throw new Error(
            "Unsupported nested or graphic item in review snapshot."
          );
        }

        items.push({
          path:
            await projectItem.getMediaFilePath(),

          start:
            (await item.getStartTime()).seconds,

          end:
            (await item.getEndTime()).seconds,

          in:
            (await item.getInPoint()).seconds,

          out:
            (await item.getOutPoint()).seconds,

          speed:
            await item.getSpeed(),

          disabled:
            await item.isDisabled()
        });
      }

      items.sort(
        (a, b) =>
          a.start - b.start ||
          a.path.localeCompare(b.path)
      );

      tracks.push({
        kind,

        index: i,

        muted:
          await track.isMuted(),

        items,

        transitions:
          (await track.getTrackItems(2, false)).length
      });
    }
  }

  const size =
    await active.getFrameSize();

  return JSON.stringify({
    sequence_id:
      String(active.guid),

    name:
      active.name,

    width:
      size.width,

    height:
      size.height,

    duration:
      (await active.getEndTime()).seconds,

    caption_tracks:
      await active.getCaptionTrackCount(),

    tracks
  });
}

// --------------------------------------------------
// EXPORT PRESET SELECTION
// --------------------------------------------------

async function choosePreset() {
  const entry =
    await uxp.storage.localFileSystem.getFileForOpening({
      types: ["epr"]
    });

  if (!entry) return;

  preset = entry.nativePath;

  setText("presetLabel", preset);

  invalidate();

  status("Export preset selected.");
}

// --------------------------------------------------
// REVIEW BEFORE EXPORT
// --------------------------------------------------

async function review() {
  invalidate();

  if (!job || !sequence || !preset) {
    throw new Error(
      "Build a sequence and choose an export preset first."
    );
  }

  status("Checking timeline and export settings...");

  const currentSnapshot =
    await snapshot();

  const body = {
    snapshot: currentSnapshot,
    preset
  };

  const extension =
    await ppro.EncoderManager.getExportFileExtension(
      sequence,
      preset
    );

  if (
    String(extension)
      .replace(/^\./, "")
      .toLowerCase() !== "mp4"
  ) {
    throw new Error(
      "Choose an H.264 preset that exports MP4."
    );
  }

  await api(
    "/api/jobs/" +
    encodeURIComponent(job) +
    "/review",
    body
  );

  reviewed = body;

  status(
    "Review ready. Play the complete timeline and check the approval box when satisfied."
  );

  output({
    job,
    review: "Ready",
    exportFormat: "MP4",
    approvalRequired: true
  });
}

// --------------------------------------------------
// USER-APPROVED EXPORT
// --------------------------------------------------

async function exportNow() {
  if (!reviewed) {
    throw new Error(
      "Complete the review process first."
    );
  }

  if (!$("confirm").checked) {
    throw new Error(
      "Explicit user confirmation is required before export."
    );
  }

  const currentSnapshot =
    await snapshot();

  if (
    currentSnapshot !== reviewed.snapshot ||
    preset !== reviewed.preset
  ) {
    invalidate();

    throw new Error(
      "Timeline or export preset changed. Review again."
    );
  }

  const body = {
    snapshot: currentSnapshot,
    preset
  };

  // Record explicit approval on the backend.
  await api(
    "/api/jobs/" +
    encodeURIComponent(job) +
    "/approve",
    {
      ...body,
      confirmed: true
    }
  );

  // Recheck after approval.
  if (await snapshot() !== currentSnapshot) {
    invalidate();

    throw new Error(
      "Timeline changed after approval. Review again."
    );
  }

  // Request one-time export authorization.
  const authorization = await api(
    "/api/jobs/" +
    encodeURIComponent(job) +
    "/authorize-export",
    body
  );

  if (!authorization || !authorization.output) {
    throw new Error(
      "Backend did not provide an export destination."
    );
  }

  // Lock editing controls during export.
  exporting = true;

  invalidate();

  buttons();

  try {
    if (await snapshot() !== currentSnapshot) {
      throw new Error(
        "Timeline changed before export."
      );
    }

    status(
      "Exporting through Premiere. Do not edit the timeline during export."
    );

    // The user has explicitly approved this export.
    const accepted =
      await ppro.EncoderManager
        .getManager()
        .exportSequence(
          sequence,
          ppro.Constants.ExportType.IMMEDIATELY,
          authorization.output,
          preset,
          true
        );

    if (!accepted) {
      throw new Error(
        "Premiere did not accept the export request."
      );
    }

    status(
      "Export requested. Wait for Premiere to finish, then click Verify completed export."
    );

    output({
      status: "Export requested",
      destination: authorization.output,
      job,
      nextStep: "Verify completed export"
    });

  } catch (error) {
    try {
      await api(
        "/api/jobs/" +
        encodeURIComponent(job) +
        "/export-failed",
        {}
      );
    } catch (_) {}

    exporting = false;

    throw error;
  }
}

// --------------------------------------------------
// EXPORT VERIFICATION
// --------------------------------------------------

async function verify() {
  if (!job) {
    throw new Error(
      "No active editing job."
    );
  }

  status("Verifying exported video...");

  const data = await api(
    "/api/jobs/" +
    encodeURIComponent(job) +
    "/verify-export",
    {}
  );

  status(
    data.progress ||
    data.state ||
    "Verification response received."
  );

  output({
    state: data.state,

    output: data.output,

    qc: data.qc,

    error: data.verification_error
  });

  if (data.state === "COMPLETED") {
    exporting = false;

    status(
      "Export completed and backend verification passed."
    );
  } else if (data.state === "FAILED") {
    exporting = false;

    status(
      "Export verification failed. Check the QC report."
    );
  }

  buttons();
}

// --------------------------------------------------
// CONNECT TO BACKEND
// --------------------------------------------------

$("connect").addEventListener(
  "click",
  () => action(async () => {
    status("Testing backend connection...");

    output("");

    const health =
      await api("/api/health");

    output(health);

    status(
      health.status === "online"
        ? "Connected to EDITOR AI backend."
        : "Backend responded, but status is not online."
    );
  })
);

// --------------------------------------------------
// BUILD
// --------------------------------------------------

$("build").addEventListener(
  "click",
  () => action(build)
);

// --------------------------------------------------
// SELECT PRESET
// --------------------------------------------------

$("preset").addEventListener(
  "click",
  () => action(choosePreset)
);

// --------------------------------------------------
// REVIEW
// --------------------------------------------------

$("review").addEventListener(
  "click",
  () => action(review)
);

// --------------------------------------------------
// APPROVAL CHECKBOX
// --------------------------------------------------

$("confirm").addEventListener(
  "change",
  buttons
);

// --------------------------------------------------
// EXPORT
// --------------------------------------------------

$("export").addEventListener(
  "click",
  () => action(exportNow)
);

// --------------------------------------------------
// REJECT REVIEW
// --------------------------------------------------

$("reject").addEventListener(
  "click",
  () => action(async () => {
    if (!job) {
      throw new Error("No active job to reject.");
    }

    await api(
      "/api/jobs/" +
      encodeURIComponent(job) +
      "/reject",
      {}
    );

    invalidate();

    status(
      "Review rejected. Build another sequence or review again."
    );
  })
);

// --------------------------------------------------
// VERIFY EXPORT
// --------------------------------------------------

$("verify").addEventListener(
  "click",
  () => action(verify)
);

// --------------------------------------------------
// MARK EXPORT FAILED
// --------------------------------------------------

$("failed").addEventListener(
  "click",
  () => action(async () => {
    if (!job) {
      throw new Error("No active job.");
    }

    await api(
      "/api/jobs/" +
      encodeURIComponent(job) +
      "/export-failed",
      {}
    );

    exporting = false;

    invalidate();

    status(
      "Export marked as failed. Review before retrying."
    );
  })
);

// --------------------------------------------------
// AUTO-CONNECT
// --------------------------------------------------

async function autoConnect() {
  const tokenEl = $("token");
  if (!tokenEl) return;

  status("Connecting to backend...");

  // Try to fetch token from backend for auto-connection
  const tryConnect = async () => {
    try {
      const response = await fetch(API + "/api/token", { method: "GET" });
      if (response.ok) {
        const data = await response.json();
        if (data.token) {
          tokenEl.value = data.token;
          status("Retrieving system status...");

          const health = await api("/api/health");
          output(health);

          status(
            health.status === "online"
              ? "Connected to EDITOR AI."
              : "Backend ready, but service status is " + health.status
          );
          connected = true;
          setText("host", "127.0.0.1:8765 · auto-connect");
          setText("backend-info", "127.0.0.1:8765 · auto-connect");
          setText("job-state", "Connected — ready for media");
          buttons();
          const jobStateBadge = $("job-status-badge");
          if (jobStateBadge) jobStateBadge.textContent = "Connected";
          return true;
        }
      }
    } catch (error) {
      // Quietly ignore network errors during auto-connect
    }
    return false;
  };

  // Initial attempt
  if (await tryConnect()) return;

  // Small delay and one retry in case backend is still starting
  await new Promise(r => setTimeout(r, 2000));
  if (await tryConnect()) return;

  status("Backend not found. Run scripts/start.ps1.");
  setText("host", "127.0.0.1:8765 · Disconnected");
  setText("backend-info", "Disconnected — Run scripts/start.ps1");
  setText("job-state", "No connection");
  const jobStateBadge = $("job-status-badge");
  if (jobStateBadge) jobStateBadge.textContent = "Disconnected";
}

// --------------------------------------------------
// INITIALIZE
// --------------------------------------------------

buttons();

autoConnect();
