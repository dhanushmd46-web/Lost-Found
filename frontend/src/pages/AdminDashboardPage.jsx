import { useCallback, useEffect, useState } from 'react';
import { Check, RefreshCw, ShieldCheck, Trash2, Users, X } from 'lucide-react';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../hooks/useAuth';
import api from '../services/api';
import { extractErrorMessage, formatDate, formatDateTime } from '../utils/constants';

export default function AdminDashboardPage() {
  const { user: currentAdmin } = useAuth();
  const [tab, setTab] = useState('claims');
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [claims, setClaims] = useState([]);
  const [reports, setReports] = useState({ lost_items: [], found_items: [] });
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: '', text: '' });

  const [reviewTarget, setReviewTarget] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    try {
      const [statsRes, usersRes, claimsRes, reportsRes] = await Promise.all([
        api.get('/api/admin/statistics'),
        api.get('/api/admin/users'),
        api.get('/api/claims'),
        api.get('/api/admin/reports'),
      ]);
      setStats(statsRes.data);
      setUsers(usersRes.data);
      setClaims(claimsRes.data);
      setReports(reportsRes.data);
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleToggleUser = async (targetUser) => {
    try {
      await api.patch(`/api/admin/users/${targetUser.id}/status`, {
        is_active: !targetUser.is_active,
      });
      setBanner({
        type: 'success',
        text: `User '${targetUser.username}' ${targetUser.is_active ? 'suspended' : 'reactivated'}.`,
      });
      await loadAdminData();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleReviewClaim = async (decision) => {
    if (!reviewTarget) return;
    try {
      await api.patch(`/api/claims/${reviewTarget.id}/review`, {
        status: decision,
        review_notes: reviewNotes.trim() || undefined,
      });
      setReviewTarget(null);
      setReviewNotes('');
      setBanner({ type: 'success', text: `Claim #${reviewTarget.id} marked as ${decision}.` });
      await loadAdminData();
      window.dispatchEvent(new Event('lf-notifications-updated'));
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleDeleteReport = async (type, id) => {
    if (!window.confirm(`Delete this ${type} report permanently?`)) return;
    try {
      await api.delete(`/api/admin/reports/${type}/${id}`);
      setBanner({ type: 'success', text: 'Report removed by administrator.' });
      await loadAdminData();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleRunGlobalMatching = async () => {
    try {
      const { data } = await api.post('/api/matches/run', {});
      setBanner({
        type: 'success',
        text: `Global AI matching complete (${data.engine_mode}): ${data.matches_created} created, ${data.matches_updated} updated.`,
      });
      await loadAdminData();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  if (loading) return <div className="card">Loading Admin Dashboard...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <ShieldCheck size={24} color="#4f46e5" />
            <h1 className="page-title">Administrator Dashboard</h1>
          </div>
          <p className="page-subtitle">
            Platform oversight, ownership claim verification, user moderation, and report management.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={handleRunGlobalMatching}>
          <RefreshCw size={16} /> Run Global AI Match
        </button>
      </div>

      {banner.text && (
        <div className={`alert ${banner.type === 'error' ? 'alert-error' : 'alert-success'}`}>
          {banner.text}
        </div>
      )}

      <div className="stats-grid">
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Users</div>
            <div className="stat-value">{stats?.total_users ?? 0}</div>
          </div>
          <Users size={22} color="#2563eb" />
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Administrators</div>
            <div className="stat-value">{stats?.total_administrators ?? 0}</div>
          </div>
          <ShieldCheck size={22} color="#4f46e5" />
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Lost Reports</div>
            <div className="stat-value">{stats?.total_lost_reports ?? 0}</div>
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Found Reports</div>
            <div className="stat-value">{stats?.total_found_reports ?? 0}</div>
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Matches</div>
            <div className="stat-value">{stats?.total_matches ?? 0}</div>
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Pending Claims</div>
            <div className="stat-value" style={{ color: 'var(--warning)' }}>
              {stats?.pending_claims ?? 0}
            </div>
          </div>
        </div>
      </div>

      <div className="tabs">
        <button type="button" className={`tab-btn${tab === 'claims' ? ' active' : ''}`} onClick={() => setTab('claims')}>
          Ownership Claims ({claims.length})
        </button>
        <button type="button" className={`tab-btn${tab === 'users' ? ' active' : ''}`} onClick={() => setTab('users')}>
          Users ({users.length})
        </button>
        <button type="button" className={`tab-btn${tab === 'reports' ? ' active' : ''}`} onClick={() => setTab('reports')}>
          Reports ({reports.lost_items.length + reports.found_items.length})
        </button>
      </div>

      {tab === 'claims' && (
        <div className="card table-wrap">
          {claims.length === 0 ? (
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>No ownership claims submitted yet.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Claimant</th>
                  <th>Items &amp; Score</th>
                  <th>Private Verification Details</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((c) => (
                  <tr key={c.id}>
                    <td>#{c.id}</td>
                    <td>
                      <strong>{c.claimant_username}</strong>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{c.claimant_full_name}</div>
                    </td>
                    <td>
                      {c.lost_item_name} ↔ {c.found_item_name}
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        AI Score: {c.similarity_score?.toFixed(1)}%
                      </div>
                    </td>
                    <td style={{ maxWidth: 280 }}>{c.private_verification_details}</td>
                    <td>
                      <StatusBadge value={c.status} />
                      {c.reviewed_at && (
                        <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: 4 }}>
                          {formatDateTime(c.reviewed_at)}
                        </div>
                      )}
                    </td>
                    <td>
                      {c.status === 'Pending' && c.claimant_id !== currentAdmin?.id ? (
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => {
                            setReviewTarget(c);
                            setReviewNotes('');
                          }}
                        >
                          Review
                        </button>
                      ) : (
                        <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                          {c.claimant_id === currentAdmin?.id ? 'Own claim' : c.review_notes || 'Reviewed'}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === 'users' && (
        <div className="card table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Full Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td><strong>{u.username}</strong></td>
                  <td>{u.full_name}</td>
                  <td>{u.email}</td>
                  <td><StatusBadge value={u.role} /></td>
                  <td><StatusBadge value={u.is_active ? 'active-account' : 'suspended'} /></td>
                  <td>
                    {u.role !== 'admin' ? (
                      <button
                        type="button"
                        className={`btn btn-sm ${u.is_active ? 'btn-danger' : 'btn-success'}`}
                        onClick={() => handleToggleUser(u)}
                      >
                        {u.is_active ? 'Suspend' : 'Activate'}
                      </button>
                    ) : (
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Protected</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'reports' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="card table-wrap">
            <h3 style={{ marginTop: 0 }}>Lost Reports ({reports.lost_items.length})</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Reporter</th>
                  <th>Location / Date</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {reports.lost_items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.item_name}</strong> ({item.category})
                    </td>
                    <td>{item.reporter_username}</td>
                    <td>
                      {item.location} • {formatDate(item.lost_date)}
                    </td>
                    <td><StatusBadge value={item.status} /></td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDeleteReport('lost', item.id)}
                      >
                        <Trash2 size={14} /> Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card table-wrap">
            <h3 style={{ marginTop: 0 }}>Found Reports ({reports.found_items.length})</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Reporter</th>
                  <th>Location / Date</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {reports.found_items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.item_name}</strong> ({item.category})
                    </td>
                    <td>{item.reporter_username}</td>
                    <td>
                      {item.location} • {formatDate(item.found_date)}
                    </td>
                    <td><StatusBadge value={item.status} /></td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDeleteReport('found', item.id)}
                      >
                        <Trash2 size={14} /> Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        isOpen={Boolean(reviewTarget)}
        onClose={() => setReviewTarget(null)}
        title={`Review Ownership Claim #${reviewTarget?.id}`}
      >
        {reviewTarget && (
          <div>
            <div className="card" style={{ background: 'var(--surface-muted)', padding: 14, marginBottom: 14 }}>
              <div><strong>Claimant:</strong> {reviewTarget.claimant_username} ({reviewTarget.claimant_full_name})</div>
              <div><strong>Match:</strong> {reviewTarget.lost_item_name} ↔ {reviewTarget.found_item_name}</div>
              <div><strong>AI Score:</strong> {reviewTarget.similarity_score?.toFixed(1)}%</div>
              <div style={{ marginTop: 8 }}>
                <strong>Private Verification Answer:</strong>
                <p style={{ margin: '4px 0 0' }}>{reviewTarget.private_verification_details}</p>
              </div>
            </div>

            <div className="form-group" style={{ marginBottom: 16 }}>
              <label className="form-label" htmlFor="review_notes">
                Review Notes (optional)
              </label>
              <textarea
                id="review_notes"
                className="textarea"
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                placeholder="Explain approval or rejection reason..."
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
              <button type="button" className="btn btn-danger" onClick={() => handleReviewClaim('Rejected')}>
                <X size={15} /> Reject Claim
              </button>
              <button type="button" className="btn btn-success" onClick={() => handleReviewClaim('Approved')}>
                <Check size={15} /> Approve Claim
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
