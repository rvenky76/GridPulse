'use strict';
const $ = id => document.getElementById(id);
const API_BASE = (window.CIVICSYNC_API_BASE || '').replace(/\/+$/, '');

const FLOW = ['Detect', 'Analyze', 'Predict', 'Inform', 'Verify', 'Learn'];
const HELP = {
  report: ['Detect', 'Step 1 · Detect — Speak, snap a photo, tap an active outage, or type in plain language. Works offline too.'],
  result: ['Analyze', 'Step 2 · Analyze — Explainable SI classifies the issue, gives immediate safety guidance, and routes crews.'],
  list: ['Inform', 'Step 4 · Inform — Track live regional crew ETAs, repair windows, and verification requests.'],
  detail: ['Predict', 'Steps 3–4 · Predict & Inform — Queue-aware crew ETA, typical St. Louis repair window, and status timeline.'],
  verify: ['Verify', 'Step 5 · Verify — Crew marked the work complete. Confirm whether your problem is truly resolved.'],
  learn: ['Learn', 'Step 6 · Learn — Your verification and rating feed operator improvement analytics.']
};
const STAGES = ['Received', 'Assessed', 'Repair scheduled', 'In progress', 'Verified'];
const STAGE_TEXT = {
  'Received': 'Logged in regional dispatch queue.',
  'Assessed': 'Assessed — empirical St. Louis repair window attached.',
  'Repair scheduled': 'Assigned to regional crew schedule.',
  'In progress': 'Field crew actively working on site.',
  'Verified': 'Field check complete — awaiting your confirmation.'
};
const ICON = { 'Electricity': '⚡', 'Road maintenance': '🛣️', 'Traffic infrastructure': '🚦', 'Water services': '💧' };
const KIND_ICON = {
  'Power outage': '⚡', 'Transformer failure': '⚡',
  'Pothole': '🛣️', 'Damaged pavement': '🛣️', 'Road obstruction': '🛣️',
  'Signal outage': '🚦', 'Signal malfunction': '🚦', 'Streetlight failure': '🚦',
  'Water main break': '💧', 'Water outage': '💧', 'Water leak': '💧', 'Low pressure': '💧'
};
const ACTION_GUIDE = {
  'Power outage': ['⚡ Outage Safety & Surge Protection', 'Unplug sensitive electronics to prevent surge damage when power returns. Keep refrigerator and freezer doors closed, and check on neighbors using powered medical devices.'],
  'Transformer failure': ['⚡ High-Voltage Equipment Precaution', 'Stay at least 35 feet clear of poles or pad-mounted transformers. Never approach smoking or humming utility boxes—call 911 if sparking.'],
  'Water main break': ['💧 Water Advisory & Street Collapse Caution', 'Do not drive or walk through rushing street water (pavement underneath may be undercut). If tap water turns cloudy, follow official St. Louis County / Missouri American Water boil-water advisories before drinking.'],
  'Water outage': ['💧 Water Restoration Guidance', 'Keep taps turned off while crews repair the line. Once flow returns, run cold water for 2 minutes to flush air and sediment, and check official utility notices for any boil-water advisory.'],
  'Low pressure': ['💧 Low-Pressure Precaution', 'Avoid running high-draw appliances. Check official water utility advisories if sudden pressure loss affects your entire block.'],
  'Water leak': ['💧 Curb & Meter Leak Tip', 'Avoid slippery runoff near the curb or sidewalk, especially in freezing weather.'],
  'Signal outage': ['🚦 Dark Signal Rule (Missouri Law)', 'Treat any completely dark traffic signal as an all-way stop. Come to a full stop, yield to pedestrians, and proceed carefully in turn.'],
  'Signal malfunction': ['🚦 Flashing Signal Caution', 'Treat flashing red as a stop sign and flashing yellow with slow caution. Watch carefully for cross-traffic.'],
  'Streetlight failure': ['🚦 Nighttime Visibility Tip', 'Use reflective gear or a flashlight along dark sidewalks and school bus stops until lighting is restored.'],
  'Pothole': ['🛣️ Roadway Safety', 'Never step into active traffic lanes to inspect or photograph a pothole. Pull completely onto a safe shoulder if checking tire damage.'],
  'Damaged pavement': ['🛣️ Pavement Hazard Caution', 'Slow down and avoid sudden swerving near sunken pavement or cave-in depressions.'],
  'Road obstruction': ['🛣️ Blocked Lane Caution', 'Do not attempt to move fallen trees or debris near overhead wires—hidden energized lines may be tangled in branches.']
};
const TILES = [
  ['Not sure', '✨', 'Auto-AI'],
  ['Electricity', '⚡', 'Power'],
  ['Road maintenance', '🛣️', 'Roads'],
  ['Traffic infrastructure', '🚦', 'Signals'],
  ['Water services', '💧', 'Water']
];
const EXAMPLES = [
  ['⚡', 'Sparking power line across Baxter Rd'],
  ['🛣️', 'Big pothole near the school entrance'],
  ['🚦', 'Traffic light dark at Clarkson & Clayton'],
  ['💧', 'Water gushing from street by hospital']
];
const FILTERS = [
  ['all', 'All'],
  ['active', 'Active'],
  ['verify', 'Verify Fix'],
  ['done', 'Completed']
];
const FALLBACK_LANDMARKS = [
  { location: 'Baxter Rd & Clayton Rd, Chesterfield', lat: 38.6266, lon: -90.5202 },
  { location: 'Clayton Rd & Woods Mill Rd, Town & Country', lat: 38.6368, lon: -90.4651 },
  { location: "Woods Mill Rd & Conway Rd (St. Luke's Corridor)", lat: 38.6548, lon: -90.4485 },
  { location: 'Clarkson Rd & Clayton Rd, Ellisville', lat: 38.6258, lon: -90.5632 },
  { location: 'Birch St & 9th (Parkway School Zone)', lat: 38.6155, lon: -90.5330 },
  { location: 'Manchester Rd & Weidman Rd, Ballwin', lat: 38.5924, lon: -90.4958 },
  { location: 'Olive Blvd & Craig Rd, Creve Coeur', lat: 38.6742, lon: -90.4430 },
  { location: 'Chesterfield Pkwy W & Wild Horse Creek Rd', lat: 38.6631, lon: -90.5771 },
  { location: 'Dorsett Rd & McKelvey Rd, Maryland Heights', lat: 38.7131, lon: -90.4298 },
  { location: 'Market St & Tucker Blvd, Downtown St. Louis', lat: 38.6270, lon: -90.1994 }
];

