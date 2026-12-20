import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, HeartHandshake, RefreshCw, ShieldAlert, Sparkles } from 'lucide-react';
import LiveLocationControls from '../components/LiveLocationControls';
import LiveLocationPanel from '../components/LiveLocationPanel';
import Modal from '../components/Modal';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../hooks/useAuth';
import api from '../services/api';
import { extractErrorMessage, formatDate, resolveImageUrl } from '../utils/constants';

export default function MatchesPage() {
  const { user, isAdmin } = useAuth();
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [banner, setBanner] = useState({ type: '', text: '' });
  const [claimModalMatch, setClaimModalMatch] = useState(null);
  const [verificationDetails, setVerificationDetails] = useState('');
  const [submittingClaim, setSubmittingClaim] = useState(false);

  const loadMatches = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/api/matches');
      setMatches(data);
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMatches();
  }, [loadMatches]);

  const handleRunMatching = async () => {
    setRunning(true);
    setBanner({ type: '', text: '' });
    try {
      const { data } = await api.post('/api/matches/run', {});
      setBanner({
        type: 'success',
        text: `AI matching completed (${data.engine_mode}): ${data.matches_created} new match(es), ${data.matches_updated} updated across ${data.total_evaluated} pair(s).`,
      });
      await loadMatches();
      window.dispatchEvent(new Event('lf-notifications-updated'));
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setRunning(false);
    }
  };

  const handleInterest = async (matchId) => {
    try {
      await api.post(`/api/matches/${matchId}/interest`);
      setBanner({ type: 'success', text: 'Interest recorded and the other party has been notified.' });
      await loadMatches();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleRecover = async (matchId) => {
    try {
      await api.post(`/api/matches/${matchId}/recover`);
      setBanner({ type: 'success', text: 'Item marked as recovered and reports resolved!' });
      await loadMatches();
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    }
  };

  const handleClaimSubmit = async (e) => {
    e.preventDefault();
    if (!claimModalMatch) return;
    setSubmittingClaim(true);
    try {
      await api.post('/api/claims', {
        match_id: claimModalMatch.id,
        private_verification_details: verificationDetails,
      });
      setBanner({
        type: 'success',
        text: 'Ownership claim submitted for administrator verification. AI scores never auto-approve claims.',
      });
      setClaimModalMatch(null);
      setVerificationDetails('');
      await loadMatches();
      window.dispatchEvent(new Event('lf-notifications-updated'));
    } catch (err) {
      setBanner({ type: 'error', text: extractErrorMessage(err) });
    } finally {
      setSubmittingClaim(false);
    }
  };

  const scoreColor = (score) => {
    if (score >= 80) return '#059669';
    if (score >= 60) return '#d97706';
    return '#64748b';
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Potential AI Matches</h1>
          <p className="page-subtitle">
            Semantic comparisons between lost and found reports. Similarity scores assist discovery—never proof of ownership.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={handleRunMatching} disabled={running}>
          <RefreshCw size={16} /> {running ? 'Running AI Engine...' : 'Run AI Matching'}
        </button>
      </div>

      {banner.text && (
        <div className={`alert ${banner.type === 'error' ? 'alert-error' : 'alert-success'}`}>
          {banner.text}
        </div>
      )}

      {loading ? (
        <div className="card">Loading AI matches...</div>
      ) : matches.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: 42 }}>
          <Sparkles size={28} color="#4f46e5" />
          <p style={{ color: 'var(--text-secondary)', marginTop: 10 }}>
            No potential matches found yet for your reports. Click &ldquo;Run AI Matching&rdquo; after submitting items.
          </p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {matches.map((match) => {
            const isLostOwner = match.lost_item.user_id === user?.id;
            const isFoundOwner = match.found_item.user_id === user?.id;
            const alreadyInterested =
              (isLostOwner && match.lost_owner_interested) ||
              (isFoundOwner && match.found_owner_interested);

            return (
              <div key={match.id} className="card">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: 12,
                    marginBottom: 14,
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '1.25rem', fontWeight: 800, color: scoreColor(match.similarity_score) }}>
                      {match.similarity_score.toFixed(1)}% Match
                    </span>
                    <StatusBadge value={match.match_category} />
                    <StatusBadge value={match.status} />
                  </div>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                    Match #{match.id}
                  </span>
                </div>

                <div className="score-bar-track" style={{ marginBottom: 18 }}>
                  <div
                    className="score-bar-fill"
                    style={{
                      width: `${Math.min(100, match.similarity_score)}%`,
                      background: scoreColor(match.similarity_score),
                    }}
                  />
                </div>

                <div className="form-grid">
                  <div className="card" style={{ background: 'var(--surface-muted)', padding: 16 }}>
                    <span className="badge badge-blue" style={{ marginBottom: 8 }}>
                      Lost Item
                    </span>
                    <h3 style={{ margin: '0 0 6px' }}>{match.lost_item.item_name}</h3>
                    <p style={{ margin: '0 0 10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                      {match.lost_item.description}
                    </p>
                    <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                      <div><strong>Category:</strong> {match.lost_item.category} • <strong>Colour:</strong> {match.lost_item.colour}</div>
                      <div><strong>Location:</strong> {match.lost_item.location}</div>
                      <div><strong>Lost Date:</strong> {formatDate(match.lost_item.lost_date)}</div>
                    </div>
                  </div>

                  <div className="card" style={{ background: 'var(--surface-muted)', padding: 16 }}>
                    <span className="badge badge-green" style={{ marginBottom: 8 }}>
                      Found Item
                    </span>
                    <h3 style={{ margin: '0 0 6px' }}>{match.found_item.item_name}</h3>
                    {resolveImageUrl(match.found_item.image_path) && (
                      <img
                        src={resolveImageUrl(match.found_item.image_path)}
                        alt={match.found_item.item_name}
                        className="item-image"
                        style={{ height: 120 }}
                      />
                    )}
                    <p style={{ margin: '0 0 10px', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                      {match.found_item.description}
                    </p>
                    <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                      <div><strong>Category:</strong> {match.found_item.category} • <strong>Colour:</strong> {match.found_item.colour}</div>
                      <div><strong>Location:</strong> {match.found_item.location}</div>
                      <div><strong>Found Date:</strong> {formatDate(match.found_item.found_date)}</div>
                    </div>
                    <LiveLocationPanel item={match.found_item} lostItem={match.lost_item} />
                    {isFoundOwner && match.status !== 'Resolved' && (
                      <LiveLocationControls item={match.found_item} onUpdated={loadMatches} />
                    )}
                  </div>
                </div>

                <div style={{ marginTop: 16 }}>
                  <div style={{ fontWeight: 700, fontSize: '0.88rem', marginBottom: 6 }}>
                    AI Matching Reasons
                  </div>
                  <ul style={{ margin: 0, paddingLeft: 18, color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
                    {match.matching_reasons.map((reason, idx) => (
                      <li key={idx}>{reason}</li>
                    ))}
                  </ul>
                </div>

                <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 18 }}>
                  {(isLostOwner || isFoundOwner) && match.status !== 'Resolved' && (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      disabled={alreadyInterested}
                      onClick={() => handleInterest(match.id)}
                    >
                      <HeartHandshake size={15} />
                      {alreadyInterested ? 'Interest Confirmed' : 'Express Interest'}
                    </button>
                  )}

                  {match.status !== 'Resolved' && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => setClaimModalMatch(match)}
                    >
                      <ShieldAlert size={15} /> Submit Ownership Claim
                    </button>
                  )}

                  {match.status !== 'Resolved' && isAdmin && (
                    <button
                      type="button"
                      className="btn btn-success btn-sm"
                      onClick={() => handleRecover(match.id)}
                    >
                      <CheckCircle2 size={15} /> Mark Recovered
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <Modal
        isOpen={Boolean(claimModalMatch)}
        onClose={() => setClaimModalMatch(null)}
        title="Submit Private Ownership Claim"
      >
        <form onSubmit={handleClaimSubmit}>
          <div className="alert alert-info">
            Provide private verification details (serial number, hidden markings, wallet contents, or
            exact identifying clues). Only administrators can view your answer.
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="verification_details">
              Private Verification Details *
            </label>
            <textarea
              id="verification_details"
              className="textarea"
              value={verificationDetails}
              onChange={(e) => setVerificationDetails(e.target.value)}
              placeholder="Describe specific private proof of ownership (minimum 10 characters)..."
              minLength={10}
              required
            />
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 16 }}>
            <button type="button" className="btn btn-secondary" onClick={() => setClaimModalMatch(null)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submittingClaim}>
              {submittingClaim ? 'Submitting...' : 'Submit Claim for Review'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
