import { BrainCircuit, CheckCircle2, LockKeyhole, Search, ShieldCheck, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div>
      <section className="hero">
        <span className="badge badge-indigo" style={{ marginBottom: 14, background: 'rgba(255,255,255,0.14)', color: '#e0e7ff' }}>
          <Sparkles size={14} /> AI-Powered Lost &amp; Found Platform
        </span>
        <h1>Reunite Lost Belongings Faster with Semantic AI Matching</h1>
        <p>
          Report a lost or found item in seconds. Our Sentence Transformers and cosine similarity
          engine automatically compares descriptions, colours, categories, locations, and dates to
          surface high-confidence matches while keeping ownership verification private and secure.
        </p>
        <div className="hero-actions">
          <Link to={isAuthenticated ? '/report-lost' : '/register'} className="btn btn-primary">
            Report Lost Item
          </Link>
          <Link to={isAuthenticated ? '/report-found' : '/register'} className="btn btn-success">
            Report Found Item
          </Link>
          <Link to="/browse" className="btn btn-secondary">
            <Search size={16} /> Browse Reports
          </Link>
        </div>
      </section>

      <section style={{ marginBottom: 34 }}>
        <h2 className="section-title">How It Works</h2>
        <div className="stats-grid">
          <div className="card">
            <span className="badge badge-blue">Step 1</span>
            <h3 style={{ margin: '10px 0 6px' }}>Submit a Lost or Found Report</h3>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
              Provide item details, location, date, optional photos, and private identifying clues
              that are never exposed publicly.
            </p>
          </div>
          <div className="card">
            <span className="badge badge-indigo">Step 2</span>
            <h3 style={{ margin: '10px 0 6px' }}>AI Compares &amp; Explains Matches</h3>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
              Sentence embeddings + weighted scoring evaluate description (40%), category (20%),
              colour (15%), location (15%), and date proximity (10%).
            </p>
          </div>
          <div className="card">
            <span className="badge badge-green">Step 3</span>
            <h3 style={{ margin: '10px 0 6px' }}>Verify Ownership Safely</h3>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
              Submit private ownership proof. Authorized administrators review and approve claims
              before recovery—AI scores never auto-approve claims.
            </p>
          </div>
        </div>
      </section>

      <section>
        <h2 className="section-title">Platform Highlights</h2>
        <div className="cards-grid">
          <div className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <BrainCircuit size={20} color="#2563eb" />
              <strong>Semantic Description Matching</strong>
            </div>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Matches synonyms and context—like &ldquo;small red logo&rdquo; and &ldquo;red symbol&rdquo;
              near a library—with transparent match explanations.
            </p>
          </div>

          <div className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <LockKeyhole size={20} color="#059669" />
              <strong>Private Verification Details</strong>
            </div>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Sensitive identifying clues and ownership claim answers remain strictly hidden from
              public browsing to prevent fraudulent claims.
            </p>
          </div>

          <div className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <ShieldCheck size={20} color="#4f46e5" />
              <strong>Role-Based Admin Oversight</strong>
            </div>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Strict backend RBAC protects claim verification, user moderation, and platform
              statistics with JWT authentication and Argon2 password hashing.
            </p>
          </div>

          <div className="card">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <CheckCircle2 size={20} color="#d97706" />
              <strong>Real-Time In-App Notifications</strong>
            </div>
            <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Stay informed whenever an AI match is found, another user expresses interest, or an
              administrator reviews your ownership claim.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
