import { Calendar, ImageOff, MapPin, Palette, Tag } from 'lucide-react';
import { formatDate, resolveImageUrl } from '../utils/constants';
import StatusBadge from './StatusBadge';

export default function ItemCard({ item, type, onView, actions, footer }) {
  const dateValue = type === 'lost' ? item.lost_date : item.found_date;
  const imageUrl = resolveImageUrl(item.image_path);

  return (
    <article className="card card-hover" style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {imageUrl ? (
        <img src={imageUrl} alt={item.item_name} className="item-image" />
      ) : (
        <div className="item-image-placeholder">
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <ImageOff size={16} />
            <span>No photo attached</span>
          </div>
        </div>
      )}

      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
        <div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 6 }}>
            <span className="badge badge-slate">
              {type === 'lost' ? 'Lost Report' : 'Found Report'}
            </span>
            {type === 'found' && item.live_location_enabled && (
              <span className="badge badge-green">
                <span className="live-dot" /> Live Location
              </span>
            )}
          </div>
          <h3 style={{ margin: '2px 0 0', fontSize: '1.08rem', fontWeight: 700 }}>{item.item_name}</h3>
        </div>
        <StatusBadge value={item.status} />
      </div>

      <p
        style={{
          margin: '10px 0 0',
          color: 'var(--text-secondary)',
          fontSize: '0.9rem',
          flex: 1,
        }}
      >
        {item.description.length > 130 ? `${item.description.slice(0, 127)}...` : item.description}
      </p>

      <div className="meta-row">
        <span className="meta-item">
          <Tag size={14} /> {item.category}
        </span>
        <span className="meta-item">
          <Palette size={14} /> {item.colour}
        </span>
        <span className="meta-item">
          <MapPin size={14} /> {item.location}
        </span>
        <span className="meta-item">
          <Calendar size={14} /> {formatDate(dateValue)}
        </span>
      </div>

      <div style={{ display: 'flex', gap: 8, marginTop: 16, flexWrap: 'wrap' }}>
        {onView && (
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => onView(item)}>
            View Details
          </button>
        )}
        {actions}
      </div>
      {footer}
    </article>
  );
}
