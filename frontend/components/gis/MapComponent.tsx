'use client';

import React, { useEffect } from 'react';
import dynamic from 'next/dynamic';
import type { MapDataResponse } from '@/types';

// Dynamic import of Leaflet components with ssr: false
const LeafletMap = dynamic(
  async () => {
    const L = await import('leaflet');
    const { MapContainer, TileLayer, GeoJSON, CircleMarker, Popup, useMap } =
      await import('react-leaflet');

    // Helper color scale for choropleth
    const getColor = (value: number | null | undefined, breaks?: number[]) => {
      if (value === null || value === undefined) return '#cbd5e1'; // slate-300 for unavailable
      if (!breaks || breaks.length < 2) return '#48a568';

      const colors = ['#edf8d8', '#c6ec99', '#87cb80', '#359460', '#075139'];
      for (let i = 0; i < breaks.length - 1; i++) {
        if (value <= breaks[i + 1]) {
          return colors[Math.min(i, colors.length - 1)];
        }
      }
      return colors[colors.length - 1];
    };

    function AutoFitBounds({ data }: { data: MapDataResponse }) {
      const map = useMap();
      useEffect(() => {
        if (!data || !data.features || data.features.length === 0) return;
        try {
          const geoJsonLayer = L.geoJSON(data as unknown as GeoJSON.FeatureCollection);
          const bounds = geoJsonLayer.getBounds();
          if (bounds.isValid()) {
            map.fitBounds(bounds, { padding: [20, 20], maxZoom: 8, animate: false });
          }
        } catch {
          // ignore fit errors
        }
      }, [data, map]);
      return null;
    }

    return function MapInner({
      mapData,
      onSelectRegion,
    }: {
      mapData: MapDataResponse;
      onSelectRegion: (props: MapDataResponse['features'][number]['properties']) => void;
    }) {
      const geojsonStyle = (feature?: GeoJSON.Feature) => {
        const val = feature?.properties?.value;
        const hasVal = val !== null && val !== undefined;
        return {
          fillColor: getColor(val, mapData.breaks),
          weight: 1.5,
          opacity: 1,
          color: '#ffffff',
          dashArray: hasVal ? '' : '3',
          fillOpacity: hasVal ? 0.8 : 0.4,
        };
      };

      const onEachFeature = (feature: GeoJSON.Feature, layer: import('leaflet').Layer) => {
        const props = feature?.properties || {};
        const val = props.value !== null && props.value !== undefined ? props.value : 'No data';

        layer.bindTooltip(
          `<div class="text-xs font-sans"><strong>${props.name || 'Region'}</strong><br/>Value: ${val}</div>`,
          { sticky: true },
        );

        layer.on({
          mouseover: (e: import('leaflet').LeafletEvent) => {
            const l = e.target;
            l.setStyle({
              weight: 3,
              color: '#0f172a',
              fillOpacity: 0.95,
            });
            if (l.bringToFront) l.bringToFront();
          },
          mouseout: (e: import('leaflet').LeafletEvent) => {
            const l = e.target;
            l.setStyle(geojsonStyle(feature));
          },
          click: () => {
            if (feature?.properties) {
              onSelectRegion(feature.properties);
            }
          },
        });
      };

      const polygonFeatures = (mapData.features || []).filter(
        (f) => f.geometry?.type === 'Polygon' || f.geometry?.type === 'MultiPolygon',
      );

      const pointFeatures = (mapData.features || []).filter((f) => f.geometry?.type === 'Point');

      const collectionForPolygons = {
        type: 'FeatureCollection',
        features: polygonFeatures,
      };

      return (
        <MapContainer
          center={[22.5937, 78.9629]}
          zoom={4.5}
          zoomAnimation={false}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <AutoFitBounds data={mapData} />

          {polygonFeatures.length > 0 && (
            <GeoJSON
              key={
                JSON.stringify(polygonFeatures.map((f) => f.properties.value)) +
                JSON.stringify(mapData.breaks)
              }
              data={collectionForPolygons as unknown as GeoJSON.FeatureCollection}
              style={geojsonStyle}
              onEachFeature={onEachFeature}
            />
          )}

          {/* Render Points if no polygons exist or alongside points */}
          {(polygonFeatures.length === 0 || pointFeatures.length > 0) &&
            pointFeatures.map((f, idx) => {
              if (!f.geometry?.coordinates) return null;
              const [lon, lat] = f.geometry.coordinates as [number, number];
              const val = f.properties?.value;
              return (
                <CircleMarker
                  key={f.properties?.area_id || idx}
                  center={[lat, lon]}
                  radius={8}
                  pathOptions={{
                    fillColor: getColor(val, mapData.breaks),
                    color: '#ffffff',
                    weight: 2,
                    fillOpacity: 0.85,
                  }}
                  eventHandlers={{
                    click: () => onSelectRegion(f.properties),
                  }}
                >
                  <Popup>
                    <div className="text-xs">
                      <p className="font-bold">{f.properties?.name}</p>
                      <p className="text-slate-600">
                        Value: {val !== null && val !== undefined ? val : 'Unavailable'}
                      </p>
                    </div>
                  </Popup>
                </CircleMarker>
              );
            })}
        </MapContainer>
      );
    };
  },
  {
    ssr: false,
    loading: () => (
      <div className="h-full w-full flex items-center justify-center bg-slate-100 text-xs text-slate-500">
        Loading Leaflet Map...
      </div>
    ),
  },
);

interface MapComponentProps {
  mapData: MapDataResponse;
  onSelectRegion: (properties: MapDataResponse['features'][number]['properties']) => void;
}

export const MapComponent: React.FC<MapComponentProps> = ({ mapData, onSelectRegion }) => {
  return <LeafletMap mapData={mapData} onSelectRegion={onSelectRegion} />;
};
