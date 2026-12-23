'use strict';
const $ = id => document.getElementById(id);

/* The six stages CivicSync works through. Every screen says which one it is about. */
const FLOW = ['Detect', 'Analyze', 'Predict', 'Inform', 'Verify', 'Learn'];
const HELP = {
  report: ['Detect', 'Step 1, Detect: tell us what is wrong. Two short answers are enough.'],
  result: ['Analyze', 'Step 2, Analyze: we read your report to work out what it is and which team fixes it.'],
  list: ['Inform', 'Inform: see where each of your reports stands. Tap one for details.'],
  detail: ['Predict', 'Predict, Inform, Verify: when it should be fixed, what is happening now, and whether it worked.'],
  verify: ['Verify', 'Verify: the repair was checked. Tell us if your problem is really gone.'],
  learn: ['Learn', 'Learn: your answer is saved so the service team can see how well repairs worked.']
};
const STAGES = ['Received', 'Assessed', 'Repair scheduled', 'In progress', 'Verified'];
const STAGE_TEXT = {
  'Received': 'We have your report.',
  'Assessed': 'Reviewed. A repair estimate is ready.',
  'Repair scheduled': 'A repair is scheduled.',
  'In progress': 'Crews are working on it.',
  'Verified': 'Repair checked. Waiting for your answer.'
};
const ICON = { 'Electricity': '⚡', 'Road maintenance': '🛣️', 'Traffic infrastructure': '🚦', 'Water services': '💧' };
const EXAMPLES = ['Big pothole near the school entrance', 'Traffic light stuck on red', 'No water from our taps'];

let coords = {}, ids = JSON.parse(localStorage.getItem('civicIds') || '[]');
let cache = {}, openId = null, tab = 'report', lastSignature = '', rating = 0;

/* ---------- helpers ---------- */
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
const statusChip = s => h('span', { class: 'status s-' + slug(s) }, s);

let toastTimer;
function toast(msg, kind) {
  const t = $('toast'); t.textContent = msg; t.className = 'show' + (kind === 'error' ? ' error' : '');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.className = ''; }, 3500);
}

