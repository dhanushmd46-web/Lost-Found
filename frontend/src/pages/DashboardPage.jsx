import { useEffect, useState } from 'react';
import { Bell, CheckCircle2, FileSearch, PackageCheck, PlusCircle, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import api from '../services/api';
import { extractErrorMessage, formatDateTime } from '../utils/constants';

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadSummary() {
      try {
        const { data } = await api.get('/api/dashboard/summary');
        if (active) setSummary(data);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadSummary();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className="card">Loading your dashboard...</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome, {user?.full_name}</h1>
          <p className="page-subtitle">
            Track your lost and found reports, potential AI matches, and ownership claims.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          <Link to="/report-lost" className="btn btn-primary">
            <PlusCircle size={16} /> Report Lost Item
          </Link>
          <Link to="/report-found" className="btn btn-success">
            <PlusCircle size={16} /> Report Found Item
          </Link>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="stats-grid">
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Lost Reports</div>
            <div className="stat-value">{summary?.total_lost_reports ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: '#eff6ff', color: '#2563eb' }}>
            <FileSearch size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Total Found Reports</div>
            <div className="stat-value">{summary?.total_found_reports ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: '#ecfdf5', color: '#059669' }}>
            <PackageCheck size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Potential Matches</div>
            <div className="stat-value">{summary?.potential_matches ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: '#eef2ff', color: '#4f46e5' }}>
            <Sparkles size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Resolved Reports</div>
            <div className="stat-value">{summary?.resolved_reports ?? 0}</div>
          </div>
          <div className="stat-icon" style={{ background: '#fffbeb', color: '#d97706' }}>
            <CheckCircle2 size={22} />
          </div>
        </div>
      </div>

      <div className="form-grid">
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <h2 className="section-title" style={{ margin: 0 }}>
              Recent Activity
            </h2>
            <Link to="/notifications" className="btn btn-ghost btn-sm">
              <Bell size={15} /> {summary?.unread_notifications ?? 0} unread
            </Link>
          </div>
          {!summary?.recent_activities?.length ? (
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>
              No activity yet. Report a lost or found item to get started.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {summary.recent_activities.map((act, idx) => (
                <div
                  key={idx}
                  style={{
                    paddingBottom: 12,
                    borderBottom: '1px solid var(--border)',
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: '0.93rem' }}>{act.title}</div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                    {act.subtitle}
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: 4 }}>
                    {formatDateTime(act.timestamp)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <h2 className="section-title">Quick Actions</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <Link to="/matches" className="btn btn-secondary" style={{ justifyContent: 'flex-start' }}>
              <Sparkles size={16} /> View Potential AI Matches ({summary?.potential_matches ?? 0})
            </Link>
            <Link to="/my-reports" className="btn btn-secondary" style={{ justifyContent: 'flex-start' }}>
              <FileSearch size={16} /> Manage My Reports &amp; Claims ({summary?.pending_claims ?? 0} pending claims)
            </Link>
            <Link to="/browse" className="btn btn-secondary" style={{ justifyContent: 'flex-start' }}>
              <PackageCheck size={16} /> Browse &amp; Search All Community Reports
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
