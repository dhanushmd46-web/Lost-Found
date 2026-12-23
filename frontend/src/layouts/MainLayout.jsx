import { Link, Outlet } from 'react-router-dom';
import Navbar from '../components/Navbar';

export default function MainLayout() {
  return (
    <div className="app-shell">
      <Navbar />
      <main className="main-container">
        <Outlet />
      </main>
      <footer className="footer">
        <span>
          AI Lost Item Finder • Semantic Matching with Sentence Transformers &amp; Scikit-learn • Secure Ownership Verification
        </span>
        {' • '}
        <Link to="/safety" style={{ color: 'var(--primary)', fontWeight: 600 }}>
          Safety, Privacy &amp; Terms
        </Link>
      </footer>
    </div>
  );
}
