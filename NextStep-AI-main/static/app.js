/* NextStep frontend logic (v2)
   - onboarding: user enters name + state + county (or uses demo persona)
   - geography scoping: CA live; other states honestly refused.
     LA County live; other CA counties softened.
   - two checklists: California statewide + Los Angeles County specific
   - reversible checkboxes on both lists
   - device-side persistence (localStorage); no account, no server storage
*/

let CONFIG = null;
let KB = {};
let CA_ORDER = [];
let LA_ORDER = [];
let ALL_STATES = {};
let CA_COUNTIES = [];
let SUPPORTED_STATES = {};
let SUPPORTED_COUNTIES = [];

/* ---- persisted state ---- */
const STORE_KEY = "nextstep_progress_v2";
const STORAGE_VERSION = 9;
const MAX_PREVIEW_BYTES = 2 * 1024 * 1024;
let hiddenDocs = {};
let state = {
  profile: null,            // {name, stateCode, county} or null -> show onboarding
  seen: {}, have: {}, steps: [], uploads: [], storageVersion: STORAGE_VERSION,
};

function freshState(profile) {
  hiddenDocs = {};
  return { profile: profile || null, seen: {}, have: {}, steps: [], uploads: [], storageVersion: STORAGE_VERSION };
}

function profileKey(profile) {
  if (!profile) return "";
  return [profile.name || "", profile.stateCode || "", profile.county || "", profile.demo ? "demo" : ""].join("|");
}

function load() {
  let saved = null;
  try { const raw = localStorage.getItem(STORE_KEY); if (raw) saved = JSON.parse(raw); } catch (e) {}
  if (saved && saved.storageVersion !== STORAGE_VERSION) {
    state = freshState(saved.profile || null);
    save();
    return;
  }
  if (saved) state = saved;
  state = {
    profile: state.profile || null,
    seen: state.seen || {},
    have: state.have || {},
    steps: Array.isArray(state.steps) ? state.steps : [],
    uploads: Array.isArray(state.uploads) ? state.uploads : [],
    storageVersion: STORAGE_VERSION,
  };
  hiddenDocs = {};
}
function save() { try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) {} }

function clearDocumentSession() {
  activeId = null;
  window._lastDeadline = null;
  window._lastResult = null;
  const fileInput = document.getElementById("fileInput");
  if (fileInput) fileInput.value = "";
  const pasteArea = document.getElementById("pasteArea");
  if (pasteArea) pasteArea.value = "";
}

function resetAll() {
  if (!confirm("Clear your saved profile, checklist, uploaded-result view, and steps from this device?")) return;
  try {
    Object.keys(localStorage)
      .filter((key) => key.startsWith("nextstep_"))
      .forEach((key) => localStorage.removeItem(key));
  } catch (e) {}
  state = freshState(null);
  clearDocumentSession();
  ["pasteModal", "resourcesModal", "faqModal"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.remove("show");
  });
  document.getElementById("rightCol").innerHTML = emptyHTML;
  renderUploads(); renderDocs(); renderSteps();
  toast("Cleared from this device.");
  startOnboarding();
}

const emptyHTML = document.getElementById("emptyState").outerHTML;

/* ---- boot ---- */
async function boot() {
  load();
  try {
    const r = await fetch("/api/config");
    CONFIG = await r.json();
    KB = CONFIG.kb;
    CA_ORDER = CONFIG.ca_bundle_order;
    LA_ORDER = CONFIG.la_bundle_order;
    ALL_STATES = CONFIG.all_states;
    CA_COUNTIES = CONFIG.ca_counties;
    SUPPORTED_STATES = CONFIG.supported_states;
    SUPPORTED_COUNTIES = CONFIG.supported_counties;
    const badge = document.getElementById("modeBadge");
    if (CONFIG.demo_mode) { badge.className = "mode-badge mode-demo"; badge.textContent = "demo mode — no AI key"; }
    else { badge.className = "mode-badge mode-live"; badge.textContent = "live AI · " + CONFIG.model; }
  } catch (e) {
    document.getElementById("modeBadge").textContent = "backend offline";
  }

  if (!state.profile) startOnboarding();
  else applyProfile();
}

