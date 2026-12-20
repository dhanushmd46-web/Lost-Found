import { useEffect, useRef, useState } from 'react';
import { LocateFixed, Radio, Square } from 'lucide-react';
import api from '../services/api';
import { extractErrorMessage } from '../utils/constants';

export default function LiveLocationControls({ item, onUpdated }) {
  const [label, setLabel] = useState(item.live_location_label || '');
  const [busy, setBusy] = useState(false);
  const [autoTracking, setAutoTracking] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');
  const watchIdRef = useRef(null);
  const lastPushRef = useRef(0);

  useEffect(() => {
    setLabel(item.live_location_label || '');
  }, [item.live_location_label]);

  useEffect(() => {
    return () => {
      if (watchIdRef.current !== null && navigator.geolocation) {
        navigator.geolocation.clearWatch(watchIdRef.current);
      }
    };
  }, []);

  const pushCoordinates = async (lat, lon, enabled = true) => {
    const { data } = await api.patch(`/api/found-items/${item.id}/live-location`, {
      live_location_enabled: enabled,
      latitude: Number(lat.toFixed(6)),
      longitude: Number(lon.toFixed(6)),
      live_location_label: label.trim() || null,
    });
    if (onUpdated) await onUpdated(data);
    return data;
  };

  const handleShareOnce = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    setBusy(true);
    setError('');
    setStatusMsg('');
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          await pushCoordinates(pos.coords.latitude, pos.coords.longitude, true);
          setStatusMsg('Live GPS location updated.');
        } catch (err) {
          setError(extractErrorMessage(err));
        } finally {
          setBusy(false);
        }
      },
      (geoErr) => {
        setBusy(false);
        setError(geoErr.message || 'Unable to access GPS location. Please allow location permission.');
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleStopSharing = async () => {
    if (watchIdRef.current !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }
    setAutoTracking(false);
    setBusy(true);
    setError('');
    setStatusMsg('');
    try {
      const { data } = await api.patch(`/api/found-items/${item.id}/live-location`, {
        live_location_enabled: false,
        latitude: item.latitude,
        longitude: item.longitude,
        live_location_label: label.trim() || null,
      });
      setStatusMsg('Live location sharing stopped.');
      if (onUpdated) await onUpdated(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const toggleAutoTrack = () => {
    if (autoTracking) {
      if (watchIdRef.current !== null && navigator.geolocation) {
        navigator.geolocation.clearWatch(watchIdRef.current);
        watchIdRef.current = null;
      }
      setAutoTracking(false);
      setStatusMsg('Auto-tracking paused.');
      return;
    }

    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }

    setError('');
    setStatusMsg('Live GPS tracking active while you move...');
    setAutoTracking(true);
    watchIdRef.current = navigator.geolocation.watchPosition(
      async (pos) => {
        const now = Date.now();
        if (now - lastPushRef.current < 8000) return;
        lastPushRef.current = now;
        try {
          await pushCoordinates(pos.coords.latitude, pos.coords.longitude, true);
        } catch (err) {
          setError(extractErrorMessage(err));
        }
      },
      (geoErr) => {
        setError(geoErr.message || 'GPS tracking error.');
        setAutoTracking(false);
      },
      { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 }
    );
  };

  return (
    <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
      <div className="form-group" style={{ marginBottom: 8 }}>
        <input
          className="input"
          style={{ padding: '7px 10px', fontSize: '0.84rem' }}
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          placeholder="Current location note (e.g. Travelling near Main Gate / Bus Stand)"
        />
      </div>

      {error && (
        <div className="alert alert-error" style={{ padding: '8px 10px', fontSize: '0.82rem', marginBottom: 8 }}>
          {error}
        </div>
      )}
      {statusMsg && (
        <div className="alert alert-info" style={{ padding: '8px 10px', fontSize: '0.82rem', marginBottom: 8 }}>
          {statusMsg}
        </div>
      )}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-primary btn-sm" onClick={handleShareOnce} disabled={busy}>
          <LocateFixed size={14} /> {item.live_location_enabled ? 'Update GPS Now' : 'Share Live Location'}
        </button>

        <button
          type="button"
          className={`btn btn-sm ${autoTracking ? 'btn-success' : 'btn-secondary'}`}
          onClick={toggleAutoTrack}
          disabled={busy}
        >
          <Radio size={14} /> {autoTracking ? 'Auto-Tracking ON' : 'Auto-Track Moving'}
        </button>

        {item.live_location_enabled && (
          <button type="button" className="btn btn-danger btn-sm" onClick={handleStopSharing} disabled={busy}>
            <Square size={13} /> Stop Sharing
          </button>
        )}
      </div>
    </div>
  );
}
