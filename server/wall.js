// Phone page for the Kindle wall. Talks to the Pi (wall/api, wall/act); the Pi draws the pictures.
const $ = (i) => document.getElementById(i);
let S = null, skew = 0, prog = false, quiet = null, shown = '';

async function call(body, tell) {
  say('Sending…', 8000);
  try {
    const r = await fetch('wall/act', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!r.ok) { say('Not done. Try again'); return false; }
    await load();
    if (tell !== false) say(S.waiting ? 'Sent ✓ The Kindle checks every ~20 s, then redraws' : 'Done ✓');
    return true;
  } catch (e) { say('No connection'); return false; }
}
async function load() {
  try {
    const r = await fetch('wall/api', { cache: 'no-store' });
    if (!r.ok) return;
    S = await r.json();
    skew = S.now - Date.now() / 1000;
    paint();
  } catch (e) { $('seen').textContent = 'Offline'; }
}
function say(t, ms = 2600) {
  $('msg').textContent = t; $('msg').classList.add('on');
  clearTimeout(quiet); quiet = setTimeout(() => $('msg').classList.remove('on'), ms);
}
const names = () => Object.fromEntries(S.views.map((v) => [v.id, v.name]));
const visible = () => S.views.filter((v) => !S.hidden.includes(v.id));
const empty = (id) => S.views.find((v) => v.id === id).empty;
const thumb = (id) => `wall/pic/${id}.png?v=${S.ck}${empty(id) ? '&example' : ''}`;
const clock = (s) => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');

let wasWaiting = false;
function paint() {
  const away = S.view !== 'home';
  $('title').textContent = names()[S.view];
  $('keepbox').style.display = away ? 'flex' : 'none';
  $('sw').classList.toggle('on', away && S.until > 0);
  tickBack();
  const quietKindle = S.seen > 90;
  $('state').className = 'state' + (S.waiting ? ' w' : '');
  $('state').textContent = S.waiting ? 'Updating…' : quietKindle ? `Kindle quiet ${Math.round(S.seen / 60)} min` : 'Showing now ✓';
  $('wait').classList.toggle('on', S.waiting);
  if (S.waiting) {
    $('waitt').textContent = S.since > 90 ? 'The Kindle is slow or off. It will update when it is back.' : `Waiting for the Kindle (${S.since} s). It checks about every 20 s, then redraws.`;
    $('pbi').style.width = Math.min(100, (S.since / 45) * 100) + '%';
  }
  if (wasWaiting && !S.waiting) say('Kindle updated ✓');
  wasWaiting = S.waiting;
  $('seen').textContent = S.seen < 90 ? `Live · ${S.seen} s` : `Quiet · ${Math.round(S.seen / 60)} min`;
  $('pill').style.opacity = S.seen < 90 ? 1 : .6;
  cards(); setup(); doTab();
}
function tickBack() {
  if (!S || S.view === 'home') return;
  const left = Math.round(S.until - (Date.now() / 1000 + skew));
  $('back').textContent = !S.until ? 'Stays here until you change it' : left > 0 ? 'Back to Home in ' + clock(left) : 'Going back to Home…';
  if (S.until && left < -3) load();
}
setInterval(tickBack, 1000);
setInterval(() => load(), 15000);
setInterval(() => { if (S && S.waiting) load(); }, 3000);

function cards() {
  const list = visible(), key = list.map((v) => v.id + v.empty).join() + S.ck;
  if (key !== shown) {
    shown = key;
    $('track').innerHTML = list.map((v) => `<div class="wc" data-k="${v.id}"><div class="thumb"><img alt="" src="${thumb(v.id)}"></div><h3>${v.name}${v.empty ? '<span class="tag t-new">EXAMPLE</span>' : ''}</h3><button class="show"></button></div>`).join('');
    $('dots').innerHTML = list.map(() => '<i></i>').join('');
  }
  document.querySelectorAll('.wc').forEach((c) => {
    const on = c.dataset.k === S.view;
    c.classList.toggle('on', on);
    c.querySelector('.show').innerHTML = on ? '<svg viewBox="0 0 24 24"><path d="M5 12l5 5 9-10"/></svg>On the Kindle' : '<svg viewBox="0 0 24 24"><path d="M7 4l13 8-13 8z"/></svg>Show on Kindle';
  });
  [...$('dots').children].forEach((d, i) => d.classList.toggle('on', list[i] && list[i].id === S.view));
}
function center(id) {
  const c = document.querySelector(`.wc[data-k="${id}"]`);
  if (!c) return;
  prog = true; c.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }); setTimeout(() => (prog = false), 700);
}
async function pick(id, back) {
  if (await call({ action: 'show', view: id, back: !!back })) center(id);
}
$('track').onclick = (e) => { const c = e.target.closest('.wc'); if (c && c.dataset.k !== S.view) pick(c.dataset.k); };
const step = () => (document.querySelector('.wc') ? document.querySelector('.wc').offsetWidth + 12 : 200);
$('pv').onclick = () => $('track').scrollBy({ left: -step(), behavior: 'smooth' });
$('nx').onclick = () => $('track').scrollBy({ left: step(), behavior: 'smooth' });
let settle = null;
$('track').onscroll = () => {
  if (prog) return;
  clearTimeout(settle);
  settle = setTimeout(() => {
    const list = visible(), i = Math.min(list.length - 1, Math.max(0, Math.round($('track').scrollLeft / step())));
    if (list[i] && list[i].id !== S.view) pick(list[i].id);
  }, 260);
};
$('sw').onclick = () => pick(S.view, !$('sw').classList.contains('on'));
document.querySelectorAll('.acts [data-act]').forEach((b) => (b.onclick = async () => { await call({ action: b.dataset.act }, false) && say(b.dataset.say); }));