/* ---- onboarding ---- */
function startOnboarding() {
  const stateSel = document.getElementById("obState");
  stateSel.innerHTML = "";
  Object.keys(ALL_STATES).sort((a, b) => ALL_STATES[a].localeCompare(ALL_STATES[b]))
    .forEach((code) => {
      const o = document.createElement("option");
      o.value = code; o.textContent = ALL_STATES[code];
      if (code === "CA") o.textContent += " — fully supported";
      stateSel.appendChild(o);
    });
  stateSel.value = "CA";
  stateSel.onchange = onObStateChange;
  onObStateChange();
  if (state.profile) {
    document.getElementById("obName").value = state.profile.name || "";
    stateSel.value = state.profile.stateCode || "CA";
    onObStateChange();
    if (state.profile.county) document.getElementById("obCounty").value = state.profile.county;
  }
  document.getElementById("onboard").classList.add("show");
}

function onObStateChange() {
  const code = document.getElementById("obState").value;
  const wrap = document.getElementById("obCountyWrap");
  if (code === "CA") {
    const c = document.getElementById("obCounty");
    c.innerHTML = "";
    CA_COUNTIES.forEach((name) => {
      const o = document.createElement("option");
      o.value = name; o.textContent = name;
      if (!SUPPORTED_COUNTIES.includes(name) && name !== "Other county") o.textContent += " — statewide info only";
      c.appendChild(o);
    });
    c.value = "Los Angeles";
    wrap.style.display = "block";
  } else {
    wrap.style.display = "none";
  }
}

function finishOnboarding() {
  const name = document.getElementById("obName").value.trim() || "there";
  const stateCode = document.getElementById("obState").value;
  const county = stateCode === "CA" ? document.getElementById("obCounty").value : null;
  const nextProfile = { name, stateCode, county };
  if (profileKey(state.profile) === profileKey(nextProfile)) {
    state.profile = nextProfile;
  } else {
    state = freshState(nextProfile);
    clearDocumentSession();
  }
  save();
  document.getElementById("onboard").classList.remove("show");
  applyProfile();
}

function useDemoPersona() {
  const nextProfile = { name: "Maya", stateCode: "CA", county: "Los Angeles", demo: true };
  if (profileKey(state.profile) === profileKey(nextProfile)) {
    state.profile = nextProfile;
  } else {
    state = freshState(nextProfile);
    clearDocumentSession();
  }
  save();
  document.getElementById("onboard").classList.remove("show");
  applyProfile();
}

/* ---- apply the chosen profile: set header, decide what to show ---- */
function applyProfile() {
  const p = state.profile;
  const stName = ALL_STATES[p.stateCode] || p.stateCode;
  // header location badge
  document.getElementById("locBadge").textContent =
    stName + (p.county ? " · " + p.county : "");
  // persona strip
  const nameEl = document.getElementById("personaName");
  const locEl = document.getElementById("personaLoc");
  const tailEl = document.getElementById("personaTail");
  nameEl.textContent = p.demo ? "Maya, 18" : p.name;
  locEl.textContent = (p.county ? p.county + " County, " : "") + p.stateCode;
  tailEl.textContent = p.demo
    ? "— she just got a stack of paperwork and isn't sure what any of it means."
    : "— aging out, sorting through the paperwork.";

  // STATE not supported -> honest refusal, hide the tool
  if (!SUPPORTED_STATES[p.stateCode]) {
    showStateRefusal(stName);
    return;
  }
  // CA supported -> show tool. County may be softened.
  document.getElementById("leftCol").style.opacity = 1;
  document.getElementById("leftCol").style.pointerEvents = "auto";
  activeId = null;
  renderUploads();
  renderDocs();
  renderSteps();
  document.getElementById("rightCol").innerHTML = emptyHTML;
  // if county not LA, show a soft note in the panel
  if (p.county && !SUPPORTED_COUNTIES.includes(p.county)) {
    showCountySoftNote(p.county);
  }
}

