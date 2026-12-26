// @ts-check
import { defineConfig } from 'astro/config';

// SITE_URL / BASE_PATH let the same build deploy to a custom domain or a sub-path
// (e.g. GitHub Pages at /rangely_geology/).
export default defineConfig({
  site: process.env.SITE_URL || 'http://localhost:4321',
  base: process.env.BASE_PATH || '/',
  output: 'static',
  trailingSlash: 'ignore',
  vite: { worker: { format: 'es' } },
});
