import { useState } from 'react';
import { UserCheck } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../hooks/useAuth';
import api from '../services/api';
import { extractErrorMessage, formatDateTime } from '../utils/constants';

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [message, setMessage] = useState({ type: '', text: '' });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage({ type: '', text: '' });
    setSaving(true);
    try {
      const { data } = await api.patch('/api/auth/me', {
        full_name: fullName.trim(),
        email: email.trim(),
      });
      setUser(data);
      setMessage({ type: 'success', text: 'Profile updated successfully.' });
    } catch (err) {
      setMessage({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ maxWidth: 680, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">My Profile</h1>
          <p className="page-subtitle">Manage your personal account details.</p>
        </div>
      </div>

      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <UserCheck size={20} color="#2563eb" />
            <strong>@{user?.username}</strong>
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <StatusBadge value={user?.role} />
            <StatusBadge value={user?.is_active ? 'active-account' : 'suspended'} />
          </div>
        </div>

        {message.text && (
          <div className={`alert ${message.type === 'error' ? 'alert-error' : 'alert-success'}`}>
            {message.text}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group" style={{ marginBottom: 14 }}>
            <label className="form-label" htmlFor="full_name">
              Full Name
            </label>
            <input
              id="full_name"
              className="input"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
          </div>

          <div className="form-group" style={{ marginBottom: 14 }}>
            <label className="form-label" htmlFor="email">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 18 }}>
            Member since {formatDateTime(user?.created_at)}. Account roles are managed strictly by backend security policy.
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving...' : 'Update Profile'}
          </button>
        </form>
      </div>
    </div>
  );
}
