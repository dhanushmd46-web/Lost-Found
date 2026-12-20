import { useEffect, useState } from 'react';
import { Bell, LogOut, Menu, SearchCheck, ShieldCheck, User, X } from 'lucide-react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import api from '../services/api';

export default function Navbar() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    async function loadUnread() {
      if (!isAuthenticated) {
        setUnreadCount(0);
        return;
      }
      try {
        const { data } = await api.get('/api/notifications?unread_only=true');
        if (active) setUnreadCount(Array.isArray(data) ? data.length : 0);
      } catch {
        if (active) setUnreadCount(0);
      }
    }
    loadUnread();
    const interval = setInterval(loadUnread, 30000);
    const onNotifUpdated = () => loadUnread();
    window.addEventListener('lf-notifications-updated', onNotifUpdated);
    return () => {
      active = false;
      clearInterval(interval);
      window.removeEventListener('lf-notifications-updated', onNotifUpdated);
    };
  }, [isAuthenticated]);

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate('/');
  };

  const navClass = ({ isActive }) => `nav-link${isActive ? ' active' : ''}`;

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand" onClick={() => setMenuOpen(false)}>
          <span className="brand-icon">
            <SearchCheck size={20} />
          </span>
          <span>AI Lost Item Finder</span>
        </Link>

        <button
          type="button"
          className="mobile-toggle"
          onClick={() => setMenuOpen((prev) => !prev)}
          aria-label="Toggle navigation"
        >
          {menuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>

        <nav className={`nav-links${menuOpen ? ' open' : ''}`}>
          <NavLink to="/browse" className={navClass} onClick={() => setMenuOpen(false)}>
            Browse Items
          </NavLink>

          {isAuthenticated && (
            <>
              <NavLink to="/dashboard" className={navClass} onClick={() => setMenuOpen(false)}>
                Dashboard
              </NavLink>
              <NavLink to="/report-lost" className={navClass} onClick={() => setMenuOpen(false)}>
                Report Lost
              </NavLink>
              <NavLink to="/report-found" className={navClass} onClick={() => setMenuOpen(false)}>
                Report Found
              </NavLink>
              <NavLink to="/matches" className={navClass} onClick={() => setMenuOpen(false)}>
                AI Matches
              </NavLink>
              <NavLink to="/my-reports" className={navClass} onClick={() => setMenuOpen(false)}>
                My Reports
              </NavLink>
              <NavLink to="/notifications" className={navClass} onClick={() => setMenuOpen(false)}>
                <Bell size={16} />
                <span>Notifications</span>
                {unreadCount > 0 && <span className="nav-badge">{unreadCount}</span>}
              </NavLink>
              {isAdmin && (
                <NavLink to="/admin" className={navClass} onClick={() => setMenuOpen(false)}>
                  <ShieldCheck size={16} />
                  <span>Admin</span>
                </NavLink>
              )}
            </>
          )}
        </nav>

        <div className="nav-actions">
          {isAuthenticated ? (
            <>
              <NavLink to="/profile" className={navClass} onClick={() => setMenuOpen(false)}>
                <User size={16} />
                <span>{user?.username}</span>
              </NavLink>
              <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
                <LogOut size={15} />
                <span>Logout</span>
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost btn-sm">
                Log In
              </Link>
              <Link to="/register" className="btn btn-primary btn-sm">
                Register
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
