import { useCallback, useEffect, useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import api from '../services/api';
import { extractErrorMessage, formatDateTime } from '../utils/constants';

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/api/notifications', {
        params: { unread_only: unreadOnly },
      });
      setNotifications(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [unreadOnly]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const markRead = async (id) => {
    try {
      await api.patch(`/api/notifications/${id}/read`);
      await loadNotifications();
      window.dispatchEvent(new Event('lf-notifications-updated'));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const markAllRead = async () => {
    try {
      await api.patch('/api/notifications/read-all');
      await loadNotifications();
      window.dispatchEvent(new Event('lf-notifications-updated'));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div style={{ maxWidth: 880, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications</h1>
          <p className="page-subtitle">
            Alerts for AI matches, expressed interest, and ownership claim reviews.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setUnreadOnly((p) => !p)}
          >
            {unreadOnly ? 'Show All' : 'Unread Only'}
          </button>
          <button type="button" className="btn btn-primary btn-sm" onClick={markAllRead}>
            <CheckCheck size={15} /> Mark All Read
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {loading ? (
        <div className="card">Loading notifications...</div>
      ) : notifications.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <Bell size={28} color="#64748b" />
          <p style={{ color: 'var(--text-secondary)', marginTop: 10 }}>No notifications to show.</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {notifications.map((n) => (
            <div
              key={n.id}
              className="card"
              style={{
                borderLeft: n.is_read ? '4px solid var(--border)' : '4px solid var(--primary)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'flex-start',
                gap: 16,
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <strong>{n.title}</strong>
                  {!n.is_read && <span className="badge badge-blue">New</span>}
                </div>
                <p style={{ margin: '6px 0', color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
                  {n.message}
                </p>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  {formatDateTime(n.created_at)}
                </span>
              </div>
              {!n.is_read && (
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => markRead(n.id)}>
                  Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