function showStateRefusal(stName) {
  document.getElementById("leftCol").style.opacity = 0.35;
  document.getElementById("leftCol").style.pointerEvents = "none";
  document.getElementById("rightCol").innerHTML =
    '<div class="notbuilt"><h2>We haven\'t verified ' + stName + " yet</h2>" +
    "<p>NextStep fully supports <strong>California</strong> right now. Every state's foster-care exit rules are different, " +
    "and we curate each one by hand from official government sources.</p>" +
    "<p>We don't auto-generate guidance for states we haven't verified — guessing across 50 different legal systems is " +
    "exactly how a tool like this could give a vulnerable young person wrong information. When " + stName +
    " is curated and checked, it will appear here.</p>" +
    '<p style="margin-top:14px;"><span class="reset-link" onclick="startOnboarding()">← Choose a different location</span></p></div>';
}

function showCountySoftNote(county) {
  document.getElementById("rightCol").innerHTML =
    '<div class="doc-card"><div class="block" style="background:var(--warn-soft);border-color:#ecd8c2;">' +
    '<div class="bhead" style="color:var(--warn-ink);">A note about ' + county + " County</div>" +
    '<p class="plain" style="font-size:15px;color:var(--warn-ink);">We\'ve built source-linked <strong>Los Angeles County</strong> guidance ' +
    "so far. You'll still get accurate <strong>California statewide</strong> information here — but the LA-County-specific forms " +
    "and offices may differ in " + county + " County. Confirm local details with your county agency.</p></div>" +
    "<p style=\"font-family:'Inter',sans-serif;font-size:13px;color:var(--ink-faint);margin-top:14px;\">" +
    "Upload a document to begin — statewide guidance applies to you.</p></div>";
}

/* ---- which docs to show: always CA; LA only if county is LA ---- */
function showLA() {
  return state.profile && state.profile.county && SUPPORTED_COUNTIES.includes(state.profile.county);
}

function renderDocs() {
  // California statewide list
  const list = document.getElementById("docList");
  list.innerHTML = "";
  let have = 0, total = 0;
  CA_ORDER.forEach((id) => {
    if (hiddenDocs[id]) return;
    total++;
    if (renderItem(list, id)) have++;
  });

  // LA County list (only if LA)
  const laSection = document.getElementById("laSection");
  if (showLA()) {
    laSection.style.display = "block";
    const laList = document.getElementById("laDocList");
    laList.innerHTML = "";
    LA_ORDER.forEach((id) => {
      if (hiddenDocs[id]) return;
      total++;
      if (renderItem(laList, id)) have++;
    });
  } else {
    laSection.style.display = "none";
  }
  document.getElementById("docCount").textContent = have + " / " + total;
}

function renderUploads() {
  const list = document.getElementById("uploadList");
  const count = document.getElementById("uploadCount");
  const empty = document.getElementById("uploadEmpty");
  const deleteAllBtn = document.getElementById("deleteAllUploadsBtn");
  if (!list || !count || !empty) return;
  list.innerHTML = "";
  const uploads = state.uploads || [];
  count.textContent = String(uploads.length);
  empty.style.display = uploads.length ? "none" : "block";
  if (deleteAllBtn) deleteAllBtn.style.display = uploads.length ? "inline" : "none";
  uploads.forEach((doc) => {
    const el = document.createElement("div");
    el.className = "item" + (activeId === doc.upload_id ? " active" : "");
    const matchedText = doc.matched ? (doc.name || "Matched document") : "Unmatched document";
    el.innerHTML =
      '<div class="box">↗</div>' +
      '<div style="min-width:0;flex:1;"><div class="lbl">' + escapeHTML(doc.file_name || "Uploaded document") + '</div>' +
      '<div class="meta">' + escapeHTML(matchedText) + " · " + escapeHTML(doc.added_at || "") + "</div></div>" +
      '<button class="doc-delete" type="button" title="Delete this uploaded document">Delete</button>';
    el.onclick = () => openUploaded(doc.upload_id);
    el.querySelector("button").onclick = (ev) => {
      ev.stopPropagation();
      deleteUploaded(doc.upload_id);
    };
    list.appendChild(el);
  });
}