async function api(path, body) {
  const r = await fetch('/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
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
  if (m < 60) return Math.round(m) + ' minutes';
  if (m < 2880) return (Math.round(m / 60 * 2) / 2) + ' hours';
  return Math.round(m / 1440) + ' days';
}
const stageIndex = r => Math.max(0, STAGES.indexOf(r.status));
const needsFeedback = r => r.verified && !r.feedback;
const level = c => c >= 0.8 ? 'High' : c >= 0.6 ? 'Medium' : 'Low';

/* The strip at the top: highlights the current stage and says what this screen is for. */
function setStage(key) {
  const [stage, text] = HELP[key], at = FLOW.indexOf(stage);
  $('flow').replaceChildren(...FLOW.map((s, i) => h('li', { class: i < at ? 'past' : i === at ? 'now' : '', 'aria-current': i === at ? 'step' : null }, s)));
  $('stagehelp').textContent = text;
}

/* Emergency warning: shown while typing, on the result screen and on the report page. */
function dangerBox(s) {
  return h('div', { class: 'danger-box', role: 'alert' },
    h('strong', {}, 'This may be an emergency'),
    h('p', {}, s.message),
    h('ul', {}, s.hazards.map(x => h('li', {}, h('b', {}, x.label + ': '), x.advice))),
    h('p', { class: 'small' }, 'You can still send this report. CivicSync is a demo and does not contact anyone.'));
}

/* Analyze: how this report combines with nearby ones and what priority that gives it. */
function impactBlock(r) {
  const m = r.impact;
  if (!m) return null;
  const others = m.reports - 1;
  return block('Analyze', 'How urgent is it?',
    h('p', { class: 'answer' }, h('span', { class: 'status s-' + slug(m.level === 'Critical' || m.level === 'High' ? 'follow-up' : m.level === 'Medium' ? 'in-progress' : 'received') }, m.level + ' priority'), ' ', h('span', { class: 'muted small' }, m.score + ' / 100')),
    h('p', {}, others > 0 ? others + ' other nearby report' + (others > 1 ? 's' : '') + ' grouped with yours into one incident.' : 'No other nearby reports yet.'),
    m.households ? h('p', {}, 'About ' + m.households + ' households may be affected (estimate: assumes about half of them report).') : null,
    h('details', { class: 'plain' }, h('summary', {}, 'Why this priority?'), h('ul', { class: 'feed' }, m.reasons.map(x => h('li', {}, x)))));
}
function crewAnswer(m) {
  if (!m) return h('p', { class: 'answer soft' }, 'Not available for closed reports');
  if (m.arrival_min === 0) return h('p', { class: 'answer' }, 'A crew is working on it now');
  if (m.arrival_min == null) return h('p', { class: 'answer soft' }, m.note);
  return h('div', {}, h('p', { class: 'answer' }, 'About ' + minutes(m.arrival_min)),
    h('p', { class: 'muted small' }, 'Crew ' + m.crew + ', job ' + m.queue_position + ' in its queue. On-site work usually done about ' + minutes(m.finish_min) + ' from now. ' + m.note + '.'));
}

/* A labelled block: small stage tag, plain-language question, then content. */
function block(stage, question, ...content) {
  return h('div', { class: 'block' }, h('div', { class: 'tag' }, stage), h('h3', {}, question), ...content);
}

/* ---------- navigation ---------- */
function show(which) {
  tab = which;
  $('report').hidden = which !== 'report';
  if (which !== 'report') $('result').hidden = true;
  $('tracking').hidden = which !== 'track';
  for (const [id, name] of [['tab-report', 'report'], ['tab-track', 'track']]) {
    if (which === name) $(id).setAttribute('aria-current', 'page'); else $(id).removeAttribute('aria-current');
  }
  if (which === 'report') setStage('report');
  if (which === 'track') { openId = null; $('detail').hidden = true; $('listview').hidden = false; setStage('list'); renderList(); refresh(true); }
  window.scrollTo({ top: 0 });
}
$('tab-report').onclick = () => { $('result').hidden = true; show('report'); };
$('tab-track').onclick = () => show('track');

/* ---------- step 1: detect ---------- */
for (const ex of EXAMPLES) $('examples').append(h('button', { type: 'button', class: 'chip', onclick: () => { $('description').value = ex; $('description').classList.remove('invalid'); $('description').focus(); } }, ex));
let safetyTimer, safetyToken = 0;
$('description').addEventListener('input', () => {
  $('description').classList.remove('invalid');
  clearTimeout(safetyTimer);
  const text = $('description').value, token = ++safetyToken;
  safetyTimer = setTimeout(async () => {          // warn while typing, before anything is sent
    try {
      const s = await api('safety', { text });
      if (token !== safetyToken) return;
      const box = $('danger'); box.replaceChildren(); box.hidden = !s.emergency;
      if (s.emergency) box.append(dangerBox(s));
    } catch (e) { /* the warning is extra; sending a report still works */ }
  }, 400);
});
$('location').addEventListener('input', () => $('location').classList.remove('invalid'));

$('gps').onclick = () => {
  if (!navigator.geolocation) { $('geo').textContent = 'Location is not available here. Please type it.'; return; }
  $('geo').textContent = 'Finding your location…';
  navigator.geolocation.getCurrentPosition(p => {
    coords = { lat: p.coords.latitude, lon: p.coords.longitude };
    $('geo').textContent = '✓ Location saved. You can add a street name too.';
    if (!$('location').value) $('location').value = 'My current location';
  }, () => { coords = {}; $('geo').textContent = 'Could not get your location. Please type it.'; }, { timeout: 10000 });
};

$('form').onsubmit = async e => {
  e.preventDefault();
  const description = $('description').value.trim(), location = $('location').value.trim();
  $('description').classList.toggle('invalid', description.length < 3);
  $('location').classList.toggle('invalid', location.length < 2);
  if (description.length < 3) { toast('Please describe the problem.', 'error'); $('description').focus(); return; }
  if (location.length < 2) { toast('Please say where it is.', 'error'); $('location').focus(); return; }
  try {
    const r = await busy($('submit'), 'Reading your report…', () => api('reports', { description, location, category: 'Not sure', ...coords }));
    ids.unshift(r.id); localStorage.setItem('civicIds', JSON.stringify(ids)); cache[r.id] = r;
    e.target.reset(); coords = {}; $('geo').textContent = ''; safetyToken++; $('danger').hidden = true; $('danger').replaceChildren();
    showResult(r); updateBadge();
  } catch (err) { toast(err.message, 'error'); }
};

/* ---------- step 2: analyze ---------- */
function showResult(r) {
  const box = $('result'), ai = r.ai, unsure = !r.kind;
  box.replaceChildren(h('div', { class: 'fade' },
    r.safety && r.safety.emergency ? dangerBox(r.safety) : null,
    block('Analyze', 'Here is what we understood',
      h('p', { class: 'answer' }, unsure ? 'We need a person to look at this one' : (ICON[r.service] || '') + ' ' + r.kind),
      h('dl', { class: 'kv' },
        h('dt', {}, 'Handled by'), h('dd', {}, unsure ? 'A person will decide' : r.department),
        ai ? h('dt', {}, 'How sure we are') : null, ai ? h('dd', {}, level(ai.confidence) + ' (' + Math.round(ai.confidence * 100) + '%)') : null,
        h('dt', {}, 'Where'), h('dd', {}, r.location)),
      ai && ai.evidence && ai.evidence.length ? h('p', { class: 'muted small' }, 'Words we noticed: ' + ai.evidence.join(', ')) : null,
      ai && ai.review ? h('div', { class: 'callout warn' }, ai.conflict ? 'This looks like a different type of problem than expected, so a person checks it first.' : 'We were not sure enough to send this automatically, so a person checks it first.') : null,
      r.candidate_ids.length ? h('div', { class: 'callout info' }, r.candidate_ids.length === 1 ? 'Someone already reported something similar nearby. Crews will see that more than one person noticed it.' : r.candidate_ids.length + ' people already reported something similar nearby. Crews will see that it affects several people.') : null),
    impactBlock(r),
    r.impact ? block('Predict', 'When will a crew get there?', crewAnswer(r.impact),
      h('p', { class: 'muted small' }, 'Based on simulated crews, their current queue and the distance. A demo assumption, not a real dispatch.')) : null,
    h('div', { class: 'next' }, h('strong', {}, 'What happens next'),
      h('ol', {}, h('li', {}, h('b', {}, 'Predict: '), 'we estimate when it could be fixed.'), h('li', {}, h('b', {}, 'Inform: '), 'you see updates as they happen.'), h('li', {}, h('b', {}, 'Verify: '), 'you tell us if it is really fixed.'))),
    h('div', { class: 'actions' },
      h('button', { class: 'primary', onclick: () => { $('result').hidden = true; show('track'); openDetail(r.id); } }, 'See my report'),
      h('button', { class: 'ghost', onclick: () => { $('result').hidden = true; show('report'); } }, 'New report'))));
  $('report').hidden = true; $('tracking').hidden = true; box.hidden = false; setStage('result'); window.scrollTo({ top: 0 });
}

/* ---------- my reports ---------- */
async function loadAll() {
  const results = await Promise.allSettled(ids.map(id => api('reports/' + id)));
  results.forEach((res, i) => { if (res.status === 'fulfilled') cache[ids[i]] = res.value; });
  return results.some(x => x.status === 'rejected');
}
function updateBadge() {
  const n = ids.filter(id => cache[id] && needsFeedback(cache[id])).length, b = $('badge');
  b.hidden = n === 0; b.textContent = n; b.setAttribute('aria-label', n + ' report' + (n === 1 ? '' : 's') + ' waiting for your answer');
}

function renderList() {
  const list = $('list'); list.replaceChildren();
  if (!ids.length) {
    list.append(h('div', { class: 'empty' }, h('div', { class: 'big-ico', 'aria-hidden': 'true' }, '📭'), h('h3', {}, 'No reports yet'), h('p', { class: 'muted' }, 'Reports you send from this device show up here.'), h('button', { class: 'primary', onclick: () => show('report') }, 'Report a problem')));
    return;
  }
  for (const r of ids.map(id => cache[id]).filter(Boolean)) {
    list.append(h('button', { class: 'card fade', onclick: () => openDetail(r.id) },
      h('div', { class: 'top' }, h('span', { class: 'ico', 'aria-hidden': 'true' }, ICON[r.service] || '📍'),
        h('div', { style: 'flex:1;min-width:0' }, h('div', { class: 'title' }, r.description), h('div', { class: 'sub' }, r.kind || 'Waiting for review')),
        statusChip(r.status)),
      needsFeedback(r) ? h('div', { class: 'callout warn' }, 'Was it fixed? Tap to answer.') : null));
  }
}

async function refresh() {
  if (!ids.length) { if (tab === 'track' && !openId) renderList(); return; }
  let failed = false;
  try { failed = await loadAll(); } catch (e) { failed = true; }
  updateBadge();
  if (tab !== 'track') return;
  if (openId) { const r = cache[openId]; if (r && signature(r) !== lastSignature) renderDetail(r); }
  else renderList();
  $('updated').textContent = failed ? 'Offline. Showing last known status.' : 'Updated ' + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
const signature = r => JSON.stringify([r.status, r.updates.length, r.feedback, r.estimate, r.impact && [r.impact.score, r.impact.reports, r.impact.arrival_min]]);

/* ---------- one report: predict, inform, verify, learn ---------- */
function openDetail(id) {
  openId = id; rating = 0; $('listview').hidden = true; $('detail').hidden = false;
  if (cache[id]) renderDetail(cache[id]);
  api('reports/' + id).then(r => { cache[id] = r; if (openId === id) renderDetail(r); }).catch(e => toast(e.message, 'error'));
}

function renderDetail(r) {
  lastSignature = signature(r);
  setStage(r.feedback ? 'learn' : needsFeedback(r) ? 'verify' : 'detail');
  const d = $('detail'), idx = stageIndex(r), reopened = r.status === 'Follow-up';
  const upd = async status => {
    if (status === 'Verified' && !confirm('Confirm simulated repair verification?')) return;
    try { cache[r.id] = await api('reports/' + r.id + '/update', { status, verified: status === 'Verified' }); renderDetail(cache[r.id]); updateBadge(); toast('Status: ' + status); }
    catch (e) { toast(e.message, 'error'); }
  };
  const older = r.updates.slice(0, -1).reverse();

  d.replaceChildren(h('div', { class: 'fade' },
    h('button', { class: 'ghost', onclick: () => { openId = null; d.hidden = true; $('listview').hidden = false; setStage('list'); renderList(); } }, '← All reports'),
    h('div', { class: 'row between top-gap' }, h('h2', { style: 'flex:1' }, r.description), statusChip(r.status)),
    h('p', { class: 'muted' }, (ICON[r.service] || '') + ' ' + (r.kind || 'Waiting for review') + ' · ' + r.location + ' · ' + (r.kind ? r.department : 'A person will route it')),
    reopened ? h('div', { class: 'callout bad' }, 'You told us this was not fixed, so the report was reopened.') : null,
    r.safety && r.safety.emergency ? dangerBox(r.safety) : null,

    impactBlock(r),

    block('Predict', 'When will a crew get there?',
      crewAnswer(r.impact),
      h('p', { class: 'muted small' }, 'Based on simulated crews, their current queue and the distance. A demo assumption, not a real dispatch.')),

    block('Predict', 'How long do repairs like this usually take?',
      r.estimate
        ? h('p', { class: 'answer' }, minutes(r.estimate[0]) + ' to ' + minutes(r.estimate[1]))
        : h('p', { class: 'answer soft' }, 'No reliable estimate yet'),
      h('p', { class: 'muted small' }, r.estimate ? 'Counted from when you reported. Based on ' + (r.estimate_source || 'past repairs') + '. Most similar past requests closed in this range; it is not a promise.' : 'We only give an estimate when we have enough evidence. It appears after the report is assessed.')),

    block('Inform', 'What is happening now?',
      h('ol', { class: 'steps' }, STAGES.map((s, i) => h('li', { class: !reopened && i < idx ? 'done' : !reopened && i === idx ? 'now' : '', 'aria-current': !reopened && i === idx ? 'step' : null }, s,
        !reopened && i === idx ? h('div', { class: 'stephelp' }, STAGE_TEXT[s]) : null))),
      h('p', { class: 'latest' }, r.updates[r.updates.length - 1]),
      older.length ? h('details', { class: 'plain' }, h('summary', {}, 'Earlier updates (' + older.length + ')'), h('ul', { class: 'feed' }, older.map(u => h('li', {}, u)))) : null),

    needsFeedback(r) ? feedbackForm(r) : null,
    r.feedback ? block('Learn', 'Thank you',
      h('p', {}, 'You rated this ' + r.feedback.rating + ' out of 5 and said ' + (r.feedback.resolved ? 'it is fixed.' : 'it is still a problem.')),
      h('p', { class: 'muted small' }, 'Your answer is saved so the service team can see how well repairs worked.')) : null,

    h('details', {}, h('summary', {}, 'Demo controls: act as the repair team'),
      h('p', { class: 'muted small' }, 'For presenting the demo only. In real use, the service team sets these.'),
      h('div', { class: 'ops' }, STAGES.slice(1).map(s => h('button', { disabled: reopened ? false : STAGES.indexOf(s) < idx, onclick: () => upd(s) }, s))))));
}

function feedbackForm(r) {
  const comment = h('textarea', { rows: '2', placeholder: 'Anything else? (optional)', 'aria-label': 'Comment', maxlength: '1000' });
  const stars = h('div', { class: 'stars', role: 'group', 'aria-label': 'How well did we handle this?' });
  const paint = () => [...stars.children].forEach((b, i) => b.setAttribute('aria-pressed', String(i < rating)));
  for (let i = 1; i <= 5; i++) stars.append(h('button', { type: 'button', 'aria-label': i + ' star' + (i > 1 ? 's' : ''), onclick: () => { rating = i; paint(); } }, '★'));
  const send = async (resolved, btn) => {
    if (!rating) { toast('Please tap a star rating first.', 'error'); return; }
    try {
      cache[r.id] = await busy(btn, 'Sending…', () => api('reports/' + r.id + '/feedback', { resolved, rating, comment: comment.value }));
      renderDetail(cache[r.id]); updateBadge(); toast(resolved ? 'Thanks for confirming.' : 'We reopened your report.');
    } catch (e) { toast(e.message, 'error'); }
  };
  const yes = h('button', { class: 'primary', onclick: () => send(true, yes) }, 'Yes, it is fixed');
  const no = h('button', { class: 'danger', onclick: () => send(false, no) }, 'No, still a problem');
  return block('Verify', 'Is your problem fixed?',
    h('p', { class: 'muted small' }, 'The repair team marked it done. Only you can say if it worked.'),
    h('div', { class: 'top-gap-s' }, h('div', { class: 'small' }, 'How well did we handle this?'), stars), comment,
    h('div', { class: 'actions' }, yes, no));
}

/* ---------- start ---------- */
show('report');
refresh();
setInterval(() => { if (!document.hidden) refresh(); }, 10000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
