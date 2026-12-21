'use client';

import { useEffect, useMemo, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import { api } from '@/lib/api';
import { buildMap, colors, defaults, maxBytes, parseLayer, stateSource } from '@/lib/gis';
import type { Layer, Mapping } from '@/lib/gis';
import { MapComponent } from './MapComponent';

const message = (e: unknown) => e instanceof Error ? e.message : 'Could not read the file.';
const choices = (names: string[]) => names.map(value => ({ value, label: value }));
const format = (n: number) => n.toLocaleString('en-IN', { maximumSignificantDigits: 6 });

export function FileMap({onBack}: {onBack: () => void}) {
  const [saved, setSaved] = useState<{label:string; value:string}[]>([]);
  const [hubError, setHubError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [active, setActive] = useState<{ name: string; layer: Layer }>();

  useEffect(() => {
    let cancelled = false;
    api.files.list({page_size: 100}).then(({items}) => {
      if (!cancelled) setSaved(items.map(f => ({label: f.original_filename || f.filename, value: f.id}))
        .filter(f => /\.(csv|geojson|json)$/i.test(f.label)));
    }).catch(() => { if (!cancelled) setHubError(true); });
    return () => { cancelled = true; };
  }, []);

  async function open(name: string, read: () => Promise<string>) {
    setBusy(true);
    setError('');
    setActive(undefined);
    try {
      const layer = parseLayer(await read(), name);
      setActive({name, layer});
    } catch (e) { setError(message(e)); }
    finally { setBusy(false); }
  }

  return <div className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-5">
      <div>
        <h2 className="text-xl text-slate-900">Map a file</h2>
        <p className="mt-2 text-xs text-slate-500">Map coordinates, join CSV rows to boundaries or explore a GeoJSON layer.</p>
      </div>
      <Button variant="outline" size="sm" onClick={onBack}>Back to SVAMITVA</Button>
    </div>
    <Card>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="min-w-0 text-xs font-semibold text-slate-700">
          <span className="uppercase tracking-wider">Local CSV or GeoJSON</span>
          <input type="file" accept=".csv,.geojson,.json" disabled={busy}
            className="mt-1 block w-full border border-slate-300 p-1.5 text-sm font-normal file:mr-3 file:rounded file:border-0 file:px-3"
            onChange={e => {
              const f = e.target.files?.[0];
              e.target.value = '';
              if (f) void open(f.name, () => {
                if (f.size > maxBytes) throw new Error('Choose a file up to 8 MB.');
                return f.text();
              });
            }} />
        </label>
        <Select label="Knowledge Hub" value="" disabled={busy || !saved.length}
          options={[{label: hubError ? 'Could not load saved files' : saved.length ? 'Open a saved file' : 'No saved maps or CSVs available', value: ''}, ...saved]}
          onChange={e => {
            const f = saved.find(s => s.value === e.target.value);
            if (f) void open(f.label, () => api.files.readText(f.value));
          }} />
      </div>
      <p className="mt-3 text-xs text-slate-500">Up to 8 MB and 10,000 records. Local files stay in this tab. Upload separately in Knowledge Hub to save a copy.</p>
      {busy && <p role="status">Reading file…</p>}
      {error && <p className="mt-3 text-sm text-red-600" role="alert">{error}</p>}
    </Card>
    {active && <LayerView {...active} />}
  </div>;
}

function LayerView({name, layer}: {name: string; layer: Layer}) {
  const [config, setConfig] = useState(() => defaults(layer));
  const [boundary, setBoundary] = useState<{name:string; layer:Layer}>();
  const [boundaryError, setBoundaryError] = useState('');
  const [reading, setReading] = useState(false);
  const [states, setStates] = useState<Layer>();
  const [stateError, setStateError] = useState('');
  const [selected, select] = useState<number>();
  const [tiles, setTiles] = useState(false);

  useEffect(() => {
    if (config.mode !== 'states' || states) return;
    const controller = new AbortController();
    setStateError('');
    fetch('/india-states.geojson', {signal: controller.signal}).then(async res => {
      if (!res.ok) throw new Error('Boundary file unavailable.');
      const data = parseLayer(await res.text(), 'india-states.geojson');
      if (data.rows.length !== 36 || data.rows.some(r => !r.geometry)) throw new Error('Incomplete state layer.');
      setStates(data);
    }).catch(e => { if (!controller.signal.aborted) setStateError(message(e)); });
    return () => controller.abort();
  }, [config.mode, states]);

  async function openBoundary(file: File) {
    select(undefined);
    setReading(true);
    setBoundary(undefined);
    setBoundaryError('');
    try {
      if (!/\.(geo)?json$/i.test(file.name) || file.size > maxBytes)
        throw new Error('Choose a GeoJSON file up to 8 MB.');
      const layer = parseLayer(await file.text(), file.name);
      setBoundary({name: file.name, layer});
      setConfig(c => ({ ...c, geoKey: layer.columns.includes(c.csvKey) ? c.csvKey : '' }));
    } catch (e) { setBoundaryError(message(e)); }
    finally { setReading(false); }
  }

  const result = useMemo(() => {
    if (config.mode === 'states' && !states) return { notice: stateError || 'Loading Survey of India boundaries…' };
    if (config.mode === 'join' && boundaryError) return {notice: boundaryError};
    try { return { data: buildMap(layer, config, config.mode === 'join' ? boundary?.layer : states) }; }
    catch (e) { return { notice: message(e) }; }
  }, [layer, config, states, stateError, boundary, boundaryError]);

  function change(key: keyof Mapping, value: string) {
    select(undefined);
    setConfig(c => ({...c, [key]: value}));
  }
  function column(key: Exclude<keyof Mapping, 'mode'>, label: string, hint = 'Select a column') {
    return <Select label={label} value={config[key]} onChange={e => change(key, e.target.value)}
      options={[{label: hint, value: ''}, ...choices(key === 'metric' ? layer.metrics : key === 'geoKey' ? boundary?.layer.columns ?? [] : layer.columns)]} />;
  }
  const output = result.data;
  const breaks = output?.map.breaks;
  const count = output?.map.features.length || 0;
  const fields = selected === undefined ? null : layer.rows[selected]?.fields;
  function download() {
    if (!output || !count) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(output.exportData())], {type:'application/geo+json'}));
    a.download = name.replace(/\.[^.]*$/, '') + '_mapped.geojson';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }
  return <>
    <Card title={name} className="break-words" action={<Button size="sm" disabled={!count} onClick={download}>Export GeoJSON</Button>}>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {layer.kind === 'csv' && <Select label="Map using" value={config.mode}
          options={[{label:'Latitude / longitude', value:'points'}, {label:'India states / UTs', value:'states'}, {label:'Join to GeoJSON', value:'join'}]}
          onChange={e => change('mode', e.target.value)} />}
        {config.mode === 'points' && <>{column('lat','Latitude')}{column('lon','Longitude')}</>}
        {config.mode === 'states' && column('state','State / UT name or code')}
        {config.mode === 'join' && <>{column('csvKey','CSV key')}{column('geoKey','GeoJSON key')}</>}
        {column('label','Map label','Record number')}
        {column('metric','Colour by','Single colour')}
      </div>
      {config.mode === 'join' && <div className="mt-3 space-y-2 text-xs text-slate-600">
        <label>Matching GeoJSON
          <input type="file" accept=".geojson,.json" disabled={reading}
            className="mt-1 block w-full border border-slate-300 p-1.5 text-sm file:mr-3 file:rounded file:border-0 file:px-3"
            onChange={e => {
              const f = e.target.files?.[0];
              if (f) void openBoundary(f);
            }} />
        </label>
        <p>{boundary && boundary.name + ' · '}Use a unique key in both files. Matching ignores case and surrounding spaces. Leading zeros matter.</p>
      </div>}
      {config.mode === 'states' && <p className="mt-3 text-xs text-slate-500">
        One row per state or UT. <a href={stateSource} className="underline" target="_blank" rel="noreferrer">Survey of India via NWIC</a> · boundaries simplified for display (2.3 km tolerance).
      </p>}
      {config.mode === 'points' && <p className="mt-3 text-xs text-slate-500">Use WGS84 decimal degrees. Check the selected columns before exporting.</p>}
      <div className="mt-3 text-sm text-slate-700" role="status">
        {result.notice || (output && <>{count} of {layer.rows.length} mapped · {output.skipped.length} skipped
          {output.missing > 0 && ' · ' + output.missing + ' without a numeric value'}
        </>)}
      </div>
      {!!output?.skipped.length && <details className="mt-2 text-xs text-amber-700">
        <summary className="cursor-pointer">Review skipped records</summary>
        <ul className="mt-2 max-h-40 overflow-auto">{output.skipped.map(note => <li key={note}>{note}</li>)}</ul>
      </details>}
    </Card>
    {output && count > 0 && <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <div className="relative isolate h-[425px] overflow-hidden rounded-lg">
          <MapComponent key={JSON.stringify(config)} mapData={output.map} showTiles={tiles}
            onSelectRegion={p => select(Number(p.area_id))} />
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
          {breaks && <div className="flex flex-wrap items-center gap-2">
            <strong>{config.metric}</strong> {format(breaks[0])}
            {breaks.length > 1 && <><div className="flex">{colors.map((color,i) =>
              <span key={color} className="h-3 w-5" style={{backgroundColor:color}} title={format(breaks[i]) + ' – ' + format(breaks[i+1])} />)}</div>
              {format(breaks[breaks.length-1])} · Equal intervals</>}
          </div>}
          <label className="flex items-center gap-2"><input type="checkbox" checked={tiles} onChange={e => setTiles(e.target.checked)} />Load OpenStreetMap tiles</label>
        </div>
      </Card>
      <Card title="Feature details" subtitle="Select a shape or point to inspect the original record.">
        {fields && <dl className="max-h-96 space-y-3 overflow-auto break-words text-sm">
          {Object.entries(fields).map(([k,v]) => <div key={k}>
            <dt className="text-xs text-slate-500">{k}</dt>
            <dd>{v == null || v === '' ? '—' : typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
          </div>)}
        </dl>}
      </Card>
    </div>}
  </>;
}