function renderItem(container, id) {
  const d = KB[id]; if (!d) return false;
  const isHave = !!state.have[id];
  const isSeen = !!state.seen[id];
  const el = document.createElement("div");
  el.className = "item" + (isHave ? " done" : "") + (activeId === id ? " active" : "");
  el.onclick = () => openKnown(id);
  const requirement = d.requirement || "Optional";
  const reqClass = requirement === "Mandatory"
    ? "req-mandatory"
    : requirement === "Action-based"
      ? "req-action"
      : "req-optional";
  const reqTag = '<span class="req-tag ' + reqClass + '">' + requirement + "</span>";
  let tag = "";
  if (!isHave && !isSeen && d.is_owed) tag = '<span class="miss-tag">you\'re owed this</span>';
  else if (isSeen && !isHave) tag = '<span class="seen-tag">✓ reviewed</span>';
  el.innerHTML =
    '<div class="box" title="' + (isHave ? "click to uncheck" : "") + '">' + (isHave ? "✓" : "") + "</div>" +
    '<div><div class="lbl">' + d.name + '</div><div class="req-row">' + reqTag + tag + "</div></div>";
  container.appendChild(el);
  return isHave;
}

function renderSteps() {
  const list = document.getElementById("stepList");
  list.innerHTML = "";
  document.getElementById("stepEmpty").style.display = state.steps.length ? "none" : "block";
  let done = 0;
  state.steps.forEach((s, i) => {
    if (s.done) done++;
    const el = document.createElement("div");
    el.className = "item" + (s.done ? " done" : "");
    el.onclick = () => { state.steps[i].done = !state.steps[i].done; save(); renderSteps(); };
    el.innerHTML =
      '<div class="box">' + (s.done ? "✓" : "") + "</div>" +
      '<div><div class="lbl">' + s.label + "</div>" +
      (s.date ? '<div class="due ' + (s.soon ? "soon" : "ok") + '">' + (s.soon ? "⚠ " : "") + "due " + s.date + "</div>" : "") +
      "</div>";
    list.appendChild(el);
  });
  document.getElementById("stepCount").textContent = done + " done";
}

function addStep(label, date, soon) {
  if (state.steps.some((s) => s.label === label)) return;
  state.steps.push({ label, date, soon, done: false });
  save(); renderSteps();
}

