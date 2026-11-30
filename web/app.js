const $ = id => document.getElementById(id);

// Elements are built with textContent, so web or model text is never run as HTML.
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function section(title, ...children) {
  const box = el('section');
  box.append(el('h2', title), ...children);
  return box;
}

function list(items, render) {
  const ul = el('ul');
  items.forEach(item => ul.append(render(item)));
  return ul;
}

function finding(item) {
  const li = el('li', item.text + ' ');
  const refs = item.source_ids.map(i => `[${i}]`).join(' ');
  li.append(el('span', refs || '(no direct source)', 'refs'));
  return li;
}

function opportunity(item) {
  const li = el('li');
  li.append(el('strong', item.title), el('span', `${item.impact} impact`, 'badge'),
    el('div', item.description), el('div', `Addresses: ${item.addresses}`, 'muted'));
  return li;
}

function source(item) {
  const li = el('li', `[${item.id}] `);
  if (/^https?:\/\//i.test(item.url)) {
    const link = el('a', item.title);
    Object.assign(link, { href: item.url, target: '_blank', rel: 'noopener noreferrer' });
    li.append(link);
  } else {
    li.append(item.title);
  }
  return li;
}

function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  Object.assign(el('a'), { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function show(result) {
  const r = result.report;
  const header = section(r.company_name, el('p', r.identification_note, 'muted'));
  result.warnings.forEach(w => header.append(el('p', w, 'notice')));

  const copy = el('button', 'Copy pitch');
  copy.type = 'button';
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(r.pitch); copy.textContent = 'Copied'; }
    catch { copy.textContent = 'Select the text to copy'; }
  };
  const md = el('button', 'Download Markdown');
  md.onclick = () => download('report.md', result.markdown, 'text/markdown');
  const json = el('button', 'Download JSON');
  json.onclick = () => download('report.json', JSON.stringify(result, null, 2), 'application/json');

  $('report').replaceChildren(header,
    section('Company overview', list(r.overview, finding)),
    section('Business information', list(r.business, finding)),
    section('Challenges', list(r.challenges, finding)),
    section('AI opportunities (suggestions)', list(r.ai_opportunities, opportunity)),
    section('Personalized pitch', el('p', r.pitch, 'pitch'), copy),
    section('Sources', list(result.sources, source)),
    md, json);
  $('report').hidden = false;
}

$('form').addEventListener('submit', async event => {
  event.preventDefault();
  $('submit').disabled = true;
  $('report').hidden = true;
  const started = Date.now();
  const tick = () => $('status').textContent =
    `Researching... ${Math.round((Date.now() - started) / 1000)}s (this can take a few minutes)`;
  tick();
  const timer = setInterval(tick, 1000);
  try {
    const response = await fetch('/api/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        company: $('company').value, website: $('website').value, offering: $('offering').value
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${response.status})`);
    }
    show(data);
    clearInterval(timer);
    $('status').textContent = '';
  } catch (error) {
    clearInterval(timer);
    $('status').textContent = `Error: ${error.message}`;
  }
  $('submit').disabled = false;
});

fetch('/api/config').then(r => r.json()).then(c => $('demo').hidden = !c.demo).catch(() => {});
