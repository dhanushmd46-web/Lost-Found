import { useCallback, useEffect, useState } from 'react';
import { ExternalLink, LocateFixed, Navigation, Search } from 'lucide-react';
import api from '../services/api';
import { extractErrorMessage } from '../utils/constants';
import LeafletMap from './LeafletMap';
import Modal from './Modal';

export default function DirectionsModal({
  isOpen,
  onClose,
  foundItem,
  lostItem = null,
}) {
  const [origin, setOrigin] = useState(null); // { lat, lon, label }
  const [originSearch, setOriginSearch] = useState(lostItem?.location || '');
  const [originResults, setOriginResults] = useState([]);
  const [travelMode, setTravelMode] = useState('driving');
  const [route, setRoute] = useState(null);
  const [loadingRoute, setLoadingRoute] = useState(false);
  const [searchingOrigin, setSearchingOrigin] = useState(false);
  const [error, setError] = useState('');

  const destLat = foundItem?.latitude;
  const destLon = foundItem?.longitude;
  const destLabel = foundItem?.live_location_label || foundItem?.location || 'Found Item Live Location';

  // Initialize origin from lostItem coordinates, or auto-lookup lostItem.location
  useEffect(() => {
    if (!isOpen) return;
    setError('');
    setRoute(null);
    setOriginResults([]);

    if (lostItem?.latitude != null && lostItem?.longitude != null) {
      setOrigin({
        lat: Number(lostItem.latitude),
        lon: Number(lostItem.longitude),
        label: lostItem.location || 'Lost Item Place',
      });
      setOriginSearch(lostItem.location || '');
      return;
    }

    if (lostItem?.location) {
      setOriginSearch(lostItem.location);
      // Try automatic geocoding for the lost place name
      api
        .get('/api/locations/search', { params: { q: lostItem.location, limit: 1 } })
        .then(({ data }) => {
          if (data && data.length > 0) {
            setOrigin({
              lat: data[0].latitude,
              lon: data[0].longitude,
              label: `${lostItem.location} (${data[0].short_name})`,
            });
          } else {
            setOrigin(null);
          }
        })
        .catch(() => setOrigin(null));
    } else {
      setOrigin(null);
      setOriginSearch('');
    }
  }, [isOpen, lostItem]);

  const fetchDirections = useCallback(async () => {
    if (!origin || destLat == null || destLon == null) return;
    setLoadingRoute(true);
    setError('');
    try {
      const { data } = await api.get('/api/locations/directions', {
        params: {
          from_lat: origin.lat,
          from_lon: origin.lon,
          to_lat: destLat,
          to_lon: destLon,
          mode: travelMode,
        },
      });
      setRoute(data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not calculate route directions.'));
    } finally {
      setLoadingRoute(false);
    }
  }, [origin, destLat, destLon, travelMode]);

  useEffect(() => {
    if (isOpen && origin && destLat != null && destLon != null) {
      fetchDirections();
    }
  }, [isOpen, origin, destLat, destLon, fetchDirections]);

  const handleSearchOrigin = async () => {
    const q = originSearch.trim();
    if (q.length < 2) {
      setError('Enter at least 2 characters for your starting village or place.');
      return;
    }
    setSearchingOrigin(true);
    setError('');
    try {
      const { data } = await api.get('/api/locations/search', { params: { q, limit: 5 } });
      setOriginResults(data || []);
      if (!data?.length) setError('No matching starting location found.');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSearchingOrigin(false);
    }
  };

  const handleUseMyGps = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    setError('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setOrigin({
          lat: Number(pos.coords.latitude.toFixed(6)),
          lon: Number(pos.coords.longitude.toFixed(6)),
          label: 'My Current Location',
        });
        setOriginResults([]);
      },
      (geoErr) => setError(geoErr.message || 'Could not access your GPS location.'),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const googleMapsRouteUrl =
    origin && destLat != null && destLon != null
      ? `https://www.google.com/maps/dir/?api=1&origin=${origin.lat},${origin.lon}&destination=${destLat},${destLon}&travelmode=${travelMode}`
      : destLat != null && destLon != null
      ? `https://www.google.com/maps/dir/?api=1&destination=${destLat},${destLon}&travelmode=${travelMode}`
      : '#';

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Live Directions to ${foundItem?.item_name || 'Found Item'}`}
    >
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ background: 'var(--surface-muted)', padding: 14, marginBottom: 14 }}>
        <div style={{ fontSize: '0.84rem', marginBottom: 8 }}>
          <strong>Starting From (Lost Person&apos;s Place):</strong>{' '}
          {origin ? (
            <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{origin.label}</span>
          ) : (
            <span style={{ color: 'var(--text-muted)' }}>Search your village/place or use current GPS</span>
          )}
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <input
            type="text"
            className="input"
            style={{ flex: 1, minWidth: 180 }}
            value={originSearch}
            onChange={(e) => setOriginSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                handleSearchOrigin();
              }
            }}
            placeholder="Search starting village / town..."
          />
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleSearchOrigin} disabled={searchingOrigin}>
            <Search size={14} /> {searchingOrigin ? '...' : 'Find Place'}
          </button>
          <button type="button" className="btn btn-success btn-sm" onClick={handleUseMyGps}>
            <LocateFixed size={14} /> Use My GPS
          </button>
        </div>

        {originResults.length > 0 && (
          <div className="place-results">
            {originResults.map((p, idx) => (
              <button
                key={idx}
                type="button"
                className="place-result-btn"
                onClick={() => {
                  setOrigin({ lat: p.latitude, lon: p.longitude, label: p.short_name });
                  setOriginResults([]);
                }}
              >
                <strong style={{ fontSize: '0.86rem' }}>{p.short_name}</strong>
                <span style={{ fontSize: '0.76rem', color: 'var(--text-secondary)' }}>{p.display_name}</span>
              </button>
            ))}
          </div>
        )}

        <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 10, flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.82rem', fontWeight: 600 }}>Travel Mode:</span>
          {['driving', 'walking', 'cycling'].map((m) => (
            <button
              key={m}
              type="button"
              className={`btn btn-sm ${travelMode === m ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setTravelMode(m)}
              style={{ textTransform: 'capitalize' }}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      {destLat != null && destLon != null && (
        <LeafletMap
          origin={origin}
          destination={{ lat: Number(destLat), lon: Number(destLon), label: `Found Item: ${destLabel}` }}
          routeCoords={route?.coordinates || null}
          tall
        />
      )}

      {loadingRoute && (
        <p style={{ marginTop: 12, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Calculating live route...
        </p>
      )}

      {route && !loadingRoute && (
        <div style={{ marginTop: 14 }}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 10,
              padding: '10px 12px',
              borderRadius: 8,
              background: 'var(--primary-soft)',
              color: '#1e3a8a',
            }}
          >
            <div>
              <strong>Distance:</strong> {route.distance_km} km &nbsp;•&nbsp;{' '}
              <strong>Est. Time:</strong> {route.duration_minutes} min ({route.mode})
            </div>
            <a
              href={googleMapsRouteUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary btn-sm"
            >
              <Navigation size={14} /> Start GPS in Google Maps <ExternalLink size={13} />
            </a>
          </div>

          <ul className="directions-steps">
            {route.steps.map((st, idx) => (
              <li key={idx} className="direction-step-item">
                <span>
                  <strong>{idx + 1}.</strong> {st.instruction}
                </span>
                {st.distance_meters > 0 && (
                  <span style={{ color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                    {st.distance_meters >= 1000
                      ? `${(st.distance_meters / 1000).toFixed(2)} km`
                      : `${Math.round(st.distance_meters)} m`}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      {!origin && destLat != null && destLon != null && (
        <div style={{ marginTop: 12, display: 'flex', justifyContent: 'flex-end' }}>
          <a
            href={googleMapsRouteUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-primary btn-sm"
          >
            <Navigation size={14} /> Open Direct Google Maps Link <ExternalLink size={13} />
          </a>
        </div>
      )}
    </Modal>
  );
}
