import { useNavigate } from 'react-router-dom';
import ItemForm from '../components/ItemForm';
import api from '../services/api';

export default function ReportFoundPage() {
  const navigate = useNavigate();

  const handleCreate = async (formData) => {
    await api.post('/api/found-items', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    window.dispatchEvent(new Event('lf-notifications-updated'));
    navigate('/matches');
  };

  return (
    <div style={{ maxWidth: 840, margin: '0 auto' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Report a Found Item</h1>
          <p className="page-subtitle">
            Help return a found item. Keep secret identifying details private so true owners can verify ownership.
          </p>
        </div>
      </div>

      <div className="card">
        <ItemForm mode="found" onSubmit={handleCreate} submitLabel="Submit Found Item Report" />
      </div>
    </div>
  );
}