function escapeHTML(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function todayLabel() {
  return new Date().toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function readFilePreview(file) {
  return new Promise((resolve) => {
    if (!file || file.size > MAX_PREVIEW_BYTES) {
      resolve({
        preview_kind: "unavailable",
        preview_note: file && file.size > MAX_PREVIEW_BYTES
          ? "Preview not saved because this file is larger than 2 MB."
          : "No file preview is available.",
      });
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const type = file.type || "";
      resolve({
        preview_kind: type.includes("pdf") ? "pdf" : type.startsWith("image/") ? "image" : "file",
        preview_url: reader.result,
        preview_type: type,
      });
    };
    reader.onerror = () => resolve({ preview_kind: "unavailable", preview_note: "Preview could not be saved." });
    reader.readAsDataURL(file);
  });
}

function saveUploadedResult(result, meta) {
  const upload = {
    upload_id: "upload_" + Date.now() + "_" + Math.random().toString(16).slice(2),
    file_name: (meta && meta.fileName) || "Pasted document",
    added_at: todayLabel(),
    matched: !!result.matched,
    document_id: result.document_id || null,
    name: result.name || "Unmatched document",
    preview_kind: meta && meta.preview_kind,
    preview_url: meta && meta.preview_url,
    preview_type: meta && meta.preview_type,
    preview_text: meta && meta.preview_text,
    preview_note: meta && meta.preview_note,
    result,
  };
  state.uploads = [upload].concat(state.uploads || []).slice(0, 12);
  save();
  renderUploads();
  return upload.upload_id;
}

function openUploaded(uploadId) {
  const doc = (state.uploads || []).find((item) => item.upload_id === uploadId);
  if (!doc) return;
  activeId = uploadId;
  renderUploads();
  renderDocs();
  if (doc.matched) paintResult(doc.result, true, uploadId);
  else paintUnmatched(doc.result, uploadId);
}

function previewHTML(uploadedDoc) {
  if (!uploadedDoc) return "";
  let body = "";
  if (uploadedDoc.preview_kind === "pdf" && uploadedDoc.preview_url) {
    body = '<iframe class="file-preview-frame" src="' + escapeHTML(uploadedDoc.preview_url) + '" title="Uploaded PDF preview"></iframe>';
  } else if (uploadedDoc.preview_kind === "image" && uploadedDoc.preview_url) {
    body = '<img class="file-preview-image" src="' + escapeHTML(uploadedDoc.preview_url) + '" alt="Uploaded document preview" />';
  } else if (uploadedDoc.preview_kind === "text" && uploadedDoc.preview_text) {
    body = '<pre class="file-preview-text">' + escapeHTML(uploadedDoc.preview_text) + "</pre>";
  } else {
    body = '<p class="plain" style="font-size:14.5px;color:var(--ink-soft);">' +
      escapeHTML(uploadedDoc.preview_note || "Preview is not available for this upload.") + "</p>";
  }
  return '<div class="block"><div class="bhead">File preview</div>' + body + "</div>";
}

function removeDocProgress(documentId) {
  if (!documentId) return;
  delete state.seen[documentId];
  delete state.have[documentId];
  const name = KB[documentId] && KB[documentId].name;
  state.steps = (state.steps || []).filter((step) => {
    const label = step.label || "";
    return !(label.includes(documentId) || (name && label.includes(name)));
  });
}

function deleteUploaded(uploadId) {
  const doc = (state.uploads || []).find((item) => item.upload_id === uploadId);
  if (!doc) return;
  if (!confirm("Delete this uploaded document analysis from this device?")) return;
  state.uploads = (state.uploads || []).filter((item) => item.upload_id !== uploadId);
  removeDocProgress(doc.document_id);
  if (activeId === uploadId || activeId === doc.document_id) {
    clearDocumentSession();
    document.getElementById("rightCol").innerHTML = emptyHTML;
  }
  save();
  renderUploads(); renderDocs(); renderSteps();
  toast("Deleted from this device.");
}

function deleteAllUploads() {
  if (!(state.uploads || []).length) return;
  if (!confirm("Delete all uploaded document analyses from this device?")) return;
  (state.uploads || []).forEach((doc) => removeDocProgress(doc.document_id));
  state.uploads = [];
  clearDocumentSession();
  document.getElementById("rightCol").innerHTML = emptyHTML;
  save();
  renderUploads(); renderDocs(); renderSteps();
  toast("All uploaded documents deleted.");
}

function deleteCurrentDoc(uploadId, documentId) {
  if (uploadId) {
    deleteUploaded(uploadId);
    return;
  }
  if (!confirm("Hide this default document until the page refreshes?")) return;
  removeDocProgress(documentId);
  if (documentId) hiddenDocs[documentId] = true;
  if (activeId === documentId) {
    clearDocumentSession();
    document.getElementById("rightCol").innerHTML = emptyHTML;
  }
  save();
  renderUploads(); renderDocs(); renderSteps();
  toast("Hidden until refresh.");
}

/* ---- open a known doc from the checklist ---- */
let activeId = null;
function openKnown(id) {
  const d = KB[id];
  const result = {
    matched: true, document_id: id, confidence: "high",
    name: d.name, formal: d.formal, scope: d.scope, plain: d.plain, unlocks: d.unlocks,
    is_owed: d.is_owed,
    requirement: d.requirement || "Optional",
    requirement_note: d.requirement_note || "This may be useful depending on your situation.",
    request_script: d.request_script,
    deadline: null,
    source_label: d.source_label, source_url: d.source_url,
    verified_as_of: d.verified_as_of, verified: d.verified,
    audit_status: d.audit_status,
    source_checked_as_of: d.source_checked_as_of,
    audit_note: d.audit_note,
  };
  activeId = id;
  state.seen[id] = true; save();
  renderDocs();
  paintResult(result, false);
}

/* ---- send a document to the backend ---- */
async function analyze(formData, meta) {
  const right = document.getElementById("rightCol");
  right.innerHTML =
    '<div class="proc"><div class="spin"></div><div>Reading your document…' +
    '<div class="proc-steps">identifying the form · extracting your deadline · matching California rules</div></div></div>';
  try {
    const r = await fetch("/api/analyze", { method: "POST", body: formData });
    const result = await r.json();
    const uploadId = saveUploadedResult(result, meta || {});
    activeId = uploadId;
    renderUploads();
    renderDocs();
    if (!result.matched) { paintUnmatched(result, uploadId); return; }
    paintResult(result, true, uploadId);
  } catch (e) {
    right.innerHTML = '<div class="doc-card"><div class="block"><p class="plain">Something went wrong reaching the reader. Make sure the backend is running, then try again.</p></div></div>';
  }
}

function onFile(ev) {
  const f = ev.target.files[0]; if (!f) return;
  const fd = new FormData(); fd.append("file", f);
  readFilePreview(f).then((preview) => analyze(fd, { fileName: f.name, ...preview }));
  ev.target.value = "";
}

const dz = document.getElementById("dropZone");
["dragenter", "dragover"].forEach((e) => dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.add("drag"); }));
["dragleave", "drop"].forEach((e) => dz.addEventListener(e, (ev) => { ev.preventDefault(); dz.classList.remove("drag"); }));
dz.addEventListener("drop", (ev) => {
  const f = ev.dataTransfer.files[0]; if (!f) return;
  const fd = new FormData(); fd.append("file", f);
  readFilePreview(f).then((preview) => analyze(fd, { fileName: f.name, ...preview }));
});

