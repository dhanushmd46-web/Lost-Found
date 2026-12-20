import { useState } from 'react';
import { Eye, EyeOff, ShieldAlert, UserPlus } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { ADMIN_RESERVED_USERNAME, extractErrorMessage } from '../utils/constants';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
    admin_setup_key: '',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [showSetupKey, setShowSetupKey] = useState(false);

  const isReservedAdminUsername =
    form.username.trim().toLowerCase() === ADMIN_RESERVED_USERNAME.toLowerCase();

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.password !== form.confirm_password) {
      setError('Password and confirm password do not match.');
      return;
    }

    if (isReservedAdminUsername && !form.admin_setup_key.trim()) {
      setError('An administrator setup key is required to register with the reserved administrator username.');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        full_name: form.full_name.trim(),
        username: form.username.trim(),
        email: form.email.trim(),
        password: form.password,
      };
      if (isReservedAdminUsername) {
        payload.admin_setup_key = form.admin_setup_key.trim();
      }
      const registeredUser = await register(payload);
      navigate(registeredUser.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-card card">
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
        <UserPlus size={22} color="#2563eb" />
        <h1 className="page-title" style={{ fontSize: '1.45rem' }}>
          Create Your Account
        </h1>
      </div>
      <p className="page-subtitle" style={{ marginBottom: 20 }}>
        Register to report lost or found items, receive AI match alerts, and submit claims.
      </p>

      {error && <div className="alert alert-error">{error}</div>}

      <form onSubmit={handleSubmit}>
        <div className="form-group" style={{ marginBottom: 14 }}>
          <label className="form-label" htmlFor="full_name">
            Full Name
          </label>
          <input
            id="full_name"
            name="full_name"
            className="input"
            autoComplete="name"
            value={form.full_name}
            onChange={handleChange}
            placeholder="Jane Doe"
            required
          />
        </div>

        <div className="form-group" style={{ marginBottom: 14 }}>
          <label className="form-label" htmlFor="username">
            Username
          </label>
          <input
            id="username"
            name="username"
            className="input"
            autoComplete="username"
            value={form.username}
            onChange={handleChange}
            placeholder="janedoe"
            required
          />
        </div>

        <div className="form-group" style={{ marginBottom: 14 }}>
          <label className="form-label" htmlFor="email">
            Email Address
          </label>
          <input
            id="email"
            type="email"
            name="email"
            className="input"
            autoComplete="email"
            value={form.email}
            onChange={handleChange}
            placeholder="jane@example.com"
            required
          />
        </div>

        {isReservedAdminUsername && (
          <div className="alert alert-warning" style={{ marginBottom: 14 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, marginBottom: 6 }}>
              <ShieldAlert size={16} />
              <span>Reserved Administrator Identity Detected</span>
            </div>
            <div className="form-group" style={{ marginTop: 8 }}>
              <label className="form-label" htmlFor="admin_setup_key">
                Administrator Setup Key *
              </label>
              <div style={{ display: 'flex', gap: 8 }}>
                <input
                  id="admin_setup_key"
                  type={showSetupKey ? 'text' : 'password'}
                  name="admin_setup_key"
                  className="input"
                  autoComplete="off"
                  value={form.admin_setup_key}
                  onChange={handleChange}
                  placeholder="Enter backend-configured admin setup key"
                  required
                />
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => setShowSetupKey((p) => !p)}
                  aria-label="Toggle setup key visibility"
                >
                  {showSetupKey ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              <span className="form-hint">
                Verified on the backend against the configured administrator username, email, and setup key.
              </span>
            </div>
          </div>
        )}

        <div className="form-group" style={{ marginBottom: 14 }}>
          <label className="form-label" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            type="password"
            name="password"
            className="input"
            autoComplete="new-password"
            value={form.password}
            onChange={handleChange}
            placeholder="At least 8 characters with letters & numbers"
            required
          />
        </div>

        <div className="form-group" style={{ marginBottom: 18 }}>
          <label className="form-label" htmlFor="confirm_password">
            Confirm Password
          </label>
          <input
            id="confirm_password"
            type="password"
            name="confirm_password"
            className="input"
            autoComplete="new-password"
            value={form.confirm_password}
            onChange={handleChange}
            placeholder="Re-enter your password"
            required
          />
        </div>

        <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={submitting}>
          {submitting ? 'Creating Account...' : 'Create Account'}
        </button>
      </form>

      <p style={{ marginTop: 18, marginBottom: 0, fontSize: '0.9rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
        Already have an account?{' '}
        <Link to="/login" style={{ color: 'var(--primary)', fontWeight: 600 }}>
          Sign in
        </Link>
      </p>
    </div>
  );
}
