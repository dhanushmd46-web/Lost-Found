import { useState } from 'react';
import { ITEM_CATEGORIES, ITEM_STATUSES, extractErrorMessage } from '../utils/constants';
import PlaceSearchPicker from './PlaceSearchPicker';

export default function ItemForm({
  mode = 'lost',
  initialValues = null,
  onSubmit,
  submitLabel,
  allowStatus = false,
}) {
  const isLost = mode === 'lost';
  const dateField = isLost ? 'lost_date' : 'found_date';
  const privateField = isLost ? 'additional_identifying_info' : 'additional_identifying_details';

  const [form, setForm] = useState({
    item_name: initialValues?.item_name || '',
    category: initialValues?.category || ITEM_CATEGORIES[0],
    description: initialValues?.description || '',
    colour: initialValues?.colour || '',
    location: initialValues?.location || '',
    [dateField]: initialValues?.[dateField] || new Date().toISOString().slice(0, 10),
    [privateField]: initialValues?.[privateField] || '',
    status: initialValues?.status || 'Active',
    live_location_enabled: Boolean(initialValues?.live_location_enabled),
    latitude: initialValues?.latitude != null ? String(initialValues.latitude) : '',
    longitude: initialValues?.longitude != null ? String(initialValues.longitude) : '',
    live_location_label: initialValues?.live_location_label || '',
  });
  const [imageFile, setImageFile] = useState(null);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handlePlacePicked = ({ locationName, latitude, longitude }) => {
    setForm((prev) => ({
      ...prev,
      location: locationName || prev.location,
      latitude: latitude != null ? String(latitude) : prev.latitude,
      longitude: longitude != null ? String(longitude) : prev.longitude,
      live_location_enabled: !isLost ? true : prev.live_location_enabled,
      live_location_label:
        !isLost && locationName && !prev.live_location_label
          ? locationName
          : prev.live_location_label,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!isLost && form.live_location_enabled && (!form.latitude.trim() || !form.longitude.trim())) {
      setError('Please search a village/place or capture GPS coordinates to enable live location sharing.');
      return;
    }

    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append('item_name', form.item_name.trim());
      fd.append('category', form.category);
      fd.append('description', form.description.trim());
      fd.append('colour', form.colour.trim());
      fd.append('location', form.location.trim());
      fd.append(dateField, form[dateField]);
      if (form[privateField]?.trim()) {
        fd.append(privateField, form[privateField].trim());
      }
      if (allowStatus && form.status) {
        fd.append('status', form.status);
      }
      if (form.latitude.trim() && form.longitude.trim()) {
        fd.append('latitude', form.latitude.trim());
        fd.append('longitude', form.longitude.trim());
      }
      if (!isLost) {
        fd.append('live_location_enabled', form.live_location_enabled ? 'true' : 'false');
        if (form.live_location_label.trim()) {
          fd.append('live_location_label', form.live_location_label.trim());
        }
      }
      if (imageFile) {
        fd.append('image', imageFile);
      }
      await onSubmit(fd);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="form-grid">
        <div className="form-group">
          <label className="form-label" htmlFor="item_name">
            Item Name *
          </label>
          <input
            id="item_name"
            name="item_name"
            className="input"
            value={form.item_name}
            onChange={handleChange}
            placeholder={isLost ? 'e.g. Black Leather Wallet' : 'e.g. Dark Brown Leather Wallet'}
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="category">
            Category *
          </label>
          <select
            id="category"
            name="category"
            className="select"
            value={form.category}
            onChange={handleChange}
            required
          >
            {ITEM_CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="colour">
            Colour *
          </label>
          <input
            id="colour"
            name="colour"
            className="input"
            value={form.colour}
            onChange={handleChange}
            placeholder="e.g. Black, Dark Brown, Silver"
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="location">
            {isLost ? 'Lost Location *' : 'Found Location *'}
          </label>
          <input
            id="location"
            name="location"
            className="input"
            value={form.location}
            onChange={handleChange}
            placeholder="Select from search below or type location..."
            required
          />
        </div>

        <div className="form-group full">
          <PlaceSearchPicker
            mode={mode}
            latitude={form.latitude}
            longitude={form.longitude}
            onSelectPlace={handlePlacePicked}
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor={dateField}>
            {isLost ? 'Lost Date *' : 'Found Date *'}
          </label>
          <input
            id={dateField}
            type="date"
            name={dateField}
            className="input"
            max={new Date().toISOString().slice(0, 10)}
            value={form[dateField]}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="image">
            Optional Item Image (JPG, PNG, WEBP, max 5 MB)
          </label>
          <input
            id="image"
            type="file"
            accept="image/jpeg,image/png,image/webp,image/gif"
            className="input"
            onChange={(e) => setImageFile(e.target.files?.[0] || null)}
          />
        </div>

        {allowStatus && (
          <div className="form-group">
            <label className="form-label" htmlFor="status">
              Report Status
            </label>
            <select id="status" name="status" className="select" value={form.status} onChange={handleChange}>
              {ITEM_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="form-group full">
          <label className="form-label" htmlFor="description">
            Description *
          </label>
          <textarea
            id="description"
            name="description"
            className="textarea"
            value={form.description}
            onChange={handleChange}
            placeholder="Describe distinguishing visible features, brand, size, and surroundings..."
            required
          />
        </div>

        {!isLost && (
          <div className="form-group full">
            <div className="card" style={{ background: 'var(--surface-muted)', padding: 16 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  name="live_location_enabled"
                  checked={form.live_location_enabled}
                  onChange={handleChange}
                />
                <span>Enable Live Location Sharing (lets the lost item owner see live map &amp; directions)</span>
              </label>

              {form.live_location_enabled && (
                <div className="form-grid" style={{ marginTop: 12 }}>
                  <div className="form-group">
                    <label className="form-label" htmlFor="latitude">
                      Latitude *
                    </label>
                    <input
                      id="latitude"
                      name="latitude"
                      type="number"
                      step="any"
                      className="input"
                      value={form.latitude}
                      onChange={handleChange}
                      placeholder="e.g. 12.9716"
                      required={form.live_location_enabled}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label" htmlFor="longitude">
                      Longitude *
                    </label>
                    <input
                      id="longitude"
                      name="longitude"
                      type="number"
                      step="any"
                      className="input"
                      value={form.longitude}
                      onChange={handleChange}
                      placeholder="e.g. 77.5946"
                      required={form.live_location_enabled}
                    />
                  </div>
                  <div className="form-group full">
                    <label className="form-label" htmlFor="live_location_label">
                      Live Location Note (Optional)
                    </label>
                    <input
                      id="live_location_label"
                      name="live_location_label"
                      className="input"
                      value={form.live_location_label}
                      onChange={handleChange}
                      placeholder="e.g. Currently near village bus stand / moving toward town"
                    />
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="form-group full">
          <label className="form-label" htmlFor={privateField}>
            {isLost
              ? 'Additional Identifying Information (Kept Private)'
              : 'Additional Identifying Details (Kept Private for Verification)'}
          </label>
          <textarea
            id={privateField}
            name={privateField}
            className="textarea"
            value={form[privateField]}
            onChange={handleChange}
            placeholder="Details only the true owner/finder knows (e.g. serial number, engraved initials, contents). Never displayed publicly."
          />
          <span className="form-hint">
            Protected: Never shown on public listings; only visible to you and authorized administrators.
          </span>
        </div>
      </div>

      <div style={{ marginTop: 20, display: 'flex', justifyContent: 'flex-end' }}>
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? 'Submitting...' : submitLabel || (isLost ? 'Submit Lost Report' : 'Submit Found Report')}
        </button>
      </div>
    </form>
  );
}