let coords = {}, selectedCategory = 'Not sure', activeFilter = 'all';
let attachedPhoto = null, attachedPhotoLabel = null;
let landmarks = [...FALLBACK_LANDMARKS];
let ids = JSON.parse(localStorage.getItem('civicIds') || '[]');
let outbox = JSON.parse(localStorage.getItem('civicOutbox') || '[]');
let confirmedIncidents = JSON.parse(localStorage.getItem('civicConfirmed') || '[]');
let simOffline = false, recognizer = null, listening = false;
let cache = {}, openId = null, tab = 'report', lastSignature = '', rating = 0;
let installPrompt = null;

/* ---------- DOM & Format Helpers ---------- */
function h(tag, props, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n[k] = v;
    else if (v === true) n.setAttribute(k, '');
    else if (v !== false && v != null) n.setAttribute(k, v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) n.append(c.nodeType ? c : document.createTextNode(String(c)));
  return n;
}
const slug = s => s.toLowerCase().replace(/[^a-z]+/g, '-');
const effectiveStatus = r => (r && r.feedback && r.feedback.resolved === false) ? 'Follow-up' : r.status;
const statusChip = s => h('span', { class: 'status s-' + slug(s) }, s);

/* Smart icon resolver: uses classified kind first, or model's top unconstrained alternative for review items! */
function iconFor(r) {
  if (r.kind && KIND_ICON[r.kind]) return KIND_ICON[r.kind];
  const topAlt = r.ai && r.ai.alternatives && r.ai.alternatives[0] && r.ai.alternatives[0].kind;
  if (topAlt && KIND_ICON[topAlt]) return KIND_ICON[topAlt];
  if (r.ai && r.ai.kind && KIND_ICON[r.ai.kind]) return KIND_ICON[r.ai.kind];
  return ICON[r.service] || '📍';
}

function dedupUpdates(list) {
  const seen = new Set(), out = [];
  for (const u of (list || [])) {
    if (!seen.has(u)) { seen.add(u); out.push(u); }
  }
  return out.length ? out : ['Report received locally.'];
}

let toastTimer;
function toast(msg, kind) {
  const t = $('toast'); t.textContent = msg; t.className = 'show' + (kind === 'error' ? ' error' : '');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.className = ''; }, 3600);
}