/* ---- render a matched result ---- */
function paintResult(d, fromUpload, uploadId) {
  const right = document.getElementById("rightCol");
  const uploadedDoc = uploadId ? (state.uploads || []).find((item) => item.upload_id === uploadId) : null;
  window._lastResult = {
    document_id: d.document_id,
    name: d.name,
    formal: d.formal,
    requirement: d.requirement,
    plain: d.plain,
    unlocks: d.unlocks,
    deadline: d.deadline,
    source_label: d.source_label,
  };
  const scopeTag = d.scope === "LA" ? "Los Angeles County" : "California";
  let html = '<div class="doc-card">';
  html += '<div class="eyebrow"><span>●</span> Document identified · ' + scopeTag;
  if (fromUpload && d.confidence) html += '<span class="conf">read by AI · ' + d.confidence + " confidence</span>";
  html += "</div>";
  html += '<h2 class="doc-title">' + d.name + "</h2>";
  html += '<p class="doc-formal">' + d.formal + "</p>";
  if (uploadedDoc) {
    html += '<div class="block"><div class="bhead">Uploaded file</div>' +
      '<p class="plain" style="font-size:14.5px;">' + escapeHTML(uploadedDoc.file_name) +
      ' <span style="color:var(--ink-faint);font-family:\'Inter\',sans-serif;font-size:12px;">saved locally for preview</span></p></div>';
    html += previewHTML(uploadedDoc);
  }

  html += '<div class="block"><div class="bhead">What this actually is</div><p class="plain">' + d.plain + "</p></div>";
  html += '<div class="block"><div class="bhead">Is this required?</div>' +
    '<p class="plain"><strong>' + (d.requirement || "Optional") + '.</strong> ' +
    (d.requirement_note || "This may be useful depending on your situation.") +
    "</p></div>";

  if (d.deadline) {
    const vn = d.deadline.verify_note.replace("Double-check this date against your original document. ", "");
    html += '<div class="block deadline-block"><div class="bhead">Your deadline</div>' +
      '<div class="deadline-row"><div class="deadline-date">' + d.deadline.date + "</div>" +
      '<div class="deadline-what">' + d.deadline.action + "</div></div>" +
      '<div class="verify"><span>⚠</span><span><strong>Double-check this date against your original document.</strong> ' + vn + "</span></div></div>";
  }

  if (d.unlocks) html += '<div class="block unlock-block"><div class="bhead">What this unlocks</div><p class="plain">' + d.unlocks + "</p></div>";

  html += '<div class="block"><div class="bhead">Recommended next steps</div>' +
    '<div class="mini-flow">' +
    '<div class="mini-step"><strong>1. Confirm</strong><span>Compare the name, date, and deadline with the original document.</span></div>' +
    '<div class="mini-step"><strong>2. Ask</strong><span>Use the script or source link to check details with a trusted adult or agency.</span></div>' +
    '<div class="mini-step"><strong>3. Track</strong><span>Mark this document done or add the deadline to your next steps list.</span></div>' +
    "</div></div>";

  html += '<div class="block deadline-block"><div class="bhead">Risk check</div>' +
    '<p class="plain" style="font-size:14.5px;color:var(--warn-ink);">' +
    'NextStep does not decide whether a document is safe, unsafe, real, fake, or a scam. If this document asks for money, passwords, your Social Security number, or urgent action, pause and confirm it with your caseworker, ILP coordinator, school counselor, or the official agency website before you act.' +
    "</p></div>";

  if (d.is_owed && d.request_script) {
    html += '<div class="block script-block"><div class="bhead">You\'re owed this — here\'s how to ask</div>' +
      '<p class="plain" style="font-size:14.5px;margin-bottom:12px;">Under California\'s AB 12, your social worker is legally required to provide this. ' +
      "NextStep doesn't decide whether you qualify — it gives you the words to ask the person who must provide it:</p>" +
      '<blockquote class="script-quote" id="scriptText">“' + d.request_script + '”</blockquote>' +
      '<button class="copy-btn" onclick="copyScript()">⧉ Copy message</button></div>';
  }

  let verificationText = "Needs source check · team review pending";
  if (d.verified === "human") {
    verificationText = "✓ team verified as of " + d.verified_as_of;
  } else if (d.audit_status === "source_checked" && d.source_checked_as_of) {
    verificationText = "Source checked " + d.source_checked_as_of + " · team review pending";
  }
  html += '<div class="source-row">' +
    '<span class="stamp">' + verificationText + "</span>" +
    '<span>Source: <a href="' + d.source_url + '" target="_blank" rel="noopener">' + d.source_label + "</a></span>" +
    (d.audit_note ? '<span title="' + d.audit_note + '">Audit note</span>' : "") +
    "</div>";

  html += '<div class="actions-bar">';
  if (!state.have[d.document_id]) {
    html += '<button class="act primary" onclick="markHave(\'' + d.document_id + '\')">✓ I have this / I\'ve done this</button>';
  } else {
    html += '<button class="act" onclick="unmarkHave(\'' + d.document_id + '\')">↺ Undo — I don\'t have this</button>';
  }
  if (d.deadline) html += '<button class="act" onclick="saveDeadlineFromResult()">+ Add deadline to my steps</button>';
  html += '<button class="act danger" onclick="deleteCurrentDoc(' + (uploadId ? "'" + uploadId + "'" : "null") + ", '" + d.document_id + "'" + ')">' + (uploadId ? "Delete this document" : "Hide this document") + "</button>";
  html += "</div></div>";
  right.innerHTML = html;

  window._lastDeadline = d.deadline ? { id: d.document_id, name: d.name, ...d.deadline } : null;
}

