import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { confirmPasswordReset } from "../api/auth.js";

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const uid = params.get("uid") || "";
  const token = params.get("token") || "";

  const [newPassword, setNewPassword] = useState("");
  const [newPasswordConfirm, setNewPasswordConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!uid || !token) {
      setError("This reset link is incomplete or invalid.");
      return;
    }
    setLoading(true);
    try {
      await confirmPasswordReset({ uid, token, newPassword, newPasswordConfirm });
      setDone(true);
    } catch (err) {
      const data = err.response?.data;
      if (data?.new_password) setError([].concat(data.new_password).join(" "));
      else if (data?.new_password_confirm) setError([].concat(data.new_password_confirm).join(" "));
      else setError(data?.detail || "Invalid or expired reset link.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card glass">
        <div className="auth-header">
          <img src="/assets/icons/tomato.png" className="px px-lg" alt="" />
          <h1 className="auth-title">Choose a New Password</h1>
          <p className="auth-subtitle">Use at least 8 characters with a mix of letters & numbers</p>
        </div>

        {error && <div className="auth-error">{error}</div>}

        {done ? (
          <div style={{ textAlign: "center", padding: "1rem 0" }}>
            <p style={{ color: "#7ac74f", fontWeight: 600 }}>Password updated successfully.</p>
            <Link to="/login" className="btn-primary" style={{ display: "inline-block", marginTop: "0.75rem" }}>
              Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-group">
              <label htmlFor="new-pass">New Password</label>
              <input
                id="new-pass"
                type="password"
                className="form-input glass-inset"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                minLength={8}
                required
                autoFocus
              />
            </div>

            <div className="form-group">
              <label htmlFor="new-pass-confirm">Confirm Password</label>
              <input
                id="new-pass-confirm"
                type="password"
                className="form-input glass-inset"
                value={newPasswordConfirm}
                onChange={(e) => setNewPasswordConfirm(e.target.value)}
                minLength={8}
                required
              />
            </div>

            <button type="submit" className="btn-primary auth-submit" disabled={loading}>
              {loading ? "Updating..." : "Update Password"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
