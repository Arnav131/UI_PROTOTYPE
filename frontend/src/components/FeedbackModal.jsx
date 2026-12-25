import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { submitFeedback } from "../api/auth.js";

const CATEGORIES = [
  { id: "bug", label: "Bug" },
  { id: "idea", label: "Idea" },
  { id: "other", label: "Other" },
];

export default function FeedbackModal({ open, onClose }) {
  const location = useLocation();
  const [category, setCategory] = useState("idea");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!message.trim()) return;
    setSending(true);
    setError("");
    try {
      await submitFeedback({
        category,
        message: message.trim(),
        page: location.pathname,
      });
      setSent(true);
      setMessage("");
      setTimeout(() => {
        setSent(false);
        onClose();
      }, 1200);
    } catch {
      setError("Could not send feedback. Please try again.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose} role="dialog" aria-modal="true">
      <div className="modal glass" style={{ maxWidth: 440 }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Send Feedback</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>

        {sent ? (
          <p style={{ color: "#7ac74f", fontWeight: 600, padding: "1rem 0", textAlign: "center" }}>
            Thanks! Your feedback was saved.
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="task-form">
            <div style={{ display: "flex", gap: "0.4rem" }}>
              {CATEGORIES.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className={category === c.id ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
                  onClick={() => setCategory(c.id)}
                >
                  {c.label}
                </button>
              ))}
            </div>

            {error && <div className="auth-error">{error}</div>}

            <textarea
              className="form-input form-textarea glass-inset"
              rows={4}
              maxLength={2000}
              placeholder="What broke, felt confusing, or would make Productivy better?"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              required
              autoFocus
            />

            <div className="modal-actions">
              <button type="button" className="btn-secondary" onClick={onClose}>
                Cancel
              </button>
              <button type="submit" className="btn-primary" disabled={sending || message.trim().length < 3}>
                {sending ? "Sending..." : "Send"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
