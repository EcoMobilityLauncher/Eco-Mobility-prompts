export async function readJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Could not load ${path} (HTTP ${response.status}).`);
  return response.json();
}

export function httpsUrl(value) {
  if (typeof value !== 'string' || !value.trim()) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

export async function applyBranding(logo) {
  const settings = await readJson('./branding.json').catch(() => ({}));
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem('eco_branding') ?? '{}') ?? {};
  } catch {
    // Absent, disabled or malformed local storage never blocks startup.
  }
  const branding = { ...settings, ...saved };
  for (const [field, property] of [['brandColor', '--brand'], ['accentColor', '--accent']]) {
    const value = branding[field];
    if (typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)) {
      document.documentElement.style.setProperty(property, value);
    }
  }
  const url = httpsUrl(branding.logo);
  if (logo && url) {
    logo.src = url;
    logo.hidden = false;
  }
}
