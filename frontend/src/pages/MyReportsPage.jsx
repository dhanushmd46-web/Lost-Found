import { useCallback, useEffect, useState } from 'react';
import { Pencil, Trash2 } from 'lucide-react';
import ItemCard from '../components/ItemCard';
import ItemForm from '../components/ItemForm';
import LiveLocationControls from '../components/LiveLocationControls';
import LiveLocationPanel from '../components/LiveLocationPanel';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import api from '../services/api';
import { extractErrorMessage, formatDateTime } from '../utils/constants';

export default function MyReportsPage() {
  const [lostItems, setLostItems] = useState([]);
  const [foundItems, setFoundItems] = useState([]);
  const [claims, setClaims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ type: '', text: '' });
  const [editing, setEditing] = useState(null); // { mode: 'lost' | 'found', item }

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [lostRes, foundRes, claimsRes] = await Promise.all([
        api.get('/api/lost-items', { params: { mine: true, page_size: 50 } }),
        api.get('/api/found-items', { params: { mine: true, page_size: 50 } }),
        api.get('/api/claims'),
      ]);
      setLostItems(lostRes.data.items || []);
      setFoundItems(foundRes.data.items || []);
      setClaims(claimsRes.data || []);
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleOpenEdit = async (mode, item) => {
    try {
      const endpoint = mode === 'lost' ? `/api/lost-items/${item.id}` : `/api/found-items/${item.id}`;
      const { data } = await api.get(endpoint);
      setEditing({ mode, item: data });
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleUpdate = async (formData) => {
    if (!editing) return;
    const endpoint =
      editing.mode === 'lost'
        ? `/api/lost-items/${editing.item.id}`
        : `/api/found-items/${editing.item.id}`;
    await api.put(endpoint, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    setEditing(null);
    setBanner({ type: 'success', text: 'Report updated and AI matches recalculated.' });
    await loadAll();
  };

  const handleDelete = async (mode, id) => {
    if (!window.confirm('Are you sure you want to delete this report?')) return;
    try {
      const endpoint = mode === 'lost' ? `/api/lost-items/${id}` : `/api/found-items/${id}`;
      await api.delete(endpoint);
      setBanner({ type: 'success', text: 'Report deleted successfully.' });
      await loadAll();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  if (loading) return <div className="card">Loading your reports...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">My Reports &amp; Ownership Claims</h1>
          <p className="page-subtitle">Edit or remove your personal reports and track claim decisions.</p>
        </div>
      </div>

      {banner.text && (
        <div className={`alert ${banner.type === 'error' ? 'alert-error' : 'alert-success'}`}>
          {banner.text}
        </div>
      )}

      <section style={{ marginBottom: 32 }}>
        <h2 className="section-title">My Lost Item Reports ({lostItems.length})</h2>
        {lostItems.length === 0 ? (
          <div className="card" style={{ color: 'var(--text-muted)' }}>
            You haven&apos;t submitted any lost item reports yet.
          </div>
        ) : (
          <div className="cards-grid">
            {lostItems.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                type="lost"
                actions={
                  <>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleOpenEdit('lost', item)}>
                      <Pencil size={14} /> Edit
                    </button>
                    {item.status !== 'Resolved' && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete('lost', item.id)}>
                        <Trash2 size={14} /> Delete
                      </button>
                    )}
                  </>
                }
              />
            ))}
          </div>
        )}
      </section>

      <section style={{ marginBottom: 32 }}>
        <h2 className="section-title">My Found Item Reports ({foundItems.length})</h2>
        {foundItems.length === 0 ? (
          <div className="card" style={{ color: 'var(--text-muted)' }}>
            You haven&apos;t submitted any found item reports yet.
          </div>
        ) : (
          <div className="cards-grid">
            {foundItems.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                type="found"
                actions={
                  <>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleOpenEdit('found', item)}>
                      <Pencil size={14} /> Edit
                    </button>
                    {item.status !== 'Resolved' && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete('found', item.id)}>
                        <Trash2 size={14} /> Delete
                      </button>
                    )}
                  </>
                }
                footer={
                  <>
                    <LiveLocationPanel item={item} compact />
                    {item.status !== 'Resolved' && (
                      <LiveLocationControls item={item} onUpdated={loadAll} />
                    )}
                  </>
                }
              />
            ))}
          </div>
        )}
      </section>

      <section>
        <h2 className="section-title">My Submitted Ownership Claims ({claims.length})</h2>
        <div className="card table-wrap">
          {claims.length === 0 ? (
            <p style={{ color: 'var(--text-muted)', margin: 0 }}>No ownership claims submitted yet.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Match</th>
                  <th>Status</th>
                  <th>Submitted</th>
                  <th>Reviewer Notes</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((c) => (
                  <tr key={c.id}>
                    <td>#{c.id}</td>
                    <td>
                      {c.lost_item_name} ↔ {c.found_item_name}
                    </td>
                    <td>
                      <StatusBadge value={c.status} />
                    </td>
                    <td>{formatDateTime(c.created_at)}</td>
                    <td>{c.review_notes || 'Pending administrator review'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </section>

      <Modal
        isOpen={Boolean(editing)}
        onClose={() => setEditing(null)}
        title={`Edit ${editing?.mode === 'lost' ? 'Lost' : 'Found'} Item Report`}
      >
        {editing && (
          <ItemForm
            mode={editing.mode}
            initialValues={editing.item}
            onSubmit={handleUpdate}
            submitLabel="Save Changes"
            allowStatus
          />
        )}
      </Modal>
    </div>
  );
}