// leave
const sheet = (v) => $('sheet').classList.toggle('on', v);
$('leave').onclick = () => sheet(true); $('pill').onclick = () => sheet(true); $('no').onclick = () => sheet(false);
$('yes').onclick = async () => { sheet(false); if (await call({ action: 'exit' })) $('gone').classList.add('on'); };
$('back2').onclick = () => $('gone').classList.remove('on');

// tabs
document.querySelectorAll('.dock button').forEach((b, i) => (b.onclick = () => {
  document.querySelectorAll('.dock button').forEach((x) => x.classList.toggle('on', x === b));
  $('glow').style.transform = `translateX(${i * 100}%)`;
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('on', t.id === 't-' + b.dataset.t));
}));

// do
let sender = 'Murilo', owner = 'Murilo';
const seg = (id, fn) => ($(id).onclick = (e) => { const b = e.target.closest('button'); if (!b) return; [...$(id).children].forEach((x) => x.classList.toggle('on', x === b)); fn(b); });
seg('from', (b) => (sender = b.textContent.replace('From ', '')));
seg('tdo', (b) => (owner = b.textContent.replace('For ', '')));
$('nchips').onclick = (e) => { const b = e.target.closest('button'); if (b) $('note').value = b.textContent; };
$('nsend').onclick = async () => { const v = $('note').value.trim(); if (!v) return say('Type a note first'); if (await call({ action: 'note', text: v, from: sender })) say('Note sent to the wall'); };
$('nclear').onclick = async () => { $('note').value = ''; if (await call({ action: 'note_clear' })) say('Message removed'); };
$('tda').onclick = async () => { const v = $('tdn').value.trim(); if (!v) return say('Type a to-do first'); if (await call({ action: 'todo_add', text: v, owner })) { $('tdn').value = ''; say('Added to the wall list'); } };
$('tdc').onclick = async () => { if (await call({ action: 'todo_clear' })) say('Done items cleared'); };
$('tds').onclick = async (e) => { const r = e.target.closest('.tk'); if (r && await call({ action: 'todo_toggle', index: +r.dataset.i })) say('Wall list updated'); };
function doTab() {
  $('noteState').textContent = S.note.text ? 'on the wall' : 'empty';
  $('tds').innerHTML = S.todos.map((t, i) => `<div class="tk ${t.done ? 'd' : ''}" data-i="${i}"><i>${t.done ? '✓' : ''}</i><span></span><em style="margin-left:auto;font-style:normal;color:var(--dim);font-size:12px">${t.o}</em></div>`).join('') || '<span>No to-dos yet</span>';
  document.querySelectorAll('#tds .tk span').forEach((s, i) => (s.textContent = S.todos[i].t));
}

// setup
function setup() {
  const key = 'w' + S.hidden.join() + S.ck;
  if ($('wlist').dataset.k !== key) {
    $('wlist').dataset.k = key;
    $('wlist').innerHTML = S.views.filter((v) => v.id !== 'home').map((v) => `<div class="row"><div class="mini"><img alt="" src="${thumb(v.id)}"></div><div class="n"><b>${v.name}</b></div><div class="sw ${S.hidden.includes(v.id) ? '' : 'on'}" data-k="${v.id}" role="switch" tabindex="0"></div></div>`).join('');
  }
  [...$('seg1').children].forEach((b) => b.classList.toggle('on', +b.dataset.m === S.peek));
  if (document.activeElement !== $('cl')) $('cl').value = S.count.label;
  if (document.activeElement !== $('cd')) $('cd').value = S.count.date;
}
$('wlist').onclick = (e) => {
  const s = e.target.closest('.sw'); if (!s) return;
  const hidden = new Set(S.hidden); hidden.has(s.dataset.k) ? hidden.delete(s.dataset.k) : hidden.add(s.dataset.k);
  call({ action: 'settings', hidden: [...hidden] });
};
$('seg1').onclick = (e) => { const b = e.target.closest('button'); if (b) call({ action: 'settings', peek: +b.dataset.m }); };
$('cs').onclick = async () => { if (await call({ action: 'settings', count: { label: $('cl').value, date: $('cd').value } })) say('Countdown saved'); };

load();
