import { applyBranding, readJson } from "./site-data.js";

const DESCRIPTORS = {
  materials: " Realistic materials: powder-coated steel, bead-blasted aluminum, satin ABS plastics, matte polycarbonate lenses, synthetic leather, braided cables. Visible stainless cap screws, nyloc nuts, rivnuts, dzus fasteners where appropriate.",
  wiring: " Show HV orange conduits, braided phase leads, Deutsch/XT90/Anderson connectors with silicone boots, cable clamps and grommets. Add safety decals, QR service labels, embossed branding.",
  textures: " Subtle manufacturing marks: light scratches, brushed grain, extrusion seams, TIG weld coloring, faint road dust in crevices.",
  lighting: " Clean white cyclorama studio, soft three-point lighting, mild floor reflection, HDR highlights, controlled shadow falloff.",
  cameras: " Primary 3/4 front-left view; also provide top-down, side profile, rear 3/4, and a macro detail of powertrain/battery/controls.",
  exploded: " Include an exploded-view variant separating body panels, battery tray, motor, controllers, suspension, and fasteners along aligned axes with clear spacing.",
  colorways: " Colorways: (1) satin graphite + eco-green accent, (2) matte desert khaki + black hardware, (3) metallic midnight blue + neon green pinstripe.",
  quality: " Photorealistic, clean topology, watertight geometry, high-detail normals; avoid stylization; prioritize manufacturable realism."
};

const byId = id => document.getElementById(id);
const category = byId('category');
const variation = byId('variation');
const output = byId('output');
const status = byId('launcher-status');
const buttons = ['generate', 'copy', 'download'].map(byId);
let templates = new Map();

function option(label, value) {
  return new Option(label, value);
}

function selectVariations() {
  const entries = templates.get(category.value) ?? [];
  variation.replaceChildren(...entries.map((entry, index) => option(entry.name, String(index))));
  updatePrompt();
}

function updatePrompt() {
  const entry = templates.get(category.value)?.[Number(variation.value)];
  if (!entry) return;
  const value = id => byId(id).value.trim();
  const specs = [
    ['voltage', v => `${v}V`], ['capacity', v => `${v}Ah`], ['power', v => `${v} kW motor`],
    ['controller', v => `controller: ${v}`], ['finish', v => `finish: ${v}`],
  ].flatMap(([id, format]) => value(id) ? [format(value(id))] : []);
  const descriptors = [...document.querySelectorAll('input.desc:checked')]
    .map(item => DESCRIPTORS[item.value] ?? '').join('');
  output.value = entry.prompt
    + (specs.length ? ` Additional specs: ${specs.join(', ')}.` : '')
    + (value('notes') ? ` Notes: ${value('notes')}.` : '') + descriptors;
}

category.addEventListener('change', selectVariations);
variation.addEventListener('change', updatePrompt);
for (const id of ['voltage', 'capacity', 'power', 'controller', 'finish', 'notes']) {
  byId(id).addEventListener('input', updatePrompt);
}
for (const item of document.querySelectorAll('input.desc')) item.addEventListener('change', updatePrompt);
byId('generate').addEventListener('click', updatePrompt);
byId('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(output.value);
    status.textContent = 'Prompt copied.';
  } catch {
    output.focus();
    output.select();
    status.textContent = 'Clipboard unavailable. Copy the selected prompt manually.';
  }
});
byId('download').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([output.value], { type: 'text/plain' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'meshy_prompt.txt';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

applyBranding();
try {
  const data = await readJson('./templates.json');
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('Invalid template catalog.');
  templates = new Map(Object.entries(data).flatMap(([name, entries]) => {
    if (!name.trim() || !Array.isArray(entries)) return [];
    const valid = entries.filter(entry => typeof entry?.name === 'string' && entry.name.trim()
      && typeof entry.prompt === 'string' && entry.prompt.trim());
    return valid.length ? [[name, valid]] : [];
  }));
  if (!templates.size) throw new Error('The template catalog is empty.');
  category.replaceChildren(...[...templates.keys()].map(name => option(name, name)));
  selectVariations();
  for (const button of buttons) button.disabled = false;
  status.textContent = '';
} catch (error) {
  status.textContent = `Prompt templates unavailable. ${error.message}`;
}
