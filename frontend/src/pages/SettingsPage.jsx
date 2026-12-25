/**
 * SettingsPage — user preferences, work hours, assistant configuration, and notification permissions.
 */

import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  requestNotificationPermission,
  getNotificationPermission,
} from "../services/notificationService.js";
import { VoiceService } from "../services/voiceService.js";
import { useReminders } from "../context/ReminderContext.jsx";
import { getPreferences, updatePreferences } from "../api/preferences.js";
import { changePassword, exportAccountData, deleteAccount } from "../api/auth.js";
import { useAuth } from "../context/AuthContext.jsx";
import { COMMON_ZONES } from "../utils.js";

export default function SettingsPage() {
  const [permState, setPermState] = useState("checking");
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [voiceSupported, setVoiceSupported] = useState(false);
  const [testStatus, setTestStatus] = useState("");
  const { debugInfo } = useReminders();

  // User preferences state
  const [prefs, setPrefs] = useState({
    timezone: "Asia/Kolkata",
    preferred_work_start: "09:00:00",
    preferred_work_end: "22:00:00",
    default_task_duration: 60,
    buffer_minutes: 10,
    auto_reschedule: false,
    assistant_tone: "friendly",
  });
  const [savingPrefs, setSavingPrefs] = useState(false);
  const [prefsMsg, setPrefsMsg] = useState("");
  const { logoutUser } = useAuth();
  const navigate = useNavigate();

  // Password change & privacy controls
  const [pwForm, setPwForm] = useState({
    oldPassword: "",
    newPassword: "",
    newPasswordConfirm: "",
  });
  const [pwMsg, setPwMsg] = useState("");
  const [pwSaving, setPwSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    setPermState(getNotificationPermission());
    setVoiceSupported(VoiceService.isSupported());
    setVoiceEnabled(VoiceService.isEnabled());

    // Fetch user preferences from API
    getPreferences()
      .then((data) => {
        if (data) setPrefs(data);
      })
      .catch((err) => {
        console.warn("Could not load preferences from backend", err);
      });
  }, []);

  const handleRequestPermission = async () => {
    const result = await requestNotificationPermission();
    setPermState(result);
  };

  const handleToggleVoice = () => {
    const next = !voiceEnabled;
    VoiceService.setEnabled(next);
    setVoiceEnabled(next);
  };

  const handleTestVoice = () => {
    if (!voiceSupported) {
      setTestStatus("Voice is not supported by this browser.");
      return;
    }
    const ok = VoiceService.speak("Boss, this is a voice test.");
    setTestStatus(ok ? "🔊 Playing test voice…" : "Could not start speech.");
  };

  const handleSavePreferences = async (e) => {
    e.preventDefault();
    setSavingPrefs(true);
    setPrefsMsg("");
    try {
      const updated = await updatePreferences(prefs);
      setPrefs(updated);
      setPrefsMsg("✅ Preferences saved successfully!");
      setTimeout(() => setPrefsMsg(""), 3500);
    } catch (err) {
      setPrefsMsg("❌ Failed to save preferences. Please try again.");
    } finally {
      setSavingPrefs(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setPwMsg("");
    setPwSaving(true);
    try {
      await changePassword(pwForm);
      setPwForm({ oldPassword: "", newPassword: "", newPasswordConfirm: "" });
      setPwMsg("✅ Password updated successfully.");
    } catch (err) {
      const data = err.response?.data;
      const msg =
        data && typeof data === "object"
          ? Object.values(data).flat().join(" ")
          : "Failed to update password.";
      setPwMsg(`❌ ${msg}`);
    } finally {
      setPwSaving(false);
    }
  };

  const handleExportData = async () => {
    setExporting(true);
    try {
      const data = await exportAccountData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "productivy-data-export.json";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      setPwMsg("❌ Could not export your data. Please try again.");
    } finally {
      setExporting(false);
    }
  };

  const handleDeleteAccount = async (e) => {
    e.preventDefault();
    setDeleteError("");
    setDeleting(true);
    try {
      await deleteAccount(deletePassword);
      await logoutUser();
      navigate("/login");
    } catch (err) {
      const msg = err.response?.data?.password?.[0] || "Could not delete account.";
      setDeleteError(msg);
    } finally {
      setDeleting(false);
    }
  };

  const permLabel = {
    granted: "✅ Enabled",
    denied: "❌ Denied (change in browser settings)",
    default: "Not set",
    unsupported: "Not supported by this browser",
    checking: "Checking...",
  };

  return (
    <div className="settings-page" style={{ padding: "1.5rem 0", display: "flex", flexDirection: "column", gap: "1.5rem" }}>
      {/* Notification Settings */}
      <div className="glass card settings-card">
        <div className="card-title">
          <span>🔔</span>
          <span>Notification Settings</span>
        </div>

        <div className="settings-row">
          <div className="settings-label">
            <strong>Browser Notifications</strong>
            <small>Get notified when a task is due, even if this tab isn't focused.</small>
          </div>
          <div className="settings-action">
            <span className="settings-status">{permLabel[permState] || permState}</span>
            {permState !== "granted" && permState !== "denied" && permState !== "unsupported" && (
              <button className="btn-primary btn-sm" onClick={handleRequestPermission}>
                Enable
              </button>
            )}
          </div>
        </div>

        <div className="settings-row">
          <div className="settings-label">
            <strong>In-App Notifications</strong>
            <small>Toast notifications appear within the app automatically.</small>
          </div>
          <div className="settings-action">
            <span className="settings-status">✅ Always active</span>
          </div>
        </div>
      </div>

      {/* Voice Assistance */}
      <div className="glass card settings-card">
        <div className="card-title">
          <span>🔊</span>
          <span>Voice Assistance</span>
        </div>

        <div className="settings-row">
          <div className="settings-label">
            <strong>Speak Reminders Aloud</strong>
            <small>
              {voiceSupported
                ? "\"Boss, it's time for...\" — spoken when a task starts."
                : "Not supported by this browser."}
            </small>
          </div>
          <div className="settings-action">
            <span className="settings-status">
              {voiceSupported ? (voiceEnabled ? "🟢 On" : "⚪ Off") : "⚪ Unavailable"}
            </span>
            {voiceSupported && (
              <button className="btn-primary btn-sm" onClick={handleToggleVoice}>
                {voiceEnabled ? "Turn Off" : "Turn On"}
              </button>
            )}
          </div>
        </div>

        <div className="settings-row">
          <div className="settings-label">
            <strong>Test Voice</strong>
            <small>Play a sample so your browser can start speaking.</small>
          </div>
          <div className="settings-action">
            <span className="settings-status">{testStatus}</span>
            <button className="btn-secondary btn-sm" onClick={handleTestVoice} disabled={!voiceSupported}>
              ▶ Test Voice
            </button>
          </div>
        </div>
      </div>

      {/* User Preferences & Work Hours */}
      <div className="glass card settings-card">
        <div className="card-title">
          <img src="/assets/icons/gear.png" className="px" alt="" />
          <span>Productivity & Scheduling Preferences</span>
        </div>

        {prefsMsg && (
          <div
            style={{
              padding: "0.6rem 1rem",
              borderRadius: "6px",
              background: "rgba(255, 255, 255, 0.05)",
              borderLeft: "4px solid var(--accent, #ffd166)",
              marginBottom: "1rem",
            }}
          >
            {prefsMsg}
          </div>
        )}

        <form onSubmit={handleSavePreferences} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="settings-row">
            <div className="settings-label">
              <strong>Timezone</strong>
              <small>Used for scheduling calculations and reminder triggering.</small>
            </div>
            <div className="settings-action">
              <select
                value={prefs.timezone}
                onChange={(e) => setPrefs({ ...prefs, timezone: e.target.value })}
                style={{
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              >
                {COMMON_ZONES.map((z) => (
                  <option key={z.value} value={z.value} style={{ background: "#222" }}>
                    {z.label} ({z.value})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="settings-row">
            <div className="settings-label">
              <strong>Work Day Start</strong>
              <small>Earliest time the scheduler will propose for tasks.</small>
            </div>
            <div className="settings-action">
              <input
                type="time"
                value={prefs.preferred_work_start?.slice(0, 5) || "09:00"}
                onChange={(e) => setPrefs({ ...prefs, preferred_work_start: e.target.value + ":00" })}
                style={{
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              />
            </div>
          </div>

          <div className="settings-row">
            <div className="settings-label">
              <strong>Work Day End</strong>
              <small>Latest time the scheduler will allocate tasks.</small>
            </div>
            <div className="settings-action">
              <input
                type="time"
                value={prefs.preferred_work_end?.slice(0, 5) || "22:00"}
                onChange={(e) => setPrefs({ ...prefs, preferred_work_end: e.target.value + ":00" })}
                style={{
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              />
            </div>
          </div>

          <div className="settings-row">
            <div className="settings-label">
              <strong>Default Task Duration</strong>
              <small>Estimated minutes when creating a new task.</small>
            </div>
            <div className="settings-action">
              <input
                type="number"
                min="15"
                max="360"
                step="15"
                value={prefs.default_task_duration || 60}
                onChange={(e) => setPrefs({ ...prefs, default_task_duration: parseInt(e.target.value) || 60 })}
                style={{
                  width: "80px",
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              />{" "}
              mins
            </div>
          </div>

          <div className="settings-row">
            <div className="settings-label">
              <strong>Break Buffer Between Tasks</strong>
              <small>Breathing room left between auto-planned tasks on your timeline.</small>
            </div>
            <div className="settings-action">
              <input
                type="number"
                min="0"
                max="60"
                step="5"
                value={prefs.buffer_minutes ?? 10}
                onChange={(e) => {
                  const val = Math.max(0, Math.min(60, parseInt(e.target.value, 10) || 0));
                  setPrefs({ ...prefs, buffer_minutes: val });
                }}
                style={{
                  width: "80px",
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              />{" "}
              mins
            </div>
          </div>

          <div className="settings-row">
            <div className="settings-label">
              <strong>Assistant Voice Tone</strong>
              <small>Personality tone for the optional Assistant chat.</small>
            </div>
            <div className="settings-action">
              <select
                value={prefs.assistant_tone || "friendly"}
                onChange={(e) => setPrefs({ ...prefs, assistant_tone: e.target.value })}
                style={{
                  padding: "0.4rem 0.6rem",
                  borderRadius: "6px",
                  background: "rgba(255, 255, 255, 0.08)",
                  color: "inherit",
                  border: "1px solid rgba(255, 255, 255, 0.15)",
                }}
              >
                <option value="friendly" style={{ background: "#222" }}>Friendly ("Boss, let's crush it!")</option>
                <option value="formal" style={{ background: "#222" }}>Formal ("Good morning. Your schedule is prepared.")</option>
                <option value="casual" style={{ background: "#222" }}>Casual ("Hey, ready to knock out some tasks?")</option>
              </select>
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", marginTop: "0.5rem" }}>
            <button type="submit" className="btn-primary" disabled={savingPrefs}>
              {savingPrefs ? "Saving..." : "Save Preferences"}
            </button>
          </div>
        </form>
      </div>

      {/* Account Security & Privacy Controls */}
      <div className="glass card settings-card">
        <div className="card-title" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
          <span>Account & Privacy</span>
          <Link to="/privacy" className="card-link" style={{ fontSize: "0.85rem" }}>
            Privacy Info →
          </Link>
        </div>

        {pwMsg && (
          <div className="inline-notice" role="status" style={{ marginTop: 0, marginBottom: "1rem" }}>
            <span>{pwMsg}</span>
            <button type="button" onClick={() => setPwMsg("")} aria-label="Dismiss">✕</button>
          </div>
        )}

        <form onSubmit={handleChangePassword} style={{ display: "flex", flexDirection: "column", gap: "0.75rem", marginBottom: "1.25rem" }}>
          <div className="form-row">
            <input
              type="password"
              className="form-input glass-inset"
              placeholder="Current password"
              value={pwForm.oldPassword}
              onChange={(e) => setPwForm({ ...pwForm, oldPassword: e.target.value })}
              required
            />
            <input
              type="password"
              className="form-input glass-inset"
              placeholder="New password (8+ chars)"
              value={pwForm.newPassword}
              onChange={(e) => setPwForm({ ...pwForm, newPassword: e.target.value })}
              minLength={8}
              required
            />
            <input
              type="password"
              className="form-input glass-inset"
              placeholder="Confirm new password"
              value={pwForm.newPasswordConfirm}
              onChange={(e) => setPwForm({ ...pwForm, newPasswordConfirm: e.target.value })}
              minLength={8}
              required
            />
          </div>
          <div style={{ display: "flex", justifyContent: "flex-end" }}>
            <button type="submit" className="btn-secondary btn-sm" disabled={pwSaving}>
              {pwSaving ? "Updating..." : "Change Password"}
            </button>
          </div>
        </form>

        <div className="settings-row">
          <div className="settings-label">
            <strong>Download My Data</strong>
            <small>Export all your tasks, goals, preferences, and chat history as JSON.</small>
          </div>
          <div className="settings-action">
            <button type="button" className="btn-secondary btn-sm" onClick={handleExportData} disabled={exporting}>
              {exporting ? "Exporting..." : "Export JSON"}
            </button>
          </div>
        </div>

        <div className="settings-row">
          <div className="settings-label">
            <strong style={{ color: "#ff6b6b" }}>Delete Account</strong>
            <small>Permanently remove your account and all associated data.</small>
          </div>
          <div className="settings-action">
            <button
              type="button"
              className="btn-secondary btn-sm"
              style={{ borderColor: "rgba(255,107,107,0.5)", color: "#ff6b6b" }}
              onClick={() => {
                setDeletePassword("");
                setDeleteError("");
                setShowDeleteModal(true);
              }}
            >
              Delete Account
            </button>
          </div>
        </div>
      </div>

      {showDeleteModal && (
        <div className="modal-overlay" onClick={() => setShowDeleteModal(false)}>
          <div className="modal glass" style={{ maxWidth: 420 }} onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 style={{ color: "#ff6b6b" }}>Delete Account</h2>
              <button type="button" className="modal-close" onClick={() => setShowDeleteModal(false)}>✕</button>
            </div>
            <p style={{ fontSize: "0.9rem", color: "rgba(255,255,255,0.8)" }}>
              Enter your current password to permanently delete your account and all data. This cannot be undone.
            </p>
            {deleteError && <div className="auth-error">{deleteError}</div>}
            <form onSubmit={handleDeleteAccount} className="task-form">
              <input
                type="password"
                className="form-input glass-inset"
                placeholder="Current password"
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
                required
                autoFocus
              />
              <div className="modal-actions">
                <button type="button" className="btn-secondary" onClick={() => setShowDeleteModal(false)}>
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  style={{ background: "#ff6b6b", borderColor: "#ff6b6b", color: "#14172a" }}
                  disabled={deleting}
                >
                  {deleting ? "Deleting..." : "Permanently Delete"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Debug Info — dev only */}
      {import.meta.env.DEV && (
        <div className="glass card settings-card debug-card">
          <div className="card-title">
            <span>🛠️</span>
            <span>Reminder Debug (Dev Only)</span>
          </div>
          <div className="debug-grid">
            <span>Service:</span>
            <span>{debugInfo.active ? "🟢 Active" : "🔴 Inactive"}</span>
            <span>Last check:</span>
            <span>{debugInfo.lastCheck || "—"}</span>
            <span>Due reminders:</span>
            <span>{debugInfo.dueCount}</span>
            <span>Voice supported:</span>
            <span>{voiceSupported ? "Yes" : "No"}</span>
            <span>Voice enabled:</span>
            <span>{voiceEnabled ? "Yes" : "No"}</span>
            {debugInfo.error && (
              <>
                <span>Error:</span>
                <span className="debug-error">{debugInfo.error}</span>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
