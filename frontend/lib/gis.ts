import Papa from 'papaparse';
import type { MapDataResponse, MapFeature } from '@/types';

type Geometry = MapFeature['geometry'];
type Fields = Record<string, unknown>;
type Row = { fields: Fields; geometry?: Geometry };
export type Layer = { kind: 'geojson' | 'csv'; rows: Row[]; columns: string[]; metrics: string[]; source?: string };
export type Mapping = {
  mode: 'points' | 'states' | 'geometry' | 'join';
  csvKey: string; geoKey: string;
  lat: string; lon: string; state: string; label: string; metric: string;
};
export const stateSource = 'https://nwdp.nwic.gov.in/dataset/state-boundary/resource/f039e721-132c-4a24-9e5e-07af03064b4d';
export const colors = ['#edf8d8', '#c6ec99', '#87cb80', '#359460', '#075139'];
export const maxBytes = 8 * 1024 * 1024;
const maxRows = 10000;
const normalized = (v: unknown) => String(v ?? '').toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]/g, '');

function number(v: unknown, groups = true): number | null {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  if (typeof v !== 'string') return null;
  let s = v.trim();
  if (groups && /^[+-]?\d{1,3}(?:(?:,\d{3})+|(?:,\d{2})+,\d{3})(?:\.\d+)?$/.test(s)) {
    s = s.replace(/,/g, '');
  }
  if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s)) return null;
  return Number.isFinite(Number(s)) ? Number(s) : null;
}

function position(p: unknown): p is number[] {
  return Array.isArray(p) && p.length >= 2 && p.every(Number.isFinite)
    && Math.abs(p[0]) <= 180 && Math.abs(p[1]) <= 90;
}
function list(a: unknown, check: (x: unknown) => boolean, min = 1): a is unknown[] {
  return Array.isArray(a) && a.length >= min && a.every(check);
}
const line = (a: unknown) => list(a, position, 2);
function ring(a: unknown) {
  return list(a, position, 4) && JSON.stringify(a[0]) === JSON.stringify(a[a.length - 1]);
}
const polygon = (a: unknown) => list(a, ring);
function valid(g?: Geometry) {
  const c = g?.coordinates;
  switch (g?.type) {
    case 'Point': return position(c);
    case 'MultiPoint': return list(c, position);
    case 'LineString': return line(c);
    case 'MultiLineString': return list(c, line);
    case 'Polygon': return polygon(c);
    case 'MultiPolygon': return list(c, polygon);
    default: return false;
  }
}

function csvRows(text: string): Row[] {
  const rows: Row[] = [];
  let headers: string[] | undefined;
  Papa.parse<string[]>(text, {
    delimiter: ',', skipEmptyLines: 'greedy',
    step({ data, errors }, parser) {
      if (errors.length) throw new Error('Invalid CSV quotes near record ' + (rows.length + 1));
      if (!headers) {
        headers = data.map(h => h.trim());
        if (headers.some(h => !h) || new Set(headers.map(h => h.toLowerCase())).size !== headers.length)
          throw new Error('Give every CSV column a unique, nonempty name.');
        if (headers.length > 100) throw new Error('Choose up to 100 columns.');
      } else {
        if (data.length !== headers.length) throw new Error('Wrong field count in CSV record ' + (rows.length + 1));
        rows.push({ fields: Object.fromEntries(headers.map((key, i) => [key, data[i]])) });
        if (rows.length > maxRows) parser.abort();
      }
    },
  });
  return rows;
}

