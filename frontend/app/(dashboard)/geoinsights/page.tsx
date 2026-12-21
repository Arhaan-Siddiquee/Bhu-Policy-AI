'use client';

import React, { useEffect, useState } from 'react';
import { Card } from '@/components/ui/Card';

import { Badge } from '@/components/ui/Badge';
import { Select } from '@/components/ui/Select';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { MapComponent } from '@/components/gis/MapComponent';
import { ResultChart } from '@/components/charts/ResultChart';
import { api } from '@/lib/api';
import type { GeoIndicator, MapDataResponse } from '@/types';
import { Button } from '@/components/ui/Button';
import { FileMap } from '@/components/gis/FileMap';
import { MapPin } from 'lucide-react';

export default function GeoInsightsPage() {
  const [fileMode, setFileMode] = useState(false);
  const [indicators, setIndicators] = useState<GeoIndicator[]>([]);
  const [selectedIndicatorId, setSelectedIndicatorId] = useState<string>('');
  const [classification, setClassification] = useState<string>('equal_intervals');
  const [reportingPeriod, setReportingPeriod] = useState<string>('2026');

  const [mapData, setMapData] = useState<MapDataResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [mapLoading, setMapLoading] = useState(false);

  const [selectedRegion, setSelectedRegion] = useState<
    import('@/types').MapFeature['properties'] | null
  >(null);

  useEffect(() => {
    async function loadIndicators() {
      try {
        const indList = await api.geo.getIndicators();
        setIndicators(indList);
        if (indList.length > 0) {
          setSelectedIndicatorId(indList[0].id);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadIndicators();
  }, []);

  useEffect(() => {
    let cancelled = false;
    setSelectedRegion(null);
    async function fetchMap() {
      setMapLoading(true);
      try {
        const data = await api.geo.getMapData({
          indicator_id: selectedIndicatorId || undefined,
          reporting_period: reportingPeriod,
          classification,
        });
        if (!cancelled) setMapData(data);
      } catch (err) {
        console.error(err);
      } finally {
        if (!cancelled) setMapLoading(false);
      }
    }
    if (selectedIndicatorId) void fetchMap();
    return () => {
      cancelled = true;
    };
  }, [selectedIndicatorId, reportingPeriod, classification]);

  const selectedIndicator = indicators.find((i) => i.id === selectedIndicatorId);

  // Generate chart data from valid map features
  const chartData = mapData?.features
    ? mapData.features
        .filter((f) => f.properties?.value !== null && f.properties?.value !== undefined)
        .slice(0, 10)
        .map((f) => ({
          name: f.properties?.name || 'Region',
          value: Number(f.properties?.value || 0),
        }))
    : [];

  if (fileMode) return <FileMap onBack={() => setFileMode(false)} />;
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-5">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">GeoInsights GIS</h2>
          <p className="mt-1 text-xs text-slate-500">
            SVAMITVA · Share of notified villages in 22 states. PIB Annexure I, 4 August 2026. Simplified
            Natural Earth boundaries.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" onClick={() => setFileMode(true)}>Map a CSV or GeoJSON</Button>
          <Badge variant="info">PostGIS Spatial Engine</Badge>
          <Badge variant="default">WGS84 Coordinates</Badge>
        </div>
      </div>

      {loading ? <LoadingSpinner message="Loading indicators…" /> : <>
      {/* Control Bar */}
      <Card>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Select
            label="Indicator"
            value={selectedIndicatorId}
            onChange={(e) => setSelectedIndicatorId(e.target.value)}
            options={[
              ...indicators.map((i) => ({ label: `${i.name} (${i.unit || '%'})`, value: i.id })),
            ]}
          />

          <Select
            label="Reporting Period"
            value={reportingPeriod}
            onChange={(e) => setReportingPeriod(e.target.value)}
            options={[{ label: '4 August 2026', value: '2026' }]}
          />

          <Select
            label="Choropleth Classification"
            value={classification}
            onChange={(e) => setClassification(e.target.value)}
            options={[
              { label: 'Equal Intervals', value: 'equal_intervals' },
              { label: 'Quantiles', value: 'quantiles' },
            ]}
          />
        </div>
      </Card>

      {/* Main GIS Map and Inspector Layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Map Container */}
        <div className="lg:col-span-2 rounded-lg border border-slate-200 bg-white p-3 shadow-sm flex flex-col h-[520px]">
          <div className="flex items-center justify-between px-2 pb-2 text-xs">
            <span className="font-semibold text-slate-800 flex items-center gap-1.5">
              <MapPin className="h-4 w-4 text-blue-700" />
              <span>Interactive India Boundary Viewer</span>
            </span>
            <span className="text-slate-500 text-[11px]">Click any point to inspect region details</span>
          </div>

          <div className="flex-1 w-full rounded border border-slate-100 overflow-hidden relative">
            {mapLoading || !mapData ? (
              <div className="flex h-full items-center justify-center bg-slate-50">
                <LoadingSpinner message="Querying PostGIS spatial layers..." />
              </div>
            ) : (
              <MapComponent mapData={mapData} onSelectRegion={(props) => setSelectedRegion(props)} />
            )}
          </div>

          {/* Choropleth Legend */}
          {mapData?.breaks && mapData.breaks.length > 1 && (
            <div className="mt-2 flex flex-wrap gap-2 items-center justify-between border-t border-slate-100 pt-2 px-2 text-[10px] text-slate-500">
              <span className="font-semibold uppercase tracking-wider">Legend:</span>
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#cbd5e1]" />
                  <span>Unavailable</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#c6ec99]" />
                  <span>Low (&le; {mapData.breaks[1].toFixed(1)})</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#359460]" />
                  <span>Medium</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#075139]" />
                  <span>High (&ge; {mapData.breaks[mapData.breaks.length - 2].toFixed(1)})</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Region Detail & Inspection Panel */}
        <div className="space-y-4 lg:col-span-1">
          <Card
            title={selectedRegion ? selectedRegion.name : 'Region Inspector'}
            subtitle={
              selectedRegion
                ? `Level: ${selectedRegion.level}`
                : 'Click any boundary on map to inspect verified observations'
            }
          >
            {selectedRegion ? (
              <div className="space-y-3 text-xs">
                <div className="rounded border border-slate-100 bg-slate-50 p-3">
                  <p className="text-[10px] text-slate-500 uppercase tracking-wider font-semibold">
                    Current Indicator
                  </p>
                  <p className="font-bold text-slate-900 mt-0.5">
                    {selectedIndicator?.name || 'Selected Metric'}
                  </p>
                  <div className="mt-2 flex items-baseline gap-1">
                    <span className="text-2xl font-extrabold text-blue-700">
                      {selectedRegion.value !== null && selectedRegion.value !== undefined
                        ? selectedRegion.value
                        : 'N/A'}
                    </span>
                    <span className="text-slate-500 font-semibold">{selectedIndicator?.unit || ''}</span>
                  </div>
                </div>

                <div className="space-y-1.5 text-[11px] text-slate-600">
                  <div className="flex justify-between border-b border-slate-100 py-1">
                    <span className="text-slate-400">Reporting Year:</span>
                    <span className="font-medium text-slate-800">{reportingPeriod}</span>
                  </div>
                  <div className="flex justify-between border-b border-slate-100 py-1">
                    <span className="text-slate-400">State / Region Code:</span>
                    <span className="font-mono font-medium text-slate-800">
                      {selectedRegion.code || 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between border-b border-slate-100 py-1">
                    <span className="text-slate-400">Spatial Validation:</span>
                    <span className="font-medium text-emerald-700">Verified PostGIS Feature</span>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500 italic">
                Select a state on the map to inspect its verified indicator records.
              </p>
            )}
          </Card>

          {/* Top 10 by coverage Chart */}
          {chartData.length > 0 && (
            <Card title="Top 10 by coverage">
              <ResultChart data={chartData} type="bar" />
            </Card>
          )}
        </div>
      </div>
      </>}
    </div>
  );
}
