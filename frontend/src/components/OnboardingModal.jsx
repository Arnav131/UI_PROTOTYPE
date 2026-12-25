import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { updatePreferences } from "../api/preferences.js";
import { createTask } from "../api/tasks.js";
import { planDay } from "../api/schedule.js";
import { COMMON_ZONES, toLocalDateString } from "../utils.js";

const PRIORITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];

export default function OnboardingModal({ open, onClose }) {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Step 1: Preferences
  const detectedTz = Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata";
  const [tz, setTz] = useState(COMMON_ZONES.some((z) => z.value === detectedTz) ? detectedTz : "Asia/Kolkata");
  const [workStart, setWorkStart] = useState("09:00");
  const [workEnd, setWorkEnd] = useState("21:00");
  const [bufferMinutes, setBufferMinutes] = useState(10);

  // Step 2: Starter tasks
  const [starterTasks, setStarterTasks] = useState([
    { title: "", priority: "CRITICAL", duration: 45 },
    { title: "", priority: "HIGH", duration: 30 },
    { title: "", priority: "MEDIUM", duration: 30 },
  ]);

  if (!open) return null;

  const handleSavePrefs = async () => {
    setError("");
    setSaving(true);
    try {
      await updatePreferences({
        timezone: tz,
        preferred_work_start: `${workStart}:00`,
        preferred_work_end: `${workEnd}:00`,
        buffer_minutes: Number(bufferMinutes),
      });
      setStep(2);
    } catch {
      setError("Work end time must be after work start time.");
    } finally {
      setSaving(false);
    }
  };

  const handleCreateStarters = async () => {
    const valid = starterTasks.filter((t) => t.title.trim());
    setSaving(true);
    setError("");
    try {
      for (const item of valid) {
        await createTask({
          title: item.title.trim(),
          priority: item.priority,
          estimated_duration_minutes: item.duration,
          is_flexible: true,
        });
      }
      setStep(3);
    } catch {
      setError("Could not save tasks. You can also skip and add them later.");
    } finally {
      setSaving(false);
    }
  };

  const handleAutoPlanAndFinish = async () => {
    setSaving(true);
    try {
      await planDay({ date: toLocalDateString(), buffer_minutes: Number(bufferMinutes), apply: true });
    } catch {
      // Safe to continue even if no slots remain today
    } finally {
      setSaving(false);
      onClose();
      navigate("/schedule");
    }
  };

  const updateStarter = (idx, field, val) => {
    setStarterTasks((prev) => prev.map((t, i) => (i === idx ? { ...t, [field]: val } : t)));
  };

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true">
      <div className="modal glass" style={{ maxWidth: 520 }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Welcome to Productivy ({step}/3)</h2>
          <button type="button" className="modal-close" onClick={onClose} aria-label="Skip setup">
            ✕
          </button>
        </div>

        {error && <div className="auth-error">{error}</div>}

        {step === 1 && (
          <div className="task-form" style={{ gap: "0.85rem" }}>
            <p style={{ margin: 0, color: "rgba(255,255,255,0.78)", fontSize: "0.92rem" }}>
              Set your working hours and breathing room between tasks so Auto-Plan fits your day.
            </p>
            <div className="form-group">
              <label>Timezone</label>
              <select className="form-input glass-inset" value={tz} onChange={(e) => setTz(e.target.value)}>
                {COMMON_ZONES.map((z) => (
                  <option key={z.value} value={z.value}>{z.label} ({z.value})</option>
                ))}
              </select>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label>Start</label>
                <input type="time" className="form-input glass-inset" value={workStart} onChange={(e) => setWorkStart(e.target.value)} />
              </div>
              <div className="form-group">
                <label>End</label>
                <input type="time" className="form-input glass-inset" value={workEnd} onChange={(e) => setWorkEnd(e.target.value)} />
              </div>
              <div className="form-group">
                <label>Break (min)</label>
                <input type="number" min="0" max="60" step="5" className="form-input glass-inset" value={bufferMinutes} onChange={(e) => setBufferMinutes(e.target.value)} />
              </div>
            </div>
            <div className="modal-actions">
              <button type="button" className="btn-secondary" onClick={onClose}>Skip</button>
              <button type="button" className="btn-primary" onClick={handleSavePrefs} disabled={saving}>
                {saving ? "Saving..." : "Next →"}
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="task-form" style={{ gap: "0.75rem" }}>
            <p style={{ margin: 0, color: "rgba(255,255,255,0.78)", fontSize: "0.92rem" }}>
              Add 1–3 things you want to tackle today (optional).
            </p>
            {starterTasks.map((t, i) => (
              <div key={i} className="form-row" style={{ alignItems: "center" }}>
                <input
                  type="text"
                  className="form-input glass-inset"
                  style={{ flex: 2 }}
                  placeholder={`Task ${i + 1}...`}
                  value={t.title}
                  onChange={(e) => updateStarter(i, "title", e.target.value)}
                />
                <select
                  className="form-input glass-inset"
                  style={{ flex: 1 }}
                  value={t.priority}
                  onChange={(e) => updateStarter(i, "priority", e.target.value)}
                >
                  {PRIORITIES.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
                <input
                  type="number"
                  min="5"
                  max="240"
                  className="form-input glass-inset"
                  style={{ width: 72 }}
                  value={t.duration}
                  onChange={(e) => updateStarter(i, "duration", Number(e.target.value) || 30)}
                />
              </div>
            ))}
            <div className="modal-actions">
              <button type="button" className="btn-secondary" onClick={() => setStep(3)}>Skip</button>
              <button type="button" className="btn-primary" onClick={handleCreateStarters} disabled={saving}>
                {saving ? "Adding..." : "Next →"}
              </button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div style={{ display: "flex", flexDirection: "column", gap: "1rem", padding: "0.5rem 0" }}>
            <p style={{ margin: 0, color: "rgba(255,255,255,0.85)", lineHeight: 1.55 }}>
              You're all set! Productivy ranks your tasks by priority and urgency automatically.
              Click below to pack today's open slots with {bufferMinutes}m breaks.
            </p>
            <div className="modal-actions">
              <button type="button" className="btn-secondary" onClick={onClose}>
                Go to Dashboard
              </button>
              <button type="button" className="btn-primary" onClick={handleAutoPlanAndFinish} disabled={saving}>
                {saving ? "Planning..." : "Auto-Plan My Day"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
