import { applyBranding, httpsUrl, readJson } from './site-data.js';

const cards = document.getElementById('cards');
const category = document.getElementById('filterCat');
const search = document.getElementById('search');
const status = document.getElementById('gallery-status');

function element(type, content) {
  const node = document.createElement(type);
  if (content) node.textContent = content;
  return node;
}

function createCard(item) {
  const card = element('article');
  card.className = 'card';
  const imageUrl = httpsUrl(item.image);
  if (imageUrl) {
    const image = element('img');
    image.src = imageUrl;
    image.alt = item.title;
    image.loading = 'lazy';
    image.referrerPolicy = 'no-referrer';
    card.append(image);
  }
  const meta = element('div');
  meta.className = 'meta';
  meta.append(element('h3', item.title), element('p', `Category: ${item.category} • Template: ${item.template ?? 'Not listed'}`),
    element('p', `Author: ${item.author || 'Anonymous'}`));
  if (item.notes) meta.append(element('p', item.notes));
  const sourceUrl = httpsUrl(item.link);
  if (sourceUrl) {
    const link = element('a', 'Source');
    link.href = sourceUrl;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    meta.append(link);
  }
  card.append(meta);
  return card;
}

applyBranding(document.getElementById('logo'));
try {
  const data = await readJson('./gallery.json');
  if (!Array.isArray(data)) throw new Error('Invalid gallery catalog.');
  const items = data.filter(item => typeof item?.title === 'string' && typeof item.category === 'string');
  const categories = [...new Set(items.map(item => item.category))].sort();
  category.replaceChildren(new Option('All', 'all'), ...categories.map((name, index) => new Option(name, String(index))));
  function render() {
    const selected = category.value;
    const query = search.value.trim().toLowerCase();
    const matches = items.filter(item => (selected === 'all' || item.category === categories[Number(selected)])
      && [item.title, item.author, item.template, item.notes].some(value => String(value ?? '').toLowerCase().includes(query)));
    cards.replaceChildren(...matches.map(createCard));
    status.textContent = matches.length ? '' : 'No renders match your filters.';
  }
  category.addEventListener('change', render);
  search.addEventListener('input', render);
  render();
} catch (error) {
  status.textContent = `Gallery unavailable. ${error.message}`;
}