function deadlineLabel(id, name) {
  return "Act on: " + name;
}

function saveDeadlineFromResult() {
  const dl = window._lastDeadline; if (!dl) return;
  addStep(deadlineLabel(dl.id, dl.name), dl.date.replace(", 2026", ""), true);
  toast("Added to your next steps.");
}

function markHave(id) {
  state.have[id] = true; state.seen[id] = true; save();
  renderDocs(); openKnown(id); toast("Checked off — you can undo anytime.");
}
function unmarkHave(id) {
  delete state.have[id]; save();
  renderDocs(); openKnown(id); toast("Undone.");
}

function copyScript() {
  const t = document.getElementById("scriptText").textContent.replace(/[“”]/g, "");
  if (navigator.clipboard) navigator.clipboard.writeText(t);
  toast("Message copied — paste it to your caseworker.");
}

function paintUnmatched(result, uploadId) {
  const uploadedDoc = uploadId ? (state.uploads || []).find((item) => item.upload_id === uploadId) : null;
  document.getElementById("rightCol").innerHTML =
    '<div class="doc-card"><div class="eyebrow"><span>●</span> Couldn\'t match this one</div>' +
    '<h2 class="doc-title">Not sure what this is</h2>' +
    (uploadedDoc ? '<p class="doc-formal">Uploaded file: ' + escapeHTML(uploadedDoc.file_name) + " · saved locally for preview</p>" : "") +
    (uploadedDoc ? previewHTML(uploadedDoc) : "") +
    (result.demo_note ? '<p class="doc-formal">' + result.demo_note + "</p>" : "") +
    '<div class="block"><p class="plain">' + (result.message || "NextStep couldn't confidently identify this document.") + "</p></div>" +
    '<div class="block script-block"><div class="bhead">Safer next step</div>' +
    '<p class="plain" style="font-size:14.5px;">Bring this document to your social worker or an Independent Living Program coordinator ' +
    "and ask them to explain it. NextStep won't invent an answer it isn't sure about.</p></div>" +
    '<div class="actions-bar"><button class="act danger" onclick="deleteCurrentDoc(' + (uploadId ? "'" + uploadId + "'" : "null") + ', null)">Delete this document</button></div></div>';
}

