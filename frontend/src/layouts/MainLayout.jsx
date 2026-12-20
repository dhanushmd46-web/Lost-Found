import { Outlet } from 'react-router-dom';
import Navbar from '../components/Navbar';

export default function MainLayout() {
  return (
    <div className="app-shell">
      <Navbar />
      <main className="main-container">
        <Outlet />
      </main>
      <footer className="footer">
        AI Lost Item Finder • Semantic Matching with Sentence Transformers &amp; Scikit-learn • Secure Ownership Verification
      </footer>
    </div>
  );
}