function localSafetyCheck(text) {
  const t = (text || '').toLowerCase();
  if (!t || /\b(no|not|don't|dont|without)\s+(smoke|fire|sparks?|gas)\b/.test(t) || /\bfire hydrant\b/.test(t)) {
    return { emergency: false, hazards: [] };
  }
  const hazards = [];
  if (/\b(downed|fallen|sparking|live)\b.*\b(line|wire|cable|pole)\b|\btransformer\b.*\b(fire|smok|spark|explod)/.test(t)) {
    hazards.push({ label: 'Downed or sparking power line', advice: 'Stay at least 35 feet away. Do not drive over downed wires or touch anything near them.' });
  }
  if (/\b(smell gas|gas leak|gas odor)\b/.test(t)) {
    hazards.push({ label: 'Possible gas leak', advice: 'Leave the area immediately and avoid flames, vehicles, or switches.' });
  }
  if (/\b(on fire|flames|smoking|hurt|injured|trapped|sinkhole|collapsed)\b/.test(t)) {
    hazards.push({ label: 'Immediate physical hazard', advice: 'Keep clear of the area and call 911 immediately.' });
  }
  return hazards.length
    ? { emergency: true, message: 'If anyone is in immediate danger, call 911 right now.', hazards }
    : { emergency: false, hazards: [] };
}

async function api(path, body) {
  if (simOffline) throw TypeError('Simulated storm signal loss');
  const r = await fetch(API_BASE + '/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  if (!r.ok) {
    let detail = '';
    try { const j = await r.json(); detail = typeof j.detail === 'string' ? j.detail : ''; } catch (e) { /* ignore */ }
    throw Error(detail || 'Something went wrong (' + r.status + '). Please try again.');
  }
  return r.json();
}

async function busy(btn, label, fn) {
  const text = btn.textContent; btn.disabled = true; btn.replaceChildren(h('span', { class: 'spin' }), label);
  try { return await fn(); } finally { btn.disabled = false; btn.textContent = text; }
}

function minutes(m) {
  if (m < 60) return Math.round(m) + ' min';
  if (m < 2880) return (Math.round(m / 60 * 2) / 2) + ' hr';
  return Math.round(m / 1440 * 10) / 10 + ' days';
}
const stageIndex = r => Math.max(0, STAGES.indexOf(r.status));
const needsFeedback = r => r.verified && !r.feedback;
const level = c => c >= 0.8 ? 'High' : c >= 0.6 ? 'Medium' : 'Low';

function setStage(key) {
  const [stage, text] = HELP[key], at = FLOW.indexOf(stage);
  $('flow').replaceChildren(...FLOW.map((s, i) => h('li', {
    class: i < at ? 'past' : i === at ? 'now' : '',
    'aria-current': i === at ? 'step' : null
  }, (i < at ? '✓ ' : (i + 1) + ' ') + s)));
  $('stagehelp').textContent = text;
}

function dangerBox(s) {
  return h('div', { class: 'danger-box', role: 'alert' },
    h('strong', {}, '🚨 Immediate Life-Safety Hazard — Call 911'),
    h('p', {}, s.message),
    h('ul', {}, s.hazards.map(x => h('li', {}, h('b', {}, x.label + ': '), x.advice))),
    h('p', { class: 'small' }, 'You can still send this report. CivicSync is a demo and does not contact 911.'));
}

function block(stage, question, ...content) {
  return h('div', { class: 'block' }, h('div', { class: 'tag' }, stage), h('h3', {}, question), ...content);
}

/* Dynamic plain-English "What You Should Do Right Now" Resident Safety Card */
function safetyGuidanceBlock(r) {
  const guessedKind = r.kind || (r.ai && r.ai.alternatives && r.ai.alternatives[0] && r.ai.alternatives[0].kind) || (r.ai && r.ai.kind);
  const guide = ACTION_GUIDE[guessedKind];
  if (!guide) return null;
  return h('div', { class: 'block safety-guide' },
    h('div', { class: 'tag' }, 'What To Do Right Now'),
    h('h3', {}, guide[0]),
    h('p', { class: 'small', style: 'margin-top:5px' }, guide[1]));
}

function aiBlock(r) {
  const ai = r.ai, unsure = !r.kind;
  const topAlt = ai && ai.alternatives && ai.alternatives[0];
  const displayPct = ai ? Math.round((ai.conflict && topAlt ? topAlt.confidence : ai.confidence) * 100) : 0;
  return block('Analyze', 'Explainable AI Triage',
    h('p', { class: 'answer' }, unsure ? iconFor(r) + ' Held for Human Review' : iconFor(r) + ' ' + r.kind),
    ai ? h('div', { class: 'meter-wrap' },
      h('div', { class: 'meter-head' },
        h('span', {}, ai.conflict && topAlt ? 'Text reading: ' + topAlt.kind : 'How sure we are: ' + level(ai.confidence)),
        h('span', {}, displayPct + '%')),
      h('div', { class: 'bar' + (ai.review ? ' low' : '') }, h('i', { style: 'width:' + displayPct + '%' }))) : null,
    h('dl', { class: 'kv' },
      h('dt', {}, 'Handled by'), h('dd', {}, unsure ? 'Operator review before dispatch' : r.department),
      h('dt', {}, 'Location'), h('dd', {}, r.location)),
    r.photo ? h('img', { src: r.photo, alt: r.photo_label || 'Attached hazard photo', class: 'photo-full' }) : null,
    ai && ai.evidence && ai.evidence.length
      ? h('div', { class: 'token-row' }, 'Words noticed:', ...ai.evidence.map(w => h('span', { class: 'token' }, w)))
      : null,
    ai && ai.review
      ? h('div', { class: 'callout warn' }, ai.conflict
          ? '⚠️ Text indicates ' + (topAlt ? topAlt.kind : 'a different service') + ' rather than ' + r.service + ' — held safely so the wrong crew is not rolled.'
          : '⚠️ Below automatic routing threshold — queued for a person to verify.')
      : null,
    r.candidate_ids.length
      ? h('div', { class: 'callout info' },
          '🔗 Linked with ' + r.candidate_ids.length + ' similar nearby report' + (r.candidate_ids.length > 1 ? 's' : '') + ' so crews see combined neighborhood impact.')
      : null);
}

function impactBlock(r) {
  const m = r.impact;
  if (!m) return null;
  const others = m.reports - 1;
  const isCrit = m.level === 'Critical' || m.level === 'High';
  return block('Analyze', 'Impact & Vulnerability Priority',
    h('div', { class: 'row between' },
      statusChip(m.level === 'Critical' ? 'Follow-up' : m.level === 'High' ? 'In progress' : 'Assessed'),
      h('strong', {}, m.level + ' Priority · ' + m.score + ' / 100')),
    h('div', { class: 'meter-wrap' },
      h('div', { class: 'bar' + (isCrit ? ' crit' : '') }, h('i', { style: 'width:' + m.score + '%' }))),
    m.facility ? h('div', { class: 'callout warn' }, '🏥 Critical infrastructure proximity: ' + m.facility + ' (+15 priority boost)') : null,
    h('p', { class: 'small', style: 'margin-top:8px' },
      others > 0
        ? others + ' other nearby report' + (others > 1 ? 's' : '') + ' grouped into this incident.'
        : 'First report logged at this location.'),
    m.households ? h('p', { class: 'small muted' }, 'Estimated impact: ~' + m.households + ' households (50% reporting model).') : null,
    h('details', { class: 'plain' }, h('summary', {}, 'Why this priority?'), h('ul', { class: 'feed' }, m.reasons.map(x => h('li', {}, x)))));
}

function predictCards(r, includeWindow) {
  const m = r.impact;
  let crewContent;
  if (!m) crewContent = h('p', { class: 'answer soft' }, 'Closed');
  else if (m.arrival_min === 0) crewContent = h('p', { class: 'answer' }, 'On site now');
  else if (m.arrival_min == null) crewContent = h('p', { class: 'answer soft' }, m.note);
  else {
    const label = m.crew_name ? m.crew + ' · ' + m.crew_name : m.crew;
    crewContent = h('div', {},
      h('p', { class: 'answer' }, '~' + minutes(m.arrival_min)),
      h('p', { class: 'muted small' }, label + ' (Queue #' + m.queue_position + ') · ' + m.note));
  }
  const crewCard = block('Predict', 'Crew Arrival ETA', crewContent);
  if (!includeWindow) return crewCard;

  const typ = r.typical_estimate, bound = r.estimate;
  const winCard = block('Predict', 'Typical Repair Window',
    typ
      ? h('p', { class: 'answer' }, minutes(typ[0]) + ' – ' + minutes(typ[1]))
      : bound
        ? h('p', { class: 'answer' }, minutes(bound[0]) + ' – ' + minutes(bound[1]))
        : h('p', { class: 'answer soft' }, 'After assessment'),
    h('p', { class: 'muted small' },
      typ && bound
        ? '25–75% typical (' + (r.estimate_source || '311 history') + '). 80% bound: up to ' + minutes(bound[1]) + '.'
        : 'Empirical range attaches once assessed.'));
  return h('div', { class: 'predict-grid' }, crewCard, winCard);
}

/* ---------- Nearby Active Incidents ("I'm Affected Too +1") ---------- */
async function refreshNearbyStrip() {
  const wrap = $('nearby-bar');
  if (simOffline) { wrap.hidden = true; return; }
  try {
    const q = await api('queue');
    const active = (q || []).filter(a => a.kind && a.status !== 'Verified').slice(0, 2);
    if (!active.length) { wrap.hidden = true; return; }
    wrap.replaceChildren(
      h('div', { class: 'nearby-head' }, '📡 Active Nearby Incidents — 1-Tap Confirm (Zero Typing)'),
      ...active.map(a => {
        const rep = cache[a.ids[0]];
        const locLabel = rep ? rep.location : 'St. Louis Metro';
        const already = confirmedIncidents.includes(a.incident);
        const btn = h('button', {
          type: 'button',
          class: 'upvote-btn' + (already ? ' done' : ''),
          disabled: already,
          onclick: async () => {
            try {
              const created = await busy(btn, '+1…', () => api('reports/' + a.ids[0] + '/confirm', {}));
              confirmedIncidents.push(a.incident);
              localStorage.setItem('civicConfirmed', JSON.stringify(confirmedIncidents));
              ids = [created.id, ...ids.filter(x => x !== created.id)];
              localStorage.setItem('civicIds', JSON.stringify(ids));
              cache[created.id] = created;
              toast('Confirmed! Household impact & priority updated.');
              refreshNearbyStrip();
              showResult(created);
              updateBadge();
            } catch (e) { toast(e.message, 'error'); }
          }
        }, already ? '✓ Counted (+1)' : "🙋 I'm affected (+1)");
        return h('div', { class: 'nearby-item' },
          h('div', { class: 'nearby-info' },
            h('div', { class: 'nearby-title' }, (KIND_ICON[a.kind] || '📍') + ' ' + a.kind + ' · ' + locLabel),
            h('div', { class: 'nearby-sub' }, a.reports + ' report' + (a.reports > 1 ? 's' : '') + (a.households ? ' (~' + a.households + ' homes)' : '') + (a.crew ? ' · Crew ' + a.crew + ' ETA ~' + a.arrival_min + 'm' : ''))),
          btn);
      })
    );
    wrap.hidden = false;
  } catch (e) { wrap.hidden = true; }
}

/* ---------- Landmarks Typeahead ---------- */
function populateLandmarks(list) {
  landmarks = list && list.length ? list : FALLBACK_LANDMARKS;
  const dl = $('stl-landmarks'); dl.replaceChildren();
  for (const item of landmarks) dl.append(h('option', { value: item.location }));
}
populateLandmarks(FALLBACK_LANDMARKS);
api('landmarks').then(populateLandmarks).catch(() => {});

$('location').addEventListener('change', () => {
  const val = $('location').value.trim().toLowerCase();
  const match = landmarks.find(x => x.location.toLowerCase() === val);
  if (match) {
    coords = { lat: match.lat, lon: match.lon };
    showGeoStatus('✓ Coordinates matched: ' + match.location);
  }
});

/* ---------- Voice-to-Text (Web Speech API) ---------- */
$('voice-btn').onclick = () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    toast('Voice dictation is supported in Chrome, Edge, and Safari.', 'error');
    return;
  }
  if (listening && recognizer) { recognizer.stop(); return; }
  recognizer = new SR();
  recognizer.lang = 'en-US';
  recognizer.interimResults = false;
  recognizer.onstart = () => {
    listening = true;
    $('voice-btn').classList.add('rec');
    $('voice-btn').textContent = '🔴 Listening…';
  };
  recognizer.onresult = ev => {
    const transcript = ev.results[0][0].transcript;
    $('description').value = ($('description').value ? $('description').value.trim() + ' ' : '') + transcript;
    $('description').dispatchEvent(new Event('input'));
    toast('Voice transcribed!');
  };
  recognizer.onerror = () => toast('Could not capture microphone audio.', 'error');
  recognizer.onend = () => {
    listening = false;
    $('voice-btn').classList.remove('rec');
    $('voice-btn').textContent = '🎙️ Speak';
  };
  recognizer.start();
};

