import { useState } from 'react';
import { ExternalLink, MapPin, Navigation, Route } from 'lucide-react';
import { formatDateTime } from '../utils/constants';
import DirectionsModal from './DirectionsModal';
import LeafletMap from './LeafletMap';

export default function LiveLocationPanel({ item, lostItem = null, compact = false }) {
  const [directionsOpen, setDirectionsOpen] = useState(false);

  if (!item?.live_location_enabled || item.latitude == null || item.longitude == null) {
    return null;
  }

  const lat = Number(item.latitude);
  const lon = Number(item.longitude);
  const viewMapUrl = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=16/${lat}/${lon}`;

  return (
    <div
      className="card"
      style={{
        marginTop: 12,
        padding: 14,
        background: '#f0fdf4',
        borderColor: '#bbf7d0',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 8,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span className="live-dot" />
          <strong style={{ color: '#065f46', fontSize: '0.9rem' }}>
            Live Location Shared
          </strong>
        </div>
        {item.live_location_updated_at && (
          <span style={{ fontSize: '0.76rem', color: '#047857' }}>
            Updated {formatDateTime(item.live_location_updated_at)}
          </span>
        )}
      </div>

      {item.live_location_label && (
        <div style={{ marginTop: 6, fontSize: '0.88rem', color: '#064e3b', fontWeight: 500 }}>
          <MapPin size={14} style={{ verticalAlign: '-2px', marginRight: 4 }} />
          {item.live_location_label}
        </div>
      )}

      <div style={{ marginTop: 4, marginBottom: 10, fontSize: '0.8rem', color: '#047857' }}>
        GPS Coordinates: {lat.toFixed(5)}, {lon.toFixed(5)}
      </div>

      {!compact && (
        <LeafletMap
          center={[lat, lon]}
          markerLabel={item.live_location_label || item.location || item.item_name}
        />
      )}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 10 }}>
        <button
          type="button"
          className="btn btn-success btn-sm"
          onClick={() => setDirectionsOpen(true)}
        >
          <Route size={14} /> Live Directions
        </button>
        <a
          href={`https://www.google.com/maps/dir/?api=1&destination=${lat},${lon}`}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-secondary btn-sm"
        >
          <Navigation size={14} /> Google Maps
        </a>
        <a
          href={viewMapUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-secondary btn-sm"
        >
          <ExternalLink size={14} /> Open Map
        </a>
      </div>

      <DirectionsModal
        isOpen={directionsOpen}
        onClose={() => setDirectionsOpen(false)}
        foundItem={item}
        lostItem={lostItem}
      />
    </div>
  );
}
