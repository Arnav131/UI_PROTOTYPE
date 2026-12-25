import { Link } from "react-router-dom";

export default function PrivacyPage() {
  return (
    <div style={{ maxWidth: 780, margin: "2rem auto", padding: "0 1rem" }}>
      <div className="glass card" style={{ padding: "2rem", display: "flex", flexDirection: "column", gap: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem" }}>
          <h1 style={{ margin: 0, fontSize: "1.6rem" }}>Privacy & Data Controls</h1>
          <Link to="/" className="btn-secondary btn-sm">
            ← Back
          </Link>
        </div>

        <p style={{ color: "rgba(255,255,255,0.8)", lineHeight: 1.6 }}>
          Productivy stores only the data needed to run your personal workspace: your account username/email,
          preferences, tasks, goals, and optional assistant chat messages.
        </p>

        <h2 style={{ fontSize: "1.1rem", margin: "0.5rem 0 0" }}>Your Controls</h2>
        <ul style={{ color: "rgba(255,255,255,0.8)", lineHeight: 1.7, paddingLeft: "1.25rem", margin: 0 }}>
          <li><strong>Tenant isolation:</strong> Every API query is strictly scoped to your authenticated account.</li>
          <li><strong>Data export:</strong> Download a complete JSON copy of your profile, tasks, goals, and chat history anytime in Settings.</li>
          <li><strong>Account deletion:</strong> Permanently delete your account and cascade-remove all stored data anytime in Settings (password required).</li>
          <li><strong>Optional AI features:</strong> Core task management and scheduling run deterministically without sending data to any LLM provider.</li>
        </ul>

        <h2 style={{ fontSize: "1.1rem", margin: "0.5rem 0 0" }}>Security Practices</h2>
        <ul style={{ color: "rgba(255,255,255,0.8)", lineHeight: 1.7, paddingLeft: "1.25rem", margin: 0 }}>
          <li>Passwords are hashed with Django PBKDF2 and checked against strength validators.</li>
          <li>JWT refresh tokens rotate on use and are blacklisted on logout or password change.</li>
          <li>Rate limiting protects login, registration, password reset, and AI endpoints.</li>
        </ul>
      </div>
    </div>
  );
}
