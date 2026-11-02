/**
 * SchedulePage — Interactive timeline, conflict visualizer, and proposal engine.
 */

import { useState, useEffect, useCallback } from "react";
import { getTasks } from "../api/tasks.js";
import {
  getFreeSlots,
  getConflicts,
  proposeSchedule,
  applyScheduleProposal,
} from "../api/schedule.js";

const PRIORITY_COLORS = {
  CRITICAL: "#ff6b6b",
  HIGH: "#ff8c42",
  MEDIUM: "#ffd166",
  LOW: "#7ac74f",
};

export default function SchedulePage() {
  const [selectedDate, setSelectedDate] = useState(() => {
    const today = new Date();
    return today.toISOString().slice(0, 10);
  });

  const [loading, setLoading] = useState(true);
  const [tasks, setTasks] = useState([]);
  const [freeSlots, setFreeSlots] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [proposalModal, setProposalModal] = useState(null);
  const [applying, setApplying] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  const loadScheduleData = useCallback(async () => {
    setLoading(true);
    try {
      const [taskList, slotsData, conflictsData] = await Promise.all([
        getTasks({ date: selectedDate }),
        getFreeSlots(selectedDate),
        getConflicts(selectedDate),
      ]);

      const items = Array.isArray(taskList) ? taskList : taskList.results || [];
      setTasks(items);
      setFreeSlots(Array.isArray(slotsData) ? slotsData : []);
      setConflicts(conflictsData?.conflicts || []);
    } catch (err) {
      console.error("Failed to load schedule data", err);
    } finally {
      setLoading(false);
    }
  }, [selectedDate]);

  useEffect(() => {
    loadScheduleData();
  }, [loadScheduleData]);

  const handlePrevDay = () => {
    const d = new Date(selectedDate);
    d.setDate(d.getDate() - 1);
    setSelectedDate(d.toISOString().slice(0, 10));
  };

  const handleNextDay = () => {
    const d = new Date(selectedDate);
    d.setDate(d.getDate() + 1);
    setSelectedDate(d.toISOString().slice(0, 10));
  };

  const handleToday = () => {
    setSelectedDate(new Date().toISOString().slice(0, 10));
  };

  const handlePropose = async (taskId) => {
    try {
      setStatusMessage("Generating optimal schedule proposal...");
      const proposal = await proposeSchedule(taskId);
      setProposalModal(proposal);
      setStatusMessage("");
    } catch (err) {
      const msg = err.response?.data?.error || "Could not generate proposal.";
      setStatusMessage(`❌ ${msg}`);
    }
  };

  const handleApplyProposal = async () => {
    if (!proposalModal || !proposalModal.proposed_start) return;
    setApplying(true);
    try {
      await applyScheduleProposal({
        task_id: proposalModal.task_id,
        proposed_start: proposalModal.proposed_start,
        proposed_end: proposalModal.proposed_end,
        reschedules: proposalModal.reschedules || [],
      });
      setStatusMessage("✅ Schedule proposal applied successfully!");
      setProposalModal(null);
      await loadScheduleData();
      setTimeout(() => setStatusMessage(""), 4000);
    } catch (err) {
      const msg = err.response?.data?.error || "Failed to apply proposal.";
      setStatusMessage(`❌ ${msg}`);
    } finally {
      setApplying(false);
    }
  };

  const formatTime = (isoString) => {
    if (!isoString) return "";
    const d = new Date(isoString);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  const scheduledTasks = tasks.filter((t) => t.scheduled_start);
  const unscheduledTasks = tasks.filter((t) => !t.scheduled_start);

  return (
    <div className="schedule-page" style={{ padding: "1.5rem 0" }}>
      {/* Date Navigation & Controls */}
      <div
        className="glass card"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "1rem",
          marginBottom: "1.5rem",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <img src="/assets/icons/coffee.png" className="px" alt="" />
          <h2 style={{ margin: 0, fontSize: "1.25rem", fontWeight: 600 }}>
            Daily Schedule Timeline
          </h2>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <button className="btn-secondary btn-sm" onClick={handlePrevDay}>
            ◀ Prev
          </button>
          <button className="btn-secondary btn-sm" onClick={handleToday}>
            Today
          </button>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            style={{
              padding: "0.35rem 0.6rem",
              borderRadius: "6px",
              background: "rgba(255, 255, 255, 0.08)",
              color: "inherit",
              border: "1px solid rgba(255, 255, 255, 0.15)",
            }}
          />
          <button className="btn-secondary btn-sm" onClick={handleNextDay}>
            Next ▶
          </button>
        </div>

        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          <span
            className="priority-badge"
            style={{ background: "rgba(255,255,255,0.08)" }}
          >
            {scheduledTasks.length} Scheduled
          </span>
          <span
            className="priority-badge"
            style={{ background: "rgba(122, 199, 79, 0.2)", color: "#7ac74f" }}
          >
            {freeSlots.length} Free Slots
          </span>
          {conflicts.length > 0 && (
            <span
              className="priority-badge"
              style={{ background: "rgba(255, 107, 107, 0.2)", color: "#ff6b6b" }}
            >
              ⚠️ {conflicts.length} Conflict{conflicts.length > 1 ? "s" : ""}
            </span>
          )}
        </div>
      </div>

      {/* Status Alert Message */}
      {statusMessage && (
        <div
          className="glass card"
          style={{
            marginBottom: "1rem",
            padding: "0.75rem 1rem",
            borderLeft: "4px solid var(--accent, #ffd166)",
          }}
        >
          {statusMessage}
        </div>
      )}

      {/* Conflict Warning Banner */}
      {conflicts.length > 0 && (
        <div
          className="glass card"
          style={{
            marginBottom: "1.5rem",
            background: "rgba(255, 107, 107, 0.08)",
            border: "1px solid rgba(255, 107, 107, 0.3)",
          }}
        >
          <div className="card-title" style={{ color: "#ff6b6b" }}>
            <span>⚠️</span>
            <span>Schedule Conflicts Detected</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {conflicts.map((c, idx) => (
              <div
                key={idx}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "0.5rem 0.75rem",
                  background: "rgba(0,0,0,0.2)",
                  borderRadius: "6px",
                }}
              >
                <div>
                  <strong>{c.task_a_title}</strong> overlaps with{" "}
                  <strong>{c.task_b_title}</strong> by{" "}
                  <span style={{ color: "#ff6b6b" }}>{c.overlap_minutes} mins</span>{" "}
                  ({formatTime(c.overlap_start)} – {formatTime(c.overlap_end)})
                </div>
                <button
                  className="btn-primary btn-sm"
                  onClick={() => handlePropose(c.task_b_id)}
                >
                  Auto-Resolve
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Grid: Scheduled Timeline + Unscheduled Sidebar */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "2fr 1fr",
          gap: "1.5rem",
        }}
      >
        {/* Left Column: Timeline */}
        <div className="glass card">
          <div className="card-title">
            <span>📅</span>
            <span>Timeline ({selectedDate})</span>
          </div>

          {loading ? (
            <p style={{ color: "rgba(255,255,255,0.5)", textAlign: "center" }}>
              Loading schedule...
            </p>
          ) : scheduledTasks.length === 0 ? (
            <div style={{ textAlign: "center", padding: "2rem 0", color: "rgba(255,255,255,0.6)" }}>
              <p>No tasks scheduled for this day.</p>
              {freeSlots.length > 0 && (
                <p style={{ fontSize: "0.9rem" }}>
                  💡 You have {freeSlots.length} available work slot(s). Pick a task from the right to auto-schedule!
                </p>
              )}
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {scheduledTasks
                .sort((a, b) => new Date(a.scheduled_start) - new Date(b.scheduled_start))
                .map((task) => (
                  <div
                    key={task.id}
                    className="task-card"
                    style={{
                      borderLeft: `4px solid ${
                        PRIORITY_COLORS[task.priority] || "var(--accent)"
                      }`,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "0.85rem 1rem",
                      borderRadius: "8px",
                      background: "rgba(255,255,255,0.03)",
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: "1rem" }}>
                        {task.title}
                      </div>
                      <div
                        style={{
                          fontSize: "0.85rem",
                          color: "rgba(255,255,255,0.6)",
                          marginTop: "0.2rem",
                        }}
                      >
                        🕒 {formatTime(task.scheduled_start)} –{" "}
                        {formatTime(task.scheduled_end)} (
                        {task.duration_minutes || 60}m)
                      </div>
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <span
                        className="priority-badge"
                        style={{
                          background: `${PRIORITY_COLORS[task.priority]}22`,
                          color: PRIORITY_COLORS[task.priority],
                          fontSize: "0.75rem",
                        }}
                      >
                        {task.priority}
                      </span>
                      {task.is_locked ? (
                        <span className="locked-badge" title="Locked slot">
                          🔒 Locked
                        </span>
                      ) : (
                        <span
                          style={{
                            fontSize: "0.75rem",
                            color: "rgba(255,255,255,0.4)",
                          }}
                        >
                          🔄 Flexible
                        </span>
                      )}
                      <button
                        className="btn-secondary btn-sm"
                        onClick={() => handlePropose(task.id)}
                        title="Re-optimize position"
                      >
                        Reschedule
                      </button>
                    </div>
                  </div>
                ))}
            </div>
          )}

          {/* Free Slots Section */}
          {freeSlots.length > 0 && (
            <div style={{ marginTop: "1.5rem" }}>
              <div
                style={{
                  fontSize: "0.9rem",
                  fontWeight: 600,
                  marginBottom: "0.5rem",
                  color: "#7ac74f",
                }}
              >
                ✨ Open Time Slots:
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                {freeSlots.map((slot, i) => (
                  <div
                    key={i}
                    style={{
                      background: "rgba(122, 199, 79, 0.1)",
                      border: "1px dashed rgba(122, 199, 79, 0.4)",
                      padding: "0.35rem 0.65rem",
                      borderRadius: "6px",
                      fontSize: "0.85rem",
                    }}
                  >
                    {formatTime(slot.start)} – {formatTime(slot.end)} (
                    {slot.duration_minutes}m free)
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Unscheduled / Backlog Tasks */}
        <div className="glass card">
          <div className="card-title">
            <span>📋</span>
            <span>Needs Scheduling</span>
          </div>

          {unscheduledTasks.length === 0 ? (
            <p style={{ color: "rgba(255,255,255,0.5)", fontSize: "0.9rem" }}>
              All current tasks have scheduled time slots!
            </p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
              {unscheduledTasks.map((task) => (
                <div
                  key={task.id}
                  style={{
                    padding: "0.75rem",
                    borderRadius: "6px",
                    background: "rgba(255,255,255,0.03)",
                    border: "1px solid rgba(255,255,255,0.08)",
                  }}
                >
                  <div style={{ fontWeight: 500, fontSize: "0.95rem" }}>
                    {task.title}
                  </div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      marginTop: "0.4rem",
                    }}
                  >
                    <span
                      style={{
                        fontSize: "0.8rem",
                        color: PRIORITY_COLORS[task.priority],
                      }}
                    >
                      {task.priority} • {task.duration_minutes || 60}m
                    </span>
                    <button
                      className="btn-primary btn-sm"
                      onClick={() => handlePropose(task.id)}
                    >
                      Auto-Schedule
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Schedule Proposal Confirmation Modal */}
      {proposalModal && (
        <div className="modal-overlay" onClick={() => setProposalModal(null)}>
          <div
            className="modal glass"
            style={{ maxWidth: "550px" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h2>📅 Schedule Proposal</h2>
              <button
                className="modal-close"
                onClick={() => setProposalModal(null)}
              >
                ✕
              </button>
            </div>

            <div style={{ padding: "1rem 0" }}>
              {proposalModal.status === "NO_SLOT" ? (
                <div>
                  <p style={{ color: "#ff6b6b", fontWeight: 600 }}>
                    ❌ No free slot found for this task on {selectedDate}.
                  </p>
                  <p style={{ fontSize: "0.9rem", color: "rgba(255,255,255,0.7)" }}>
                    Reason: {proposalModal.reason}
                  </p>
                  <p style={{ fontSize: "0.85rem", color: "rgba(255,255,255,0.5)" }}>
                    Try expanding work hours in Settings or marking some tasks as flexible.
                  </p>
                </div>
              ) : (
                <div>
                  <div
                    style={{
                      background: "rgba(122, 199, 79, 0.1)",
                      border: "1px solid rgba(122, 199, 79, 0.3)",
                      padding: "0.85rem",
                      borderRadius: "6px",
                      marginBottom: "1rem",
                    }}
                  >
                    <div style={{ fontSize: "0.85rem", color: "#7ac74f" }}>
                      PROPOSED TIME SLOT:
                    </div>
                    <div style={{ fontSize: "1.2rem", fontWeight: 600, marginTop: "0.2rem" }}>
                      🕒 {formatTime(proposalModal.proposed_start)} –{" "}
                      {formatTime(proposalModal.proposed_end)}
                    </div>
                    <div
                      style={{
                        fontSize: "0.8rem",
                        color: "rgba(255,255,255,0.6)",
                        marginTop: "0.2rem",
                      }}
                    >
                      Strategy: {proposalModal.reason}
                    </div>
                  </div>

                  {/* Rescheduled items if any */}
                  {proposalModal.reschedules && proposalModal.reschedules.length > 0 && (
                    <div style={{ marginTop: "1rem" }}>
                      <div
                        style={{
                          fontSize: "0.85rem",
                          fontWeight: 600,
                          color: "var(--accent, #ffd166)",
                          marginBottom: "0.5rem",
                        }}
                      >
                        ⚠️ Flexible Displacements Required:
                      </div>
                      <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                        {proposalModal.reschedules.map((r, i) => (
                          <div
                            key={i}
                            style={{
                              fontSize: "0.85rem",
                              padding: "0.4rem 0.6rem",
                              background: "rgba(0,0,0,0.2)",
                              borderRadius: "4px",
                            }}
                          >
                            Moving <strong>{r.title}</strong> to{" "}
                            {formatTime(r.proposed_start)} – {formatTime(r.proposed_end)}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="modal-actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setProposalModal(null)}
              >
                Cancel
              </button>
              {proposalModal.status !== "NO_SLOT" && (
                <button
                  type="button"
                  className="btn-primary"
                  onClick={handleApplyProposal}
                  disabled={applying}
                >
                  {applying ? "Applying..." : "Confirm & Book Slot"}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
