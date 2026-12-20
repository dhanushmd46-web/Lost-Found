import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

function createPinIcon(color, pulse = false) {
  return L.divIcon({
    className: 'custom-leaflet-pin',
    html: `<div style="
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: ${color};
      border: 3px solid #ffffff;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.45);
      ${pulse ? 'outline: 4px solid rgba(16, 185, 129, 0.35);' : ''}
    "></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

export default function LeafletMap({
  center,
  markerLabel = 'Selected Location',
  origin = null,
  destination = null,
  routeCoords = null,
  tall = false,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const initialCenter = center || destination || origin || [20.5937, 78.9629];
    const map = L.map(containerRef.current, {
      center: initialCenter,
      zoom: 14,
      scrollWheelZoom: false,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerGroupRef.current = group;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const boundsPoints = [];

    if (origin && origin.lat != null && origin.lon != null) {
      const m = L.marker([origin.lat, origin.lon], {
        icon: createPinIcon('#2563eb', false),
      }).bindPopup(origin.label || 'Lost Place (Start)');
      m.addTo(group);
      boundsPoints.push([origin.lat, origin.lon]);
    }

    if (destination && destination.lat != null && destination.lon != null) {
      const m = L.marker([destination.lat, destination.lon], {
        icon: createPinIcon('#059669', true),
      }).bindPopup(destination.label || 'Found Item Live Location');
      m.addTo(group);
      boundsPoints.push([destination.lat, destination.lon]);
    }

    if (Array.isArray(routeCoords) && routeCoords.length >= 2) {
      const line = L.polyline(routeCoords, {
        color: '#2563eb',
        weight: 4,
        opacity: 0.85,
      }).addTo(group);
      const lineBounds = line.getBounds();
      if (lineBounds.isValid()) {
        map.fitBounds(lineBounds, { padding: [28, 28] });
        return;
      }
    }

    if (boundsPoints.length >= 2) {
      map.fitBounds(boundsPoints, { padding: [32, 32] });
      return;
    }

    const single = boundsPoints[0] || center;
    if (single && single[0] != null && single[1] != null) {
      if (boundsPoints.length === 0) {
        L.marker(single, { icon: createPinIcon('#059669', true) })
          .bindPopup(markerLabel)
          .addTo(group);
      }
      map.setView(single, 14);
    }
  }, [center, markerLabel, origin, destination, routeCoords]);

  return (
    <div
      ref={containerRef}
      className={`leaflet-box${tall ? ' leaflet-box-tall' : ''}`}
    />
  );
}
