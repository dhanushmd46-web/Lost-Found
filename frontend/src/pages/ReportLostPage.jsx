import { useNavigate } from 'react-router-dom';
import ItemForm from '../components/ItemForm';
import api from '../services/api';

export default function ReportLostPage() {
  const navigate = useNavigate();

  const handleCreate = async (formData) => {
    await api.post('/api/lost-items', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    window.dispatchEvent(new Event('lf-notifications-updated'));
    navigate('/matches');
  };

  return (
    <div style={{ maxWidth: 840, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Report a Lost Item</h1>
          <p className="page-subtitle">
            Submit details about your lost item. Our AI engine will immediately search for matching found items.
          </p>
        </div>
      </div>

      <div className="card">
        <ItemForm mode="lost" onSubmit={handleCreate} submitLabel="Submit Lost Item Report" />
      </div>
    </div>
  );
}