/* ---------- Multimodal Photo Upload + Sample Hazard Generator ---------- */
function renderPhotoPreview() {
  const box = $('photo-preview');
  if (!attachedPhoto) { box.hidden = true; box.replaceChildren(); return; }
  box.replaceChildren(
    h('img', { src: attachedPhoto, alt: 'Preview' }),
    h('div', { class: 'photo-meta' },
      h('strong', {}, '📷 ' + (attachedPhotoLabel || 'Hazard photo attached')),
      h('span', { class: 'muted' }, 'Compressed locally for low-bandwidth storm upload')),
    h('button', { type: 'button', class: 'ghost', style: 'padding:5px 10px;font-size:0.78rem', onclick: () => { attachedPhoto = null; attachedPhotoLabel = null; $('photo-input').value = ''; renderPhotoPreview(); } }, '✕')
  );
  box.hidden = false;
}

$('photo-btn').onclick = () => $('photo-input').click();
$('photo-input').onchange = e => {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = ev => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas');
      const scale = Math.min(1, 360 / Math.max(img.width, img.height));
      c.width = Math.round(img.width * scale); c.height = Math.round(img.height * scale);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      attachedPhoto = c.toDataURL('image/jpeg', 0.76);
      attachedPhotoLabel = file.name.slice(0, 60);
      renderPhotoPreview();
    };
    img.src = ev.target.result;
  };
  reader.readAsDataURL(file);
};

