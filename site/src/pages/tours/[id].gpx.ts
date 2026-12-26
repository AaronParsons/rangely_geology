import type { APIRoute } from 'astro';
import { tours, siteById } from '../../lib/data';

export function getStaticPaths() {
  return tours.map((t) => ({ params: { id: t.id } }));
}

const x = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

export const GET: APIRoute = ({ params }) => {
  const t = tours.find((t) => t.id === params.id)!;
  const wpts = t.stops.map((id) => siteById[id]).filter(Boolean).map((s) =>
    `  <wpt lat="${s.lat}" lon="${s.lon}"><name>${x(s.name)}</name><desc>${x(s.summary)}</desc></wpt>`).join('\n');
  const segs = t.lines.map((line) =>
    `    <trkseg>\n${line.map(([lon, lat]) => `      <trkpt lat="${lat}" lon="${lon}"/>`).join('\n')}\n    </trkseg>`).join('\n');
  const gpx = `<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="Rangely Geology Trails" xmlns="http://www.topografix.com/GPX/1/1">
  <metadata><name>${x(t.name)}</name></metadata>
${wpts}
  <trk><name>${x(t.name)}</name>
${segs}
  </trk>
</gpx>
`;
  return new Response(gpx, { headers: { 'Content-Type': 'application/gpx+xml' } });
};