export function parseLayer(text: string, name: string): Layer {
  if (new Blob([text]).size > maxBytes) throw new Error('Choose a file up to 8 MB.');
  text = text.replace(/^\uFEFF/, '');
  let rows: Row[];
  let source: string | undefined;
  const csv = /\.csv$/i.test(name);
  if (csv) {
    rows = csvRows(text);
  } else {
    if (!/\.(geo)?json$/i.test(name)) throw new Error('Choose an extracted CSV or GeoJSON file.');
    let data;
    try { data = JSON.parse(text); } catch { throw new Error('Invalid GeoJSON syntax.'); }
    if (data?.crs && !/(?:EPSG[:/]+4326|CRS84)$/i.test(data.crs.properties?.name ?? ''))
      throw new Error('Reproject this layer to WGS84 (EPSG:4326) first.');
    const features = data?.type === 'Feature' ? [data] : data?.type === 'FeatureCollection' && data.features;
    if (!Array.isArray(features)) throw new Error('Choose a GeoJSON Feature or FeatureCollection.');
    if (typeof data.source === 'string') source = data.source;
    rows = features.map(f => ({
      fields: f?.properties && typeof f.properties === 'object' && !Array.isArray(f.properties) ? f.properties : {},
      geometry: f?.type === 'Feature' && valid(f.geometry)
        ? { type: f.geometry.type, coordinates: f.geometry.coordinates } : undefined,
    }));
  }
  if (!rows.length || rows.length > maxRows) throw new Error('Choose between 1 and 10,000 data records.');
  const columns = [...new Set(rows.flatMap(r => Object.keys(r.fields)))];
  if (columns.length > 100 || columns.some(k => !k.trim() || ['__proto__', 'constructor', 'prototype'].includes(k)))
    throw new Error('Use at most 100 named columns without reserved JavaScript keys.');
  const metrics = columns.filter(k => rows.some(r => number(r.fields[k]) !== null));
  return { kind: csv ? 'csv' : 'geojson', rows, columns, metrics, source };
}

export function defaults(layer: Layer): Mapping {
  const { columns, metrics, rows } = layer;
  const find = (pattern: RegExp) => columns.find(c => pattern.test(normalized(c))) || '';
  const lat = find(/^(lat|latitude|latitudedegrees|latitudedecimaldegrees|decimallatitude|latdd)$/);
  const lon = find(/^(long|lng|lon|longitude|longitudedegrees|longitudedecimaldegrees|decimallongitude|londd)$/);
  const state = find(/^(state|statename|stateut|stateorut|stateutname|statesuts|nameofstate|nameofstateut|statecode|stateid|stcode|stateabbreviation|statenameut)$/);
  const mode = layer.kind === 'geojson' ? 'geometry' : lat && lon || !state ? 'points' : 'states';
  const label = mode === 'states' ? state :
    columns.find(c => /^(name|label|.*name|village|district|state|basin|station|type|location|place|city)$/.test(normalized(c))
      && rows.filter(r => String(r.fields[c] ?? '').trim()).length >= rows.length / 2) || columns.find(c => !metrics.includes(c)) || '';
  const metric = metrics.find(c => ![lat, lon, state, label].includes(c)
    && !/(id|code|year|number|^sno|^slno|^serialno)$/.test(normalized(c))) || '';
  const csvKey = find(/(district|village|block|feature|basin|region|location)(id|code)$/) || label;
  return { mode, lat, lon, state, label, metric, csvKey, geoKey: '' };
}

// The NWIC file contains a few variant spellings. Never merge historical UT rows.
const aliases = new Map(Object.entries({
  andamanandnicobarisland: 'andamanandnicobarislands', arunanchalpradesh: 'arunachalpradesh',
  dadraandnagarhavellianddamananddiu: 'dadraandnagarhavelianddamananddiu',
  nctofdelhi: 'delhi', delhinct: 'delhi', delhinctof: 'delhi', nctdelhi: 'delhi',
  orissa: 'odisha', pondicherry: 'puducherry', uttaranchal: 'uttarakhand',
  chattisgarh: 'chhattisgarh', jandk: 'jammuandkashmir', telengana: 'telangana',
}));
function stateKey(raw: unknown) {
  if (!['string','number'].includes(typeof raw) || /[^a-z0-9 .&/()-]/i.test(String(raw))) return '';
  const key = normalized(raw);
  if (/^\d{1,2}$/.test(String(raw).trim())) return key.padStart(2, '0');
  if (/^\d+$/.test(key)) return '';
  return aliases.get(key) ?? key;
}