$('sample-photo-btn').onclick = () => {
  const c = document.createElement('canvas'); c.width = 360; c.height = 200;
  const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 360, 200);
  g.addColorStop(0, '#0f172a'); g.addColorStop(1, '#1e3a5f');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 360, 200);
  ctx.fillStyle = '#334155'; ctx.fillRect(0, 142, 360, 58);
  ctx.strokeStyle = '#64748b'; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.moveTo(58, 18); ctx.lineTo(58, 152); ctx.moveTo(295, 25); ctx.lineTo(278, 152); ctx.stroke();
  ctx.strokeStyle = '#f8fafc'; ctx.lineWidth = 2.2;
  ctx.beginPath(); ctx.moveTo(58, 36); ctx.quadraticCurveTo(155, 148, 218, 156); ctx.stroke();
  ctx.fillStyle = '#fbbf24';
  for (const [dx, dy, r] of [[218, 155, 8], [208, 145, 4], [231, 147, 5], [224, 165, 4]]) {
    ctx.beginPath(); ctx.arc(dx, dy, r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.fillStyle = 'rgba(185,28,28,0.92)'; ctx.fillRect(12, 12, 205, 24);
  ctx.fillStyle = '#fff'; ctx.font = 'bold 11px sans-serif';
  ctx.fillText('STORM SNAPSHOT · BAXTER RD', 20, 28);
  attachedPhoto = c.toDataURL('image/jpeg', 0.82);
  attachedPhotoLabel = 'storm_downed_wire_baxter.jpg';
  if (!$('description').value.trim()) {
    $('description').value = 'Sparking power line across Baxter Rd';
    $('description').dispatchEvent(new Event('input'));
  }
  renderPhotoPreview();
  toast('Sample storm hazard photo attached!');
};

/* ---------- Service Category Tiles ---------- */
function renderTiles() {
  const box = $('tiles'); box.replaceChildren();
  for (const [val, ico, label] of TILES) {
    box.append(h('button', {
      type: 'button',
      role: 'radio',
      class: 'tile',
      'aria-checked': String(selectedCategory === val),
      onclick: () => { selectedCategory = val; renderTiles(); }
    }, h('span', { class: 'ico', 'aria-hidden': 'true' }, ico), h('span', {}, label)));
  }
}
renderTiles();

/* ---------- 1-Click Guided Storm Surge Demo Preset ---------- */
$('demo-reset').onclick = async () => {
  if (simOffline) { simOffline = false; $('net-label').textContent = 'Online'; $('net-toggle').classList.remove('off'); }
  try {
    const res = await busy($('demo-reset'), 'Loading…', () => api('demo/reset', {}));
    ids = []; confirmedIncidents = [];
    localStorage.removeItem('civicIds'); localStorage.removeItem('civicConfirmed');
    cache = {};
    await loadAll();
    await refreshNearbyStrip();
    updateBadge();
    if (tab === 'track') { openId = null; $('detail').hidden = true; $('listview').hidden = false; renderFilters(); renderList(); }
    toast('Loaded ' + res.active_incidents + ' live storm & municipal clusters!');
  } catch (e) { toast(e.message, 'error'); }
};

/* ---------- Storm Offline Outbox ---------- */
function saveOutbox() { localStorage.setItem('civicOutbox', JSON.stringify(outbox)); }
async function flushOutbox() {
  if (simOffline || !navigator.onLine || !outbox.length) return;
  const pending = [...outbox];
  outbox = []; saveOutbox();
  let sentCount = 0;
  for (const item of pending) {
    try {
      const r = await api('reports', item.payload);
      ids.unshift(r.id); cache[r.id] = r; sentCount++;
    } catch (e) {
      outbox.push(item);
    }
  }
  localStorage.setItem('civicIds', JSON.stringify([...new Set(ids)]));
  saveOutbox();
  if (sentCount) {
    toast('Auto-synced ' + sentCount + ' offline report' + (sentCount > 1 ? 's' : '') + '!');
    updateBadge();
    refreshNearbyStrip();
    if (tab === 'track') renderList();
  }
}

$('net-toggle').onclick = async () => {
  simOffline = !simOffline;
  const btn = $('net-toggle');
  $('net-label').textContent = simOffline ? 'Offline · Queued' : 'Online';
  btn.classList.toggle('off', simOffline);
  if (simOffline) {
    $('nearby-bar').hidden = true;
    toast('Offline Mode active: reports queue locally on your device.');
  } else {
    toast('Back Online: syncing queued reports…');
    await flushOutbox();
    await refresh();
    refreshNearbyStrip();
  }
};
window.addEventListener('online', () => { flushOutbox(); refresh(); refreshNearbyStrip(); });

/* ---------- Navigation ---------- */
function show(which) {
  tab = which;
  $('report').hidden = which !== 'report';
  if (which !== 'report') $('result').hidden = true;
  $('tracking').hidden = which !== 'track';
  for (const [id, name] of [['tab-report', 'report'], ['tab-track', 'track']]) {
    if (which === name) $(id).setAttribute('aria-current', 'page'); else $(id).removeAttribute('aria-current');
  }
  if (which === 'report') { setStage('report'); refreshNearbyStrip(); }
  if (which === 'track') { openId = null; $('detail').hidden = true; $('listview').hidden = false; setStage('list'); renderFilters(); renderList(); refresh(true); }
  window.scrollTo({ top: 0 });
}
$('tab-report').onclick = () => { $('result').hidden = true; show('report'); };
$('tab-track').onclick = () => show('track');

/* ---------- Step 1: Detect ---------- */
for (const [ico, ex] of EXAMPLES) {
  $('examples').append(h('button', {
    type: 'button',
    class: 'chip',
    onclick: () => {
      $('description').value = ex;
      $('description').classList.remove('invalid');
      $('description').dispatchEvent(new Event('input'));
      $('description').focus();
    }
  }, ico + ' ' + ex));
}

let safetyTimer, safetyToken = 0;
$('description').addEventListener('input', () => {
  $('description').classList.remove('invalid');
  clearTimeout(safetyTimer);
  const text = $('description').value, token = ++safetyToken;
  safetyTimer = setTimeout(async () => {
    let s;
    try { s = await api('safety', { text }); }
    catch (e) { s = localSafetyCheck(text); }
    if (token !== safetyToken) return;
    const box = $('danger'); box.replaceChildren(); box.hidden = !s.emergency;
    if (s.emergency) box.append(dangerBox(s));
  }, 280);
});
$('location').addEventListener('input', () => $('location').classList.remove('invalid'));

function showGeoStatus(msg) {
  const g = $('geo');
  if (!msg) { g.hidden = true; g.textContent = ''; }
  else { g.hidden = false; g.textContent = msg; }
}

async function applyDemoGpsFallback() {
  try {
    const g = await api('geocode');
    coords = { lat: g.lat, lon: g.lon };
    $('location').value = g.location;
    $('location').classList.remove('invalid');
    showGeoStatus('✓ GPS attached: ' + g.location + ' (' + g.lat.toFixed(4) + ', ' + g.lon.toFixed(4) + ')');
  } catch (e) {
    coords = { lat: 38.6266, lon: -90.5202 };
    $('location').value = 'Baxter Rd & Clayton Rd, Chesterfield';
    $('location').classList.remove('invalid');
    showGeoStatus('✓ Offline GPS cached: Baxter Rd & Clayton Rd, Chesterfield');
  }
}

$('gps').onclick = () => {
  if (!navigator.geolocation || simOffline) { applyDemoGpsFallback(); return; }
  showGeoStatus('Locating nearest street intersection…');
  navigator.geolocation.getCurrentPosition(async p => {
    coords = { lat: p.coords.latitude, lon: p.coords.longitude };
    try {
      const g = await api('geocode?lat=' + encodeURIComponent(coords.lat) + '&lon=' + encodeURIComponent(coords.lon));
      if (!$('location').value || $('location').value === 'My current location') $('location').value = g.location;
      showGeoStatus('✓ GPS resolved: ' + g.location);
    } catch (e) {
      if (!$('location').value) $('location').value = 'Baxter Rd & Clayton Rd, Chesterfield';
      showGeoStatus('✓ GPS coordinates attached.');
    }
    $('location').classList.remove('invalid');
  }, () => { applyDemoGpsFallback(); }, { timeout: 6000 });
};

$('form').onsubmit = async e => {
  e.preventDefault();
  const description = $('description').value.trim(), location = $('location').value.trim();
  $('description').classList.toggle('invalid', description.length < 3);
  $('location').classList.toggle('invalid', location.length < 2);
  if (description.length < 3) { toast('Please describe or speak the problem.', 'error'); $('description').focus(); return; }
  if (location.length < 2) { toast('Please select or attach a location.', 'error'); $('location').focus(); return; }
  const payload = { description, location, category: selectedCategory, photo: attachedPhoto, photo_label: attachedPhotoLabel, ...coords };
  const resetInputs = () => {
    e.target.reset(); coords = {}; selectedCategory = 'Not sure'; attachedPhoto = null; attachedPhotoLabel = null;
    renderTiles(); renderPhotoPreview(); showGeoStatus('');
    safetyToken++; $('danger').hidden = true; $('danger').replaceChildren();
  };
  try {
    const r = await busy($('submit'), 'Analyzing with GridPulse AI…', () => api('reports', payload));
    ids = [r.id, ...ids.filter(x => x !== r.id)];
    localStorage.setItem('civicIds', JSON.stringify(ids)); cache[r.id] = r;
    resetInputs();
    showResult(r); updateBadge(); refreshNearbyStrip();
  } catch (err) {
    if (simOffline || !navigator.onLine || err instanceof TypeError) {
      const safety = localSafetyCheck(description);
      const item = { tempId: 'offline-' + Date.now(), created: new Date().toISOString(), payload, safety };
      outbox.unshift(item); saveOutbox();
      resetInputs();
      showOfflineResult(item); updateBadge();
      toast('Saved offline — will auto-sync when toggled back Online.');
    } else {
      toast(err.message, 'error');
    }
  }
};

function showOfflineResult(item) {
  const box = $('result');
  box.replaceChildren(h('div', { class: 'fade' },
    item.safety && item.safety.emergency ? dangerBox(item.safety) : null,
    block('Detect', 'Cached Locally in Storm Outbox',
      h('p', { class: 'answer' }, '📡 Queued Offline — Zero Data Lost'),
      h('p', { class: 'small' }, 'Your report, photo, and GPS coordinates are stored on this device. Tap the amber "Offline · Queued" badge in the top bar (or restore internet) to watch it sync automatically.'),
      h('dl', { class: 'kv' },
        h('dt', {}, 'Description'), h('dd', {}, item.payload.description),
        h('dt', {}, 'Location'), h('dd', {}, item.payload.location)),
      item.payload.photo ? h('img', { src: item.payload.photo, alt: 'Queued photo', class: 'photo-full' }) : null,
      h('div', { class: 'callout info' }, '💬 1-Bar 2G Fallback: Residents without mobile data can text "<issue> @ <intersection>" to /api/sms.')),
    h('div', { class: 'actions' },
      h('button', { class: 'primary', onclick: () => { $('result').hidden = true; show('track'); } }, 'View Queued Reports'),
      h('button', { class: 'ghost', onclick: () => { $('result').hidden = true; show('report'); } }, 'Submit Another'))));
  $('report').hidden = true; $('tracking').hidden = true; box.hidden = false; setStage('result'); window.scrollTo({ top: 0 });
}

/* ---------- Step 2: Analyze Result ---------- */
function showResult(r) {
  const box = $('result');
  box.replaceChildren(h('div', { class: 'fade' },
    r.safety && r.safety.emergency ? dangerBox(r.safety) : null,
    safetyGuidanceBlock(r),
    aiBlock(r),
    impactBlock(r),
    predictCards(r, false),
    h('div', { class: 'next' }, h('strong', {}, 'Closed-Loop Civic Lifecycle'),
      h('ol', {},
        h('li', {}, h('b', {}, 'Predict: '), 'Empirical repair window attaches upon assessment.'),
        h('li', {}, h('b', {}, 'Inform: '), 'Live status updates as regional crews dispatch.'),
        h('li', {}, h('b', {}, 'Verify: '), 'Ticket closes permanently only after you confirm the fix.'))),
    h('div', { class: 'actions' },
      h('button', { class: 'primary', onclick: () => { $('result').hidden = true; show('track'); openDetail(r.id); } }, 'Track Report Live →'),
      h('button', { class: 'ghost', onclick: () => { $('result').hidden = true; show('report'); } }, 'New Report'))));
  $('report').hidden = true; $('tracking').hidden = true; box.hidden = false; setStage('result'); window.scrollTo({ top: 0 });
}

/* ---------- Step 4: My Reports ---------- */
async function bootstrapDemoReports() {
  try {
    const recent = await api('reports?limit=10');
    if (recent && recent.length) {
      for (const r of recent) cache[r.id] = r;
      const validExisting = ids.filter(id => cache[id]);
      if (!validExisting.length) {
        ids = recent.map(r => r.id);
        localStorage.setItem('civicIds', JSON.stringify(ids));
      }
    }
  } catch (e) { /* offline ok */ }
}

async function loadAll() {
  await flushOutbox();
  if (!ids.length) await bootstrapDemoReports();
  const results = await Promise.allSettled(ids.map(id => api('reports/' + id)));
  const valid = [];
  results.forEach((res, i) => {
    if (res.status === 'fulfilled') { cache[ids[i]] = res.value; valid.push(ids[i]); }
    else if (cache[ids[i]]) valid.push(ids[i]);
  });
  if (!valid.length && !simOffline) await bootstrapDemoReports();
  else if (valid.length !== ids.length && !simOffline) {
    ids = valid; localStorage.setItem('civicIds', JSON.stringify(ids));
  }
  return results.some(x => x.status === 'rejected');
}

function updateBadge() {
  const n = ids.filter(id => cache[id] && needsFeedback(cache[id])).length + outbox.length, b = $('badge');
  b.hidden = n === 0; b.textContent = n;
}

function renderFilters() {
  const bar = $('filters'); bar.replaceChildren();
  for (const [key, label] of FILTERS) {
    bar.append(h('button', {
      type: 'button',
      class: 'filter-btn' + (activeFilter === key ? ' active' : ''),
      onclick: () => { activeFilter = key; renderFilters(); renderList(); }
    }, label));
  }
}

function cardSubtitle(r) {
  const topAlt = r.ai && r.ai.alternatives && r.ai.alternatives[0] && r.ai.alternatives[0].kind;
  const kindLabel = r.kind || (topAlt ? 'Needs review (' + topAlt + ')' : 'Waiting for review');
  const parts = [kindLabel, r.location];
  if (r.impact && r.impact.crew && r.impact.arrival_min != null && r.status !== 'Verified') {
    parts.push(r.impact.arrival_min === 0 ? 'Crew on site' : 'Crew ' + r.impact.crew + ' (~' + minutes(r.impact.arrival_min) + ')');
  } else if (r.typical_estimate && r.status !== 'Verified') {
    parts.push('Typical: ' + minutes(r.typical_estimate[0]) + '–' + minutes(r.typical_estimate[1]));
  }
  return parts.filter(Boolean).join(' · ');
}

function miniProgress(r) {
  const reopened = effectiveStatus(r) === 'Follow-up';
  const idx = stageIndex(r);
  return h('div', { class: 'mini', 'aria-hidden': 'true' },
    STAGES.map((_, i) => h('i', { class: reopened ? 'alert' : i <= idx ? 'on' : '' })));
}

function matchesFilter(r) {
  const st = effectiveStatus(r);
  if (activeFilter === 'verify') return needsFeedback(r) && st === 'Verified';
  if (activeFilter === 'done') return st === 'Verified' && Boolean(r.feedback && r.feedback.resolved);
  if (activeFilter === 'active') return st !== 'Verified';
  return true;
}

function renderList() {
  const list = $('list'); list.replaceChildren();
  if (activeFilter === 'all' || activeFilter === 'active') {
    for (const item of outbox) {
      list.append(h('div', { class: 'card fade' },
        h('div', { class: 'top' },
          h('span', { class: 'ico-box', 'aria-hidden': 'true' }, '📡'),
          h('div', { style: 'flex:1;min-width:0' },
            h('div', { class: 'title' }, item.payload.description),
            h('div', { class: 'sub' }, item.payload.location + ' · Auto-syncs when online')),
          statusChip('Queued offline'))));
    }
  }
  const visible = ids.map(id => cache[id]).filter(r => r && matchesFilter(r));
  if (!visible.length && (!outbox.length || (activeFilter !== 'all' && activeFilter !== 'active'))) {
    list.append(h('div', { class: 'empty' },
      h('div', { class: 'big-ico', 'aria-hidden': 'true' }, '📭'),
      h('h3', {}, 'No matching reports'),
      h('p', { class: 'muted small' }, 'Submit a new report or switch filters above.'),
      h('button', { class: 'primary', onclick: () => show('report') }, 'Report an Issue')));
    return;
  }
  for (const r of visible) {
    const dispStatus = effectiveStatus(r);
    list.append(h('button', { class: 'card fade', onclick: () => openDetail(r.id) },
      h('div', { class: 'top' },
        h('span', { class: 'ico-box', 'aria-hidden': 'true' }, iconFor(r)),
        h('div', { style: 'flex:1;min-width:0' },
          h('div', { class: 'title' }, r.description),
          h('div', { class: 'sub' }, cardSubtitle(r))),
        statusChip(dispStatus)),
      miniProgress(r),
      (needsFeedback(r) && dispStatus === 'Verified') ? h('div', { class: 'callout warn' }, '✓ Repair marked complete — tap to confirm or reopen →') : null));
  }
}

async function refresh() {
  let failed = false;
  try { failed = await loadAll(); } catch (e) { failed = true; }
  updateBadge();
  if (tab === 'report') refreshNearbyStrip();
  if (tab !== 'track') return;
  if (openId) { const r = cache[openId]; if (r && signature(r) !== lastSignature) renderDetail(r); }
  else { renderFilters(); renderList(); }
  $('updated').textContent = (failed || simOffline) ? 'Offline cache' : 'Live · ' + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
const signature = r => JSON.stringify([r.status, r.updates.length, r.feedback, r.estimate, r.typical_estimate, r.impact && [r.impact.score, r.impact.reports, r.impact.arrival_min]]);

/* ---------- Detail View: Predict, Inform, Verify, Learn ---------- */
function openDetail(id) {
  openId = id; rating = 0; $('listview').hidden = true; $('detail').hidden = false;
  if (cache[id]) renderDetail(cache[id]);
  api('reports/' + id).then(r => { cache[id] = r; if (openId === id) renderDetail(r); }).catch(() => {});
}

function renderDetail(r) {
  lastSignature = signature(r);
  const dispStatus = effectiveStatus(r);
  const reopened = dispStatus === 'Follow-up';
  setStage(r.feedback ? 'learn' : (needsFeedback(r) && !reopened) ? 'verify' : 'detail');
  const d = $('detail'), idx = stageIndex(r);
  const locked = Boolean(r.feedback && r.feedback.resolved) || (!reopened && dispStatus === 'Verified');
  const upd = async status => {
    if (status === 'Verified' && !confirm('Confirm simulated field repair verification?')) return;
    try { cache[r.id] = await api('reports/' + r.id + '/update', { status, verified: status === 'Verified' }); renderDetail(cache[r.id]); updateBadge(); toast('Status updated: ' + status); }
    catch (e) { toast(e.message, 'error'); }
  };
  const cleanUpdates = dedupUpdates(r.updates);
  const older = cleanUpdates.slice(0, -1).reverse();

  d.replaceChildren(h('div', { class: 'fade' },
    h('button', { class: 'ghost', onclick: () => { openId = null; d.hidden = true; $('listview').hidden = false; setStage('list'); renderFilters(); renderList(); } }, '← Back to My Reports'),
    h('div', { class: 'row between top-gap' }, h('h2', { style: 'flex:1' }, r.description), statusChip(dispStatus)),
    h('p', { class: 'muted small' }, iconFor(r) + ' ' + (r.kind || 'Pending human review') + ' · ' + r.location + ' · ' + (r.kind ? r.department : 'Manual triage')),
    reopened ? h('div', { class: 'callout bad' }, '↩ Reopened for Follow-up: you reported the repair did not hold.') : null,
    r.safety && r.safety.emergency ? dangerBox(r.safety) : null,

    (needsFeedback(r) && !reopened) ? feedbackForm(r) : null,
    r.feedback ? block('Learn', 'Citizen Verification Recorded',
      h('p', {}, 'Rated ' + '★'.repeat(r.feedback.rating) + '☆'.repeat(5 - r.feedback.rating) + ' (' + r.feedback.rating + '/5) · ' + (r.feedback.resolved ? '✓ Confirmed Resolved' : '↩ Status: Follow-up (Reopened)')),
      r.feedback.comment ? h('p', { class: 'muted small', style: 'margin-top:4px' }, '“' + r.feedback.comment + '”') : null) : null,

    (!r.verified || reopened) ? safetyGuidanceBlock(r) : null,
    predictCards(r, true),
    impactBlock(r),
    aiBlock(r),

    block('Inform', 'Live Lifecycle & Audit Updates',
      h('ol', { class: 'steps' },
        ...STAGES.map((s, i) => h('li', {
          class: reopened ? (i < STAGES.length - 1 ? 'done' : '') : (i < idx ? 'done' : i === idx ? 'now' : ''),
          'aria-current': (!reopened && i === idx) ? 'step' : null
        }, s, (!reopened && i === idx) ? h('div', { class: 'stephelp' }, STAGE_TEXT[s]) : null)),
        reopened ? h('li', { class: 'reopen', 'aria-current': 'step' }, 'Follow-up', h('div', { class: 'stephelp' }, 'Reopened by citizen check — queued for priority re-dispatch.')) : null
      ),
      h('p', { class: 'latest' }, cleanUpdates[cleanUpdates.length - 1]),
      older.length ? h('details', { class: 'plain' }, h('summary', {}, 'Earlier updates (' + older.length + ')'), h('ul', { class: 'feed' }, older.map(u => h('li', {}, u)))) : null),

    h('details', {}, h('summary', {}, 'Demo controls: act as the repair team'),
      h('p', { class: 'muted small' },
        r.feedback && r.feedback.resolved
          ? '✓ Journey completed and locked after citizen verification.'
          : dispStatus === 'Verified'
            ? 'Field repair verified — awaiting citizen confirmation above.'
            : reopened
              ? 'Ticket reopened to Follow-up — advance stage below when re-dispatched.'
              : 'For presenting the demo only. Advance lifecycle stages below.'),
      h('div', { class: 'ops' }, STAGES.slice(1).map(s => h('button', {
        disabled: locked ? true : (reopened ? false : STAGES.indexOf(s) <= idx),
        onclick: () => upd(s)
      }, s))))));
}

function feedbackForm(r) {
  const comment = h('textarea', { rows: '2', placeholder: 'Share feedback on repair quality or communication (optional)…', 'aria-label': 'Comment', maxlength: '1000' });
  const stars = h('div', { class: 'stars', role: 'group', 'aria-label': 'Rate service handling' });
  const paint = () => [...stars.children].forEach((b, i) => b.setAttribute('aria-pressed', String(i < rating)));
  for (let i = 1; i <= 5; i++) stars.append(h('button', { type: 'button', 'aria-label': i + ' star' + (i > 1 ? 's' : ''), onclick: () => { rating = i; paint(); } }, '★'));
  const send = async (resolved, btn) => {
    if (!rating) { toast('Please select a 1–5 star rating first.', 'error'); return; }
    try {
      cache[r.id] = await busy(btn, 'Saving…', () => api('reports/' + r.id + '/feedback', { resolved, rating, comment: comment.value }));
      renderDetail(cache[r.id]); updateBadge(); toast(resolved ? 'Verified closed — thank you!' : 'Ticket reopened for priority follow-up.');
    } catch (e) { toast(e.message, 'error'); }
  };
  const yes = h('button', { class: 'primary', onclick: () => send(true, yes) }, '✓ Yes, Fixed');
  const no = h('button', { class: 'danger', onclick: () => send(false, no) }, '✕ Still Broken');
  return block('Verify', 'Did this repair actually solve the problem?',
    h('p', { class: 'muted small' }, 'CivicSync (powered by GridPulse AI) never closes a work order permanently until the resident verifies the outcome.'),
    h('div', { class: 'top-gap-s' }, h('div', { class: 'small', style: 'font-weight:650' }, 'Rate communication & speed:'), stars),
    comment,
    h('div', { class: 'actions' }, yes, no));
}

/* ---------- Init ---------- */
show('report');
refresh();
setInterval(() => { if (!document.hidden) refresh(); }, 10000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js?v=11').then(reg => reg.update()).catch(() => {});
}
window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault();
  installPrompt = event;
  $('install-app').hidden = false;
});
$('install-app').addEventListener('click', async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  $('install-app').hidden = true;
});
window.addEventListener('appinstalled', () => {
  installPrompt = null;
  $('install-app').hidden = true;
  toast('CivicSync installed on this device.');
});
