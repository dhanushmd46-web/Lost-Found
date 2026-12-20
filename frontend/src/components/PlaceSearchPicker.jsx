import { useState } from 'react';
import { LocateFixed, MapPin, Search } from 'lucide-react';
import api from '../services/api';
import { extractErrorMessage } from '../utils/constants';
import LeafletMap from './LeafletMap';

export default function PlaceSearchPicker({
  mode = 'found',
  latitude,
  longitude,
  onSelectPlace,
}) {
  const [tab, setTab] = useState('search');
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState('');
  const [selectedLabel, setSelectedLabel] = useState('');

  const handleSearch = async () => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setError('Please enter at least 2 characters (e.g. a village, town, or landmark name).');
      return;
    }
    setError('');
    setSearching(true);
    try {
      const { data } = await api.get('/api/locations/search', {
        params: { q: trimmed, limit: 6 },
      });
      setResults(data || []);
      if (!data || data.length === 0) {
        setError('No matching villages or places found. Try adding your district or state.');
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not search places right now.'));
    } finally {
      setSearching(false);
    }
  };

  const handlePickResult = (place) => {
    setSelectedLabel(place.short_name || place.display_name);
    setResults([]);
    setError('');
    onSelectPlace({
      locationName: place.short_name || place.display_name,
      displayName: place.display_name,
      latitude: place.latitude,
      longitude: place.longitude,
    });
  };

  const handleUseGps = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    setLocating(true);
    setError('');
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6));
        const lon = Number(pos.coords.longitude.toFixed(6));
        let placeName = '';
        try {
          const { data } = await api.get('/api/locations/reverse', {
            params: { lat, lon },
          });
          if (data?.short_name) {
            placeName = data.short_name;
          }
        } catch {
          // Reverse geocoding is optional; coordinates still succeed
        }
        setSelectedLabel(placeName || `${lat}, ${lon}`);
        onSelectPlace({
          locationName: placeName,
          displayName: placeName,
          latitude: lat,
          longitude: lon,
        });
        setLocating(false);
      },
      (geoErr) => {
        setLocating(false);
        setError(geoErr.message || 'Unable to access GPS. Please allow browser location permission.');
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const parsedLat = Number(latitude);
  const parsedLon = Number(longitude);
  const hasCoords =
    latitude !== '' &&
    longitude !== '' &&
    latitude != null &&
    longitude != null &&
    !Number.isNaN(parsedLat) &&
    !Number.isNaN(parsedLon);

  return (
    <div className="card" style={{ background: 'var(--surface-muted)', padding: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8, marginBottom: 10 }}>
        <strong style={{ fontSize: '0.92rem' }}>
          {mode === 'lost'
            ? 'Pin Lost Place (Search Village / Area or Use GPS)'
            : 'Search Village / Place or Capture Live GPS'}
        </strong>
        <div style={{ display: 'flex', gap: 6 }}>
          <button
            type="button"
            className={`btn btn-sm ${tab === 'search' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setTab('search')}
          >
            <Search size={14} /> Search Village / Place
          </button>
          <button
            type="button"
            className={`btn btn-sm ${tab === 'gps' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setTab('gps')}
          >
            <LocateFixed size={14} /> Current GPS
          </button>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" style={{ padding: '8px 10px', fontSize: '0.84rem', marginBottom: 10 }}>
          {error}
        </div>
      )}

      {tab === 'search' ? (
        <div>
          <div style={{ display: 'flex', gap: 8 }}>
            <input
              type="text"
              className="input"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  handleSearch();
                }
              }}
              placeholder="Search village, town, campus, or landmark name..."
            />
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={handleSearch}
              disabled={searching}
            >
              <Search size={14} /> {searching ? 'Searching...' : 'Search'}
            </button>
          </div>

          {results.length > 0 && (
            <div className="place-results">
              {results.map((place, idx) => (
                <button
                  key={`${place.latitude}-${place.longitude}-${idx}`}
                  type="button"
                  className="place-result-btn"
                  onClick={() => handlePickResult(place)}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                    <strong style={{ fontSize: '0.9rem', color: 'var(--primary)' }}>
                      <MapPin size={14} style={{ verticalAlign: '-2px', marginRight: 4 }} />
                      {place.short_name}
                    </strong>
                    <span className="badge badge-slate" style={{ textTransform: 'capitalize' }}>
                      {place.place_type}
                    </span>
                  </div>
                  <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                    {place.display_name}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontSize: '0.86rem', color: 'var(--text-secondary)' }}>
            Detect your device&apos;s current GPS coordinates and automatically look up the nearest village/area name.
          </span>
          <button
            type="button"
            className="btn btn-success btn-sm"
            onClick={handleUseGps}
            disabled={locating}
          >
            <LocateFixed size={14} /> {locating ? 'Locating...' : 'Capture My GPS Now'}
          </button>
        </div>
      )}

      {hasCoords && (
        <div style={{ marginTop: 12 }}>
          <div style={{ fontSize: '0.82rem', color: '#065f46', fontWeight: 600, marginBottom: 6 }}>
            Pinned: {selectedLabel || `${parsedLat.toFixed(5)}, ${parsedLon.toFixed(5)}`} ({parsedLat.toFixed(5)}, {parsedLon.toFixed(5)})
          </div>
          <LeafletMap
            center={[parsedLat, parsedLon]}
            markerLabel={selectedLabel || 'Pinned Report Location'}
          />
        </div>
      )}
    </div>
  );
}
