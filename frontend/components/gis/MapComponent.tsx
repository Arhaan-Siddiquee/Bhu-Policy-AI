'use client';

import React, { useEffect } from 'react';
import dynamic from 'next/dynamic';
import { colors } from '@/lib/gis';
import type { MapDataResponse } from '@/types';

// Dynamic import of Leaflet components with ssr: false
const LeafletMap = dynamic(
  async () => {
    const L = await import('leaflet');
    const { MapContainer, TileLayer, GeoJSON, useMap } =
      await import('react-leaflet');

    // Helper color scale for choropleth
    const getColor = (value: number | null | undefined, breaks?: number[]) => {
      if (value === null || value === undefined) return '#cbd5e1'; // slate-300 for unavailable
      if (!breaks || breaks.length < 2) return '#48a568';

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
            map.fitBounds(bounds, { padding: [20, 20], maxZoom: 13, animate: false });
          }
        } catch {
          // ignore fit errors
        }
      }, [data, map]);
      return null;
    }

    return function MapInner({ mapData, onSelectRegion, showTiles = true }: MapComponentProps) {
      const geojsonStyle = (feature?: GeoJSON.Feature) => {
        const val = feature?.properties?.value;
        const hasVal = val !== null && val !== undefined;
        return {
          fillColor: getColor(val, mapData.breaks),
          weight: 1.5,
          opacity: 1,
          color: feature?.geometry.type.includes('LineString')
            ? (hasVal ? getColor(val, mapData.breaks) : '#2563eb') : '#ffffff',
          dashArray: hasVal ? '' : '3',
          fillOpacity: hasVal ? 0.8 : 0.4,
        };
      };

      const onEachFeature = (feature: GeoJSON.Feature, layer: import('leaflet').Layer) => {
        const props = feature?.properties || {};
        const val = props.value !== null && props.value !== undefined ? props.value : 'No data';

        // Leaflet treats strings as HTML. File names and values are untrusted.
        const tip = document.createElement('span');
        tip.textContent = String(props.name || 'Region').slice(0, 100) + (val === 'No data' && !mapData.breaks ? '' : ' · ' + val);
        layer.bindTooltip(tip, { sticky: true });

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

      return (
        <MapContainer
          center={[22.5937, 78.9629]}
          zoom={4.5}
          preferCanvas={mapData.features.length > 1000}
          zoomAnimation={false}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
        >
          {showTiles && <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />}

          <AutoFitBounds data={mapData} />

          <GeoJSON
            key={JSON.stringify(mapData.breaks) + JSON.stringify(mapData.features.map(f => f.properties.value))}
            data={mapData as unknown as GeoJSON.FeatureCollection}
            pointToLayer={(_, latlng) => L.circleMarker(latlng, { radius: 6 })}
            style={geojsonStyle}
            onEachFeature={onEachFeature}
          />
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
  showTiles?: boolean;
  mapData: MapDataResponse;
  onSelectRegion: (properties: MapDataResponse['features'][number]['properties']) => void;
}

export const MapComponent: React.FC<MapComponentProps> = props => <LeafletMap {...props} />;