function joinKey(value: unknown) {
  return typeof value === 'string' || typeof value === 'number'
    ? String(value).trim().toLowerCase() : '';
}

export function buildMap(layer: Layer, config: Mapping, boundaries?: Layer) {
  const { mode, lat, lon, state, metric, label } = config;
  const join = mode === 'join' || mode === 'states';
  const key = mode === 'states' ? state : config.csvKey;
  const clean = mode === 'states' ? stateKey : joinKey;
  const lookup = new Map<string, Geometry | undefined>();
  const ambiguous = new Set<string>();
  if (join) {
    if (!boundaries || boundaries.kind !== 'geojson') throw new Error('Select a WGS84 GeoJSON layer to match with this CSV.');
    if (mode === 'states' && !state) throw new Error('Choose a state or UT column.');
    if (mode === 'join' && (!key || !config.geoKey)) throw new Error('Choose a common field in both files, preferably a unique code.');
    const keys = mode === 'states' ? ['State', 'State ID', 'State abbreviation'] : [config.geoKey];
    for (const { fields, geometry } of boundaries.rows) {
      for (const field of keys) {
        const k = clean(fields[field]);
        if (!k) continue;
        if (lookup.has(k)) ambiguous.add(k);
        lookup.set(k, geometry);
      }
    }
  }
  if (mode === 'points' && (!lat || !lon || lat === lon))
    throw new Error('Select two different columns for latitude and longitude, or choose a boundary layer.');
  const matches = join ? layer.rows.map(r => lookup.get(clean(r.fields[key]))) : [];
  const seen = new Set<Geometry>();
  const duplicates = new Set<Geometry>();
  for (const g of matches) {
    if (g && seen.has(g)) duplicates.add(g);
    if (g) seen.add(g);
  }

  const map: MapDataResponse = { type: 'FeatureCollection', features: [] };
  const skipped: string[] = [];
  const values: number[] = [];
  layer.rows.forEach(({ fields, geometry }, i) => {
    let g = geometry;
    let reason = 'unsupported geometry or invalid WGS84 coordinates';
    if (mode === 'points') {
      const coordinates = [number(fields[lon], false), number(fields[lat], false)];
      g = position(coordinates) ? { type: 'Point', coordinates } : undefined;
      reason = 'missing or invalid coordinates';
    } else if (join) {
      const value = fields[key];
      g = matches[i];
      if (ambiguous.has(clean(value))) {
        g = undefined;
        reason = 'ambiguous boundary key';
      } else if (g && duplicates.has(g)) {
        g = undefined;
        reason = 'repeated CSV key, combine rows first';
      } else {
        reason = mode === 'states' ? 'unmatched state' : 'no matching geometry';
      }
      reason += ' (' + String(value ?? '').slice(0, 80) + ')';
    }
    if (!g) { skipped.push('Record ' + (i + 1) + ' · ' + reason); return; }
    const value = metric ? number(fields[metric]) : null;
    if (value !== null) values.push(value);
    const name = String(fields[label] ?? '').trim() || 'Record ' + (i + 1);
    map.features.push({ type: 'Feature', geometry: g, properties: { name, value, area_id: String(i) } });
  });
  if (values.length) {
    const min = Math.min(...values), max = Math.max(...values);
    map.breaks = min === max ? [min] : Array.from({ length: 6 }, (_, i) => min * (1 - i / 5) + max * (i / 5));
  }
  const source = mode === 'states' ? stateSource : join ? boundaries?.source : layer.source;
  // Keep original properties separate from the renderer, including name, area_id and value.
  const exportData = () => ({
    type: 'FeatureCollection', source,
    ...(mode === 'states' ? { simplification_metres: 2300 } : {}),
    features: map.features.map(f => ({ ...f, properties: layer.rows[Number(f.properties.area_id)].fields })),
  });
  return { map, skipped, missing: metric ? map.features.length - values.length : 0, exportData };
}
