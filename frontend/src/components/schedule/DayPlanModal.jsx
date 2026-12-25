/**
 * DayPlanModal — Shared preview & one-click apply modal for deterministic
 * priority-based day planning (zero AI).
 */

import { useState, useEffect, useCallback } from "react";
import { planDay } from "../../api/schedule.js";

const PRIORITY_COLORS = {
  CRITICAL: "#ff6b6b",
  HIGH: "#ff8c42",
  MEDIUM: "#ffd166",
  LOW: "#7ac74f",
};

const BUFFER_OPTIONS = [0, 5, 10, 15];

function formatTime(isoString) {
  if (!isoString) return "";
  return new Date(isoString).toLocaleTimeString([], {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

export default function DayPlanModal({ date, defaultBuffer = 10, onClose, onApplied }) {
  const [bufferMinutes, setBufferMinutes] = useState(defaultBuffer);
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState("");

  const loadPreview = useCallback(
    async (buf) => {
      setLoading(true);
      setError("");
      try {
        const res = await planDay({
          date,
          buffer_minutes: buf,
          apply: false,
        });
        setPlan(res);
      } catch (err) {
        const msg = err.response?.data?.detail || "Could not build a day plan.";
        setError(msg);
      } finally {
        setLoading(false);
      }
    },
    [date]
  );

  useEffect(() => {
    loadPreview(bufferMinutes);
  }, [bufferMinutes, loadPreview]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const handleApply = async () => {
    setApplying(true);
    setError("");
    try {
      const res = await planDay({
        date,
        buffer_minutes: bufferMinutes,
        apply: true,
      });
      if (onApplied) onApplied(res);
      onClose();
    } catch (err) {
      const msg = err.response?.data?.detail || "Failed to apply day plan.";
      setError(msg);
    } finally {
      setApplying(false);
    }
  };

  const planned = plan?.planned || [];
  const deferred = plan?.deferred || [];
  const plannedMinutes = plan?.summary?.planned_minutes || 0;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal glass"
        style={{ maxWidth: "580px" }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <h2>Auto-Plan Day ({plan?.date || date})</h2>
          <button className="modal-close" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "1rem", padding: "0.75rem 0" }}>
          {/* Buffer selector */}
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: "0.5rem",
              fontSize: "0.9rem",
            }}
          >
            <span style={{ color: "rgba(255,255,255,0.75)" }}>Break between tasks:</span>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              {BUFFER_OPTIONS.map((m) => (
                <button
                  key={m}
                  type="button"
                  className={bufferMinutes === m ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
                  onClick={() => setBufferMinutes(m)}
                  disabled={loading || applying}
                >
                  {m}m
                </button>
              ))}
            </div>
          </div>

          {error && <div className="auth-error">{error}</div>}

          {loading ? (
            <p style={{ textAlign: "center", color: "rgba(255,255,255,0.6)", padding: "1.5rem 0" }}>
              Calculating priority-packed plan...
            </p>
          ) : planned.length === 0 && deferred.length === 0 ? (
            <p style={{ textAlign: "center", color: "rgba(255,255,255,0.65)", padding: "1.5rem 0" }}>
              All active tasks are already scheduled. Nothing to plan!
            </p>
          ) : (
            <>
              {/* Planned summary */}
              {planned.length > 0 && (
                <div>
                  <div
                    style={{
                      fontSize: "0.85rem",
                      fontWeight: 600,
                      color: "#7ac74f",
                      marginBottom: "0.5rem",
                    }}
                  >
                    Will schedule {planned.length} task{planned.length === 1 ? "" : "s"} ({plannedMinutes}m total)
                  </div>
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      gap: "0.45rem",
                      maxHeight: "240px",
                      overflowY: "auto",
                    }}
                  >
                    {planned.map((item) => (
                      <div
                        key={item.task_id}
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: "0.75rem",
                          padding: "0.6rem 0.75rem",
                          borderRadius: "6px",
                          background: "rgba(255,255,255,0.04)",
                          borderLeft: `4px solid ${PRIORITY_COLORS[item.priority] || "#ffd166"}`,
                        }}
                      >
                        <div style={{ minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: "0.95rem" }}>{item.title}</div>
                          <div style={{ fontSize: "0.8rem", color: "rgba(255,255,255,0.6)" }}>
                            {formatTime(item.proposed_start)} – {formatTime(item.proposed_end)} ({item.duration_minutes}m)
                          </div>
                        </div>
                        <span
                          className="priority-badge"
                          style={{
                            background: `${PRIORITY_COLORS[item.priority]}22`,
                            color: PRIORITY_COLORS[item.priority],
                            fontSize: "0.72rem",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {item.priority_reason || item.priority}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Deferred items */}
              {deferred.length > 0 && (
                <div>
                  <div
                    style={{
                      fontSize: "0.85rem",
                      fontWeight: 600,
                      color: "#ffd166",
                      marginBottom: "0.4rem",
                    }}
                  >
                    Deferred ({deferred.length}) — stays in your queue
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
                    {deferred.map((item) => (
                      <div
                        key={item.task_id}
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          gap: "0.75rem",
                          padding: "0.45rem 0.7rem",
                          borderRadius: "6px",
                          background: "rgba(255, 209, 102, 0.06)",
                          fontSize: "0.83rem",
                          color: "rgba(255,255,255,0.75)",
                        }}
                      >
                        <span>
                          <strong>{item.title}</strong> ({item.duration_minutes}m)
                        </span>
                        <span style={{ color: "rgba(255,255,255,0.55)" }}>{item.reason}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        <div className="modal-actions">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={applying}>
            Cancel
          </button>
          <button
            type="button"
            className="btn-primary"
            onClick={handleApply}
            disabled={loading || applying || planned.length === 0}
          >
            {applying ? "Applying..." : `Apply Plan (${planned.length})`}
          </button>
        </div>
      </div>
    </div>
  );
}
