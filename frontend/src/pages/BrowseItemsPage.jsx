import { useCallback, useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import ItemCard from '../components/ItemCard';
import LiveLocationPanel from '../components/LiveLocationPanel';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import api from '../services/api';
import {
  ITEM_CATEGORIES,
  ITEM_STATUSES,
  extractErrorMessage,
  formatDate,
  resolveImageUrl,
} from '../utils/constants';

export default function BrowseItemsPage() {
  const [activeTab, setActiveTab] = useState('lost');
  const [filters, setFilters] = useState({
    search: '',
    category: '',
    location: '',
    status: '',
    date_from: '',
    date_to: '',
    sort_by: 'created_at',
    sort_order: 'desc',
    page: 1,
  });
  const [data, setData] = useState({ items: [], total: 0, page: 1, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedItem, setSelectedItem] = useState(null);

  const fetchItems = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const endpoint = activeTab === 'lost' ? '/api/lost-items' : '/api/found-items';
      const params = { page: filters.page, page_size: 9, sort_by: filters.sort_by, sort_order: filters.sort_order };
      if (filters.search.trim()) params.search = filters.search.trim();
      if (filters.category) params.category = filters.category;
      if (filters.location.trim()) params.location = filters.location.trim();
      if (filters.status) params.status = filters.status;
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;

      const res = await api.get(endpoint, { params });
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeTab, filters]);

  useEffect(() => {
    fetchItems();
  }, [fetchItems]);

  const handleFilterChange = (e) => {
    const { name, value } = e.target;
    setFilters((prev) => ({ ...prev, [name]: value, page: 1 }));
  };

  const resetFilters = () => {
    setFilters({
      search: '',
      category: '',
      location: '',
      status: '',
      date_from: '',
      date_to: '',
      sort_by: 'created_at',
      sort_order: 'desc',
      page: 1,
    });
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Browse Lost &amp; Found Reports</h1>
          <p className="page-subtitle">
            Search and filter community reports. Private identifying clues are hidden to protect true owners.
          </p>
        </div>
      </div>

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn${activeTab === 'lost' ? ' active' : ''}`}
          onClick={() => {
            setActiveTab('lost');
            setFilters((p) => ({ ...p, page: 1 }));
          }}
        >
          Lost Items
        </button>
        <button
          type="button"
          className={`tab-btn${activeTab === 'found' ? ' active' : ''}`}
          onClick={() => {
            setActiveTab('found');
            setFilters((p) => ({ ...p, page: 1 }));
          }}
        >
          Found Items
        </button>
      </div>

      <div className="card" style={{ marginBottom: 22 }}>
        <div className="form-grid">
          <div className="form-group">
            <label className="form-label" htmlFor="search">
              Search
            </label>
            <div style={{ position: 'relative' }}>
              <input
                id="search"
                name="search"
                className="input"
                value={filters.search}
                onChange={handleFilterChange}
                placeholder="Name, description, colour, location..."
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="category">
              Category
            </label>
            <select id="category" name="category" className="select" value={filters.category} onChange={handleFilterChange}>
              <option value="">All Categories</option>
              {ITEM_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="location">
              Location
            </label>
            <input
              id="location"
              name="location"
              className="input"
              value={filters.location}
              onChange={handleFilterChange}
              placeholder="Filter by location..."
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="status">
              Status
            </label>
            <select id="status" name="status" className="select" value={filters.status} onChange={handleFilterChange}>
              <option value="">All Statuses</option>
              {ITEM_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="date_from">
              Date From
            </label>
            <input id="date_from" type="date" name="date_from" className="input" value={filters.date_from} onChange={handleFilterChange} />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="date_to">
              Date To
            </label>
            <input id="date_to" type="date" name="date_to" className="input" value={filters.date_to} onChange={handleFilterChange} />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="sort_by">
              Sort By
            </label>
            <select id="sort_by" name="sort_by" className="select" value={filters.sort_by} onChange={handleFilterChange}>
              <option value="created_at">Newest Reported</option>
              <option value="date">{activeTab === 'lost' ? 'Lost Date' : 'Found Date'}</option>
              <option value="item_name">Item Name</option>
              <option value="status">Status</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="sort_order">
              Order
            </label>
            <select id="sort_order" name="sort_order" className="select" value={filters.sort_order} onChange={handleFilterChange}>
              <option value="desc">Descending</option>
              <option value="asc">Ascending</option>
            </select>
          </div>
        </div>

        <div style={{ marginTop: 14, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
            Showing {data.items.length} of {data.total} {activeTab} report(s)
          </span>
          <button type="button" className="btn btn-secondary btn-sm" onClick={resetFilters}>
            Reset Filters
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {loading ? (
        <div className="card">Searching reports...</div>
      ) : data.items.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <Search size={28} color="#64748b" />
          <p style={{ marginTop: 10, color: 'var(--text-secondary)' }}>No matching {activeTab} reports found.</p>
        </div>
      ) : (
        <div className="cards-grid">
          {data.items.map((item) => (
            <ItemCard key={item.id} item={item} type={activeTab} onView={setSelectedItem} />
          ))}
        </div>
      )}

      {data.total_pages > 1 && (
        <div className="pagination">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={filters.page <= 1}
            onClick={() => setFilters((p) => ({ ...p, page: p.page - 1 }))}
          >
            Previous
          </button>
          <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
            Page {data.page} of {data.total_pages}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={filters.page >= data.total_pages}
            onClick={() => setFilters((p) => ({ ...p, page: p.page + 1 }))}
          >
            Next
          </button>
        </div>
      )}

      <Modal
        isOpen={Boolean(selectedItem)}
        onClose={() => setSelectedItem(null)}
        title={selectedItem?.item_name || 'Item Details'}
      >
        {selectedItem && (
          <div>
            {resolveImageUrl(selectedItem.image_path) && (
              <img
                src={resolveImageUrl(selectedItem.image_path)}
                alt={selectedItem.item_name}
                className="item-image"
                style={{ height: 240 }}
              />
            )}
            <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
              <StatusBadge value={selectedItem.status} />
              <span className="badge badge-slate">{selectedItem.category}</span>
            </div>
            <p style={{ marginTop: 0 }}>{selectedItem.description}</p>
            <div className="card" style={{ background: 'var(--surface-muted)', padding: 14 }}>
              <div><strong>Colour:</strong> {selectedItem.colour}</div>
              <div><strong>Location:</strong> {selectedItem.location}</div>
              <div>
                <strong>{activeTab === 'lost' ? 'Lost Date' : 'Found Date'}:</strong>{' '}
                {formatDate(activeTab === 'lost' ? selectedItem.lost_date : selectedItem.found_date)}
              </div>
              <div><strong>Reported by:</strong> {selectedItem.reporter_username || 'Community Member'}</div>
            </div>
            {activeTab === 'found' && <LiveLocationPanel item={selectedItem} />}
          </div>
        )}
      </Modal>
    </div>
  );
}
