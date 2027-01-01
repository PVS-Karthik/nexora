import fs from 'node:fs';
import path from 'node:path';

const distDir = path.resolve('dist');
const indexHtml = path.join(distDir, 'index.html');
if (!fs.existsSync(indexHtml)) {
  throw new Error('dist/index.html not found');
}

const routes = [
  'login',
  'register',
  'businesses',
  'datasets',
  'consumer',
  'competitors',
  'predictive',
  'marketing',
  'financial',
  'decisions',
  'chat',
  'reports',
  'settings',
  'global/discover',
  'global/activity',
  'global/compare',
  'global/watchlists',
  'global/providers',
];

for (const route of routes) {
  const dir = path.join(distDir, route);
  fs.mkdirSync(dir, { recursive: true });
  fs.copyFileSync(indexHtml, path.join(dir, 'index.html'));
}
// GitHub Pages SPA fallback (handles dynamic /global/companies/:id too)
fs.copyFileSync(indexHtml, path.join(distDir, '404.html'));
console.log(`Generated ${routes.length} SPA route fallbacks + 404.html`);