/* ---- paste modal ---- */
const SAMPLES = {
  ward: "CALIFORNIA DEPARTMENT OF SOCIAL SERVICES\nVERIFICATION OF FOSTER CARE STATUS\nThis letter verifies that the named youth was a dependent/ward of the juvenile court and in foster care placement for the dates indicated. This verification may be used to establish eligibility for postsecondary tuition assistance and housing programs for former foster youth.",
};
function openPaste() { document.getElementById("pasteModal").classList.add("show"); }
function closePaste() { document.getElementById("pasteModal").classList.remove("show"); }
function loadSample(k) { document.getElementById("pasteArea").value = SAMPLES[k]; }
function submitPaste() {
  const txt = document.getElementById("pasteArea").value.trim(); if (!txt) return;
  closePaste(); document.getElementById("pasteArea").value = "";
  const fd = new FormData(); fd.append("text", txt);
  analyze(fd, { fileName: "Pasted document", preview_kind: "text", preview_text: txt });
}

/* ---- resources modal ---- */
function openResources() { document.getElementById("resourcesModal").classList.add("show"); }
function closeResources() { document.getElementById("resourcesModal").classList.remove("show"); }

/* ---- faq modal ---- */
function openFaq() {
  document.getElementById("faqModal").classList.add("show");
  document.getElementById("faqAnswer").textContent =
    "Pick a question to get a short AI answer. NextStep will not make eligibility, immigration, financial, or legal decisions for you.";
}
function closeFaq() { document.getElementById("faqModal").classList.remove("show"); }

async function askFaq(question) {
  const answer = document.getElementById("faqAnswer");
  answer.textContent = "Answering with your current context...";
  try {
    const r = await fetch("/api/faq", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        profile: state.profile,
        document: window._lastResult || null,
      }),
    });
    const data = await r.json();
    answer.textContent = data.answer || "NextStep could not answer that safely.";
  } catch (e) {
    answer.textContent = "Something went wrong. Try again, or check an official source.";
  }
}

/* ---- toast ---- */
let toastTimer;
function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.classList.add("show");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
}

boot();
