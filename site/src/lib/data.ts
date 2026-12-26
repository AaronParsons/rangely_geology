import sitesFC from '../data/sites.geojson?raw';
import toursFC from '../data/tours.geojson?raw';

export type Site = {
  id: string; name: string; status: string; summary: string; description: string;
  themes: string[]; formations: string[]; age: string;
  access: { road?: string; notes?: string }; links: { label: string; url: string }[];
  sources: string[]; verify: string[]; approximate_location: boolean; coord_method: string;
  highway: { state: string; highway: string; milepost: number } | null;
  land: { agency_code?: string; agency?: string; unit?: string | null } | null;
  blm_acec: string[];
  mapped_geology: { source: string; name: string; age: string; lith: string }[];
  lon: number; lat: number;
};
export type Tour = {
  id: string; name: string; status: string; summary: string; duration: string; services: string;
  stops: string[]; highway_miles_one_way: number; lines: number[][][];
};

export const sitesGeoJSON = JSON.parse(sitesFC);
export const toursGeoJSON = JSON.parse(toursFC);

export const sites: Site[] = sitesGeoJSON.features.map((f: any) => ({
  ...f.properties, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1],
}));
export const tours: Tour[] = toursGeoJSON.features.map((f: any) => ({
  ...f.properties, lines: f.geometry.coordinates,
}));
export const siteById = Object.fromEntries(sites.map((s) => [s.id, s]));

export const THEME_LABELS: Record<string, string> = {
  stratigraphy: 'Rock layers', fossils: 'Fossils', structure: 'Folds & faults', landforms: 'Landforms',
  energy: 'Energy & mining', cultural: 'Rock art & history', scenic: 'Scenic views', recreation: 'Recreation',
  history: 'History', volcanic: 'Volcanic', minerals: 'Minerals',
};

/** Plain-language land rules by managing agency. Wording to be reviewed with BLM/NPS (PLAN.md §4). */
export function landRules(s: Site): string[] {
  const code = s.land?.agency_code ?? '';
  const rules: string[] = [];
  if (code === 'BLM') {
    rules.push('Public land managed by the Bureau of Land Management.');
    rules.push('Collecting vertebrate fossils (bones, teeth, tracks) and any artifacts is illegal. Small amounts of common invertebrate and plant fossils and rocks may be collected for personal use. Check current rules first.');
  } else if (code === 'NPS') {
    rules.push('National Park Service land: no collecting of rocks, fossils, plants or artifacts.');
  } else if (code === 'PVT' || code === '') {
    rules.push('This point is on or near private land. Enjoy it from the public road or a signed public area, and do not enter fenced land or oil-field leases.');
  } else {
    rules.push(`Managed by ${s.land?.agency ?? 'a public agency'}. Check its rules before collecting anything.`);
  }
  for (const a of s.blm_acec) rules.push(`Inside the ${a} (Area of Critical Environmental Concern): special protections apply.`);
  if (s.themes.includes('cultural')) rules.push('Rock art is fragile and irreplaceable. Look, photograph, never touch.');
  return rules;
}

export const directionsUrl = (s: Site) =>
  `https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}`;
