import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

class Element {
  children = [];
  events = new Map();
  textContent = '';
  disabled = true;
  set value(value) { this.current = value; }
  get value() { return this.current ?? this.children[0]?.value ?? ''; }
  constructor(tag = '', text = '', value) {
    this.tag = tag; this.textContent = text; if (value !== undefined) this.value = value;
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; this.current = undefined; }
  addEventListener(name, fn) { this.events.set(name, fn); }
  emit(name) { return this.events.get(name)?.(); }
}
const root = new URL('../', import.meta.url);
function fixture(missing = '') {
  const ids = new Map();
  for (const name of ['category','variation','output','launcher-status','generate','copy','download','voltage',
    'capacity','power','controller','finish','notes','cards','filterCat','search','gallery-status','logo']) {
    ids.set(name, new Element(name));
  }
  const quality = new Element('input', '', 'quality'); quality.checked = true;
  Object.assign(globalThis, {
    Option: class extends Element { constructor(label, value) { super('option', label, value); } },
    document: { getElementById: id => ids.get(id), createElement: tag => new Element(tag),
      querySelectorAll: query => query.endsWith(':checked') && !quality.checked ? [] : [quality],
      documentElement: { style: { setProperty() {} } } },
    localStorage: { getItem: () => '{' },
    fetch: async path => path === missing ? new Response('', { status: 404 }) :
      new Response(await readFile(new URL(path, root)), { status: 200 }),
  });
  return { get: id => ids.get(id), quality };
}

test('shipped documents reference real case-sensitive assets', async () => {
  for (const page of ['index.html', 'gallery.html', 'tests/smoke.html']) {
    const url = new URL(page, root);
    const html = await readFile(url, 'utf8');
    for (const [, value] of html.matchAll(/(?:href|src)="([^"]+)"/g)) {
      if (!value.startsWith('https:')) await readFile(new URL(value, url));
    }
  }
});

test('launcher boots, regenerates selections and handles input/descriptor changes', async () => {
  const {get, quality} = fixture();
  await import('../app.js?normal');
  assert.equal(get('generate').disabled, false);
  assert.match(get('output').value, /electric touring trike/);
  get('voltage').value = '72'; get('voltage').emit('input');
  assert.match(get('output').value, /72V/);
  quality.checked = false; quality.emit('change');
  assert.doesNotMatch(get('output').value, /clean topology/);
  get('voltage').value = '';
  get('category').value = 'Compact Mobility'; get('category').emit('change');
  assert.match(get('output').value, /urban mobility/);
  assert.doesNotMatch(get('output').value, /72V/);
});

test('launcher fails visibly with controls disabled when the catalog is unavailable', async () => {
  const {get} = fixture('./templates.json');
  await import('../app.js?missing');
  assert.equal(get('generate').disabled, true);
  assert.match(get('launcher-status').textContent, /HTTP 404/);
});

test('gallery renders and filters the shipped sample', async () => {
  const {get} = fixture();
  await import('../gallery.js?normal');
  assert.equal(get('cards').children[0].children[0].children[0].textContent, 'Sport Trike in Midnight Blue');
  get('search').value = 'nonmatching'; get('search').emit('input');
  assert.equal(get('cards').children.length, 0);
  assert.match(get('gallery-status').textContent, /No renders/);
  get('search').value = 'midnight blue'; get('search').emit('input');
  assert.equal(get('cards').children.length, 1);
});

test('only well-formed HTTPS asset URLs are used', async () => {
  const { httpsUrl } = await import('../site-data.js');
  assert.equal(httpsUrl('https://example.com/render.jpg'), 'https://example.com/render.jpg');
  assert.equal(httpsUrl('http://example.com/render.jpg'), null);
  assert.equal(httpsUrl('not a URL'), null);
  assert.equal(httpsUrl(''), null);
});
