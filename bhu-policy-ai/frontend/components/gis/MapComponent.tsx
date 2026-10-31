'use client';

import React, { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import type { MapDataResponse } from '@/types';

// Dynamic import of Leaflet components with ssr: false
const LeafletMap = dynamic(
  async () => {
    const L = await import('leaflet');
    const { MapContainer, TileLayer, GeoJSON, CircleMarker, Popup, useMap } = await import('react-leaflet');

    // Helper color scale for choropleth
    const getColor = (value: number | null | undefined, breaks: number[]) => {
      if (value === null || value === undefined) return '#cbd5e1'; // gray for unavailable
      if (!breaks || breaks.length < 2) return '#3b82f6';

      const colors = ['#eff6ff', '#bfdbfe', '#60a5fa', '#2563eb', '#1e40af'];
      for (let i = 0; i < breaks.length - 1; i++) {
        if (value <= breaks[i + 1]) {
          return colors[Math.min(i, colors.length - 1)];
        }
      }
      return colors[colors.length - 1];
    };

    return function MapInner({
      mapData,
      onSelectRegion,
    }: {
      mapData: MapDataResponse;
      onSelectRegion: (props: any) => void;
    }) {
      const geojsonStyle = (feature: any) => {
        const val = feature?.properties?.value;
        return {
          fillColor: getColor(val, mapData.breaks),
          weight: 1.5,
          opacity: 1,
          color: '#ffffff',
          fillOpacity: 0.8,
        };
      };

      const onEachFeature = (feature: any, layer: any) => {
        layer.on({
          click: () => {
            if (feature?.properties) {
              onSelectRegion(feature.properties);
            }
          },
        });
      };

      return (
        <MapContainer
          center={[22.5937, 78.9629]} // Center of India
          zoom={4.5}
          scrollWheelZoom={true}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {mapData.features.map((f, idx) => {
            const isPoint = f.geometry?.type === 'Point';
            if (isPoint && f.geometry?.coordinates) {
              const [lon, lat] = f.geometry.coordinates;
              const val = f.properties?.value;
              return (
                <CircleMarker
                  key={f.properties?.area_id || idx}
                  center={[lat, lon]}
                  radius={8}
                  pathOptions={{
                    fillColor: getColor(val, mapData.breaks),
                    color: '#ffffff',
                    weight: 1.5,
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
            }
            return null;
          })}
        </MapContainer>
      );
    };
  },
  { ssr: false, loading: () => <div className="h-full w-full flex items-center justify-center bg-slate-100 text-xs text-slate-500">Loading Leaflet Map...</div> }
);

interface MapComponentProps {
  mapData: MapDataResponse;
  onSelectRegion: (properties: any) => void;
}

export const MapComponent: React.FC<MapComponentProps> = ({
  mapData,
  onSelectRegion,
}) => {
  return <LeafletMap mapData={mapData} onSelectRegion={onSelectRegion} />;
};
