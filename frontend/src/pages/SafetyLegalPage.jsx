import { LockKeyhole, MapPin, ShieldCheck } from 'lucide-react';

export default function SafetyLegalPage() {
  return (
    <div style={{ maxWidth: 880, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="page-header" style={{ marginBottom: 4 }}>
        <div>
          <h1 className="page-title">Safety, Privacy &amp; Terms</h1>
          <p className="page-subtitle">
            Guidelines for safe real-world item handoffs, location sharing, and ownership verification.
          </p>
        </div>
      </div>

      <section className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 }}>
          <ShieldCheck size={20} color="#059669" />
          <h2 style={{ margin: 0, fontSize: '1.15rem' }}>Safe Return &amp; Meet-Up Guidelines</h2>
        </div>
        <ul style={{ margin: 0, paddingLeft: 20, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
          <li>Always meet in well-lit, busy public spaces (campus security desk, police station, library lobby, or transit counter).</li>
          <li>Never share home addresses, financial details, or personal IDs in public report descriptions.</li>
          <li>Wait for administrator claim verification before handing over high-value belongings.</li>
          <li>If using Live Location Sharing while travelling, stop sharing immediately once the item is returned or secured.</li>
        </ul>
      </section>

      <section className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 }}>
          <LockKeyhole size={20} color="#4f46e5" />
          <h2 style={{ margin: 0, fontSize: '1.15rem' }}>Privacy &amp; Data Protection</h2>
        </div>
        <ul style={{ margin: 0, paddingLeft: 20, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
          <li>Passwords are hashed using Argon2; API requests are authenticated with signed JWT tokens.</li>
          <li>Additional identifying details on lost/found reports and private ownership claim answers are hidden from public browsing and visible only to the owner/claimant and authorized administrators.</li>
          <li>AI similarity scores assist matching only and are never treated as proof of ownership.</li>
        </ul>
      </section>

      <section className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 }}>
          <MapPin size={20} color="#2563eb" />
          <h2 style={{ margin: 0, fontSize: '1.15rem' }}>Location &amp; Terms of Use</h2>
        </div>
        <ul style={{ margin: 0, paddingLeft: 20, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
          <li>Live GPS coordinates are only shared on Found Item reports when explicitly enabled by the finder and can be turned off at any time.</li>
          <li>Submitting fraudulent claims, spam reports, or abusive content may result in immediate account suspension by an administrator.</li>
          <li>Map search and turn-by-turn directions use OpenStreetMap Nominatim and OSRM routing services; always follow local traffic and safety laws.</li>
        </ul>
      </section>
    </div>
  );
}
