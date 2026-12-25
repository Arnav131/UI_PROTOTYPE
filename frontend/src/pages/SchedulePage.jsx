/**
 * SchedulePage — Priority Queue as the highlighted MAIN panel,
 * synchronized active Timeline alongside, and an AI-assisted Reschedule
 * dropdown panel that opens ONLY when the user presses "Reschedule".
 * All changes are explicitly applied by the user.
 */

import { useState, useEffect, useCallback } from "react";
import { getTasks, completeTask, unscheduleTask } from "../api/tasks.js";
import {
  getFreeSlots,
  getConflicts,
  applyScheduleProposal,
  bookSlot,
  aiSuggestReschedule,
} from "../api/schedule.js";
import { getPreferences } from "../api/preferences.js";
import { toLocalDateString } from "../utils.js";
import DayPlanModal from "../components/schedule/DayPlanModal.jsx";

const PRIORITY_COLORS = {
  CRITICAL: "#ff6b6b",
  HIGH: "#ff8c42",
  MEDIUM: "#ffd166",
  LOW: "#7ac74f",
};

const STRATEGY_BADGES = {
  SWAP_PRIORITY: { label: "Priority Swap", color: "#ff8c42" },
  OPEN_SLOT: { label: "Open Slot", color: "#7ac74f" },
  DEFER_TOMORROW: { label: "Defer", color: "#6bb6ff" },
};

export default function SchedulePage() {
  const [selectedDate, setSelectedDate] = useState(() => toLocalDateString());
  const [loading, setLoading] = useState(true);
  const [scheduledTasks, setScheduledTasks] = useState([]);
  const [unscheduledTasks, setUnscheduledTasks] = useState([]);
  const [freeSlots, setFreeSlots] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [defaultBuffer, setDefaultBuffer] = useState(10);
  const [showPlanModal, setShowPlanModal] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  // Inline AI-assisted Reschedule dropdown state (only open for the clicked task)
  const [openRescheduleTaskId, setOpenRescheduleTaskId] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiSuggestion, setAiSuggestion] = useState(null);
  const [aiError, setAiError] = useState("");
  const [applyingOptionId, setApplyingOptionId] = useState(null);

  const flash = (msg, timeout = 3500) => {
    setStatusMessage(msg);
    if (timeout > 0) setTimeout(() => setStatusMessage(""), timeout);
  };

  useEffect(() => {
    getPreferences()
      .then((prefs) => {
        if (prefs && typeof prefs.buffer_minutes === "number") {
          setDefaultBuffer(prefs.buffer_minutes);
        }
      })
      .catch(() => {});
  }, []);

  const loadScheduleData = useCallback(async () => {
    setLoading(true);
    try {
      const [dayTasksData, unscheduledData, slotsData, conflictsData] = await Promise.all([
        getTasks({ date: selectedDate, ordering: "smart" }),
        getTasks({ unscheduled: true, ordering: "smart" }),
        getFreeSlots(selectedDate),
        getConflicts(selectedDate),
      ]);

      const dayItems = Array.isArray(dayTasksData) ? dayTasksData : dayTasksData.results || [];
      const queueItems = Array.isArray(unscheduledData)
        ? unscheduledData
        : unscheduledData.results || [];

      // Synchronize with Tasks: show only active tasks on the schedule timeline
      setScheduledTasks(
        dayItems.filter(
          (t) =>
            t.scheduled_start &&
            (t.status === "TODO" || t.status === "IN_PROGRESS")
        )
      );
      setUnscheduledTasks(
        queueItems.filter((t) => t.status === "TODO" || t.status === "IN_PROGRESS")
      );
      setFreeSlots(Array.isArray(slotsData) ? slotsData : []);
      setConflicts(conflictsData?.conflicts || []);
    } catch {
      flash("Failed to load schedule data.");
    } finally {
      setLoading(false);
    }
  }, [selectedDate]);

  useEffect(() => {
    loadScheduleData();
  }, [loadScheduleData]);

  useEffect(() => {
    if (!openRescheduleTaskId) return;
    const onKey = (e) => {
      if (e.key === "Escape") {
        setOpenRescheduleTaskId(null);
        setAiSuggestion(null);
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [openRescheduleTaskId]);

  const shiftDay = (delta) => {
    const [y, m, d] = selectedDate.split("-").map(Number);
    const next = new Date(y, m - 1, d + delta);
    setSelectedDate(toLocalDateString(next));
    setOpenRescheduleTaskId(null);
    setAiSuggestion(null);
  };

  const handleToday = () => {
    setSelectedDate(toLocalDateString());
    setOpenRescheduleTaskId(null);
    setAiSuggestion(null);
  };

  const toggleRescheduleDropdown = async (taskId) => {
    if (openRescheduleTaskId === taskId) {
      setOpenRescheduleTaskId(null);
      setAiSuggestion(null);
      setAiError("");
      return;
    }
    setOpenRescheduleTaskId(taskId);
    setAiSuggestion(null);
    setAiError("");
    setAiLoading(true);
    try {
      const data = await aiSuggestReschedule(taskId, selectedDate);
      setAiSuggestion(data);
    } catch (err) {
      const msg = err.response?.data?.detail || "Could not generate suggestions right now.";
      setAiError(msg);
    } finally {
      setAiLoading(false);
    }
  };

  const handleApplyOption = async (option) => {
    setApplyingOptionId(option.id);
    try {
      await applyScheduleProposal({
        task_id: option.task_id,
        proposed_start: option.proposed_start,
        proposed_end: option.proposed_end,
        reschedules: (option.reschedules || []).map((r) => ({
          task_id: r.task_id,
          proposed_start: r.proposed_start,
          proposed_end: r.proposed_end,
        })),
      });
      setOpenRescheduleTaskId(null);
      setAiSuggestion(null);
      flash(
        option.reschedules?.length
          ? "Schedule updated! Higher-priority task placed first."
          : "Task rescheduled successfully."
      );
      await loadScheduleData();
    } catch (err) {
      const msg = err.response?.data?.detail || err.response?.data?.reschedules || "Failed to apply option.";
      flash(String(msg));
    } finally {
      setApplyingOptionId(null);
    }
  };

  const handleQuickBook = async (task, slotStart = null) => {
    const dur = task.duration_minutes || 30;
    try {
      let targetStart = slotStart;
      if (!targetStart) {
        const fit = freeSlots.find((s) => s.duration_minutes >= dur);
        if (!fit) {
          // Open the AI-assisted Reschedule dropdown to suggest swapping lower-priority tasks
          await toggleRescheduleDropdown(task.id);
          return;
        }
        targetStart = fit.start;
      }
      await bookSlot({ task_id: task.id, start: targetStart });
      flash(`Booked "${task.title}" at ${formatTime(targetStart)}.`);
      await loadScheduleData();
    } catch (err) {
      const msg = err.response?.data?.start || "Could not book that slot.";
      flash(String(msg));
    }
  };

  const handleComplete = async (task) => {
    try {
      await completeTask(task.id);
      if (openRescheduleTaskId === task.id) {
        setOpenRescheduleTaskId(null);
        setAiSuggestion(null);
      }
      flash(`Completed "${task.title}".`);
      await loadScheduleData();
    } catch {
      flash("Could not mark task done.");
    }
  };

  const handleUnschedule = async (task) => {
    try {
      await unscheduleTask(task.id);
      flash(`Moved "${task.title}" back to Priority Queue.`);
      await loadScheduleData();
    } catch {
      flash("Could not unschedule task.");
    }
  };

  const formatTime = (isoString) => {
    if (!isoString) return "";
    return new Date(isoString).toLocaleTimeString([], {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    });
  };

  const formatDateTimeShort = (isoString) => {
    if (!isoString) return "";
    const d = new Date(isoString);
    const todayStr = toLocalDateString();
    const dStr = toLocalDateString(d);
    const timeStr = d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit", hour12: true });
    if (dStr === todayStr) return `Today ${timeStr}`;
    const tmrw = new Date();
    tmrw.setDate(tmrw.getDate() + 1);
    if (dStr === toLocalDateString(tmrw)) return `Tomorrow ${timeStr}`;
    return `${d.toLocaleDateString([], { month: "short", day: "numeric" })} ${timeStr}`;
  };

  const renderRescheduleDropdown = (taskId) => {
    if (openRescheduleTaskId !== taskId) return null;

    return (
      <div
        className="glass-inset"
        style={{
          marginTop: "0.65rem",
          padding: "0.85rem",
          borderRadius: "8px",
          border: "1px solid rgba(255, 140, 66, 0.35)",
          background: "rgba(18, 20, 34, 0.82)",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "0.55rem",
            gap: "0.5rem",
          }}
        >
          <span style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--accent)" }}>
            {aiSuggestion?.ai_powered
              ? "✨ AI-Assisted Reschedule Options"
              : "⚡ Smart Reschedule Options"}
          </span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => {
              setOpenRescheduleTaskId(null);
              setAiSuggestion(null);
            }}
            style={{ padding: "2px 8px", fontSize: "0.72rem" }}
          >
            Close
          </button>
        </div>

        {aiLoading ? (
          <div style={{ fontSize: "0.85rem", color: "rgba(255,255,255,0.65)", padding: "0.4rem 0" }}>
            Analyzing priority order & open slots...
          </div>
        ) : aiError ? (
          <div style={{ fontSize: "0.85rem", color: "#ff6b6b" }}>{aiError}</div>
        ) : aiSuggestion ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.55rem" }}>
            <div style={{ fontSize: "0.85rem", color: "rgba(255,255,255,0.88)" }}>
              {aiSuggestion.headline}
            </div>

            {aiSuggestion.options.length === 0 ? (
              <div style={{ fontSize: "0.82rem", color: "rgba(255,255,255,0.6)" }}>
                No open slots available. Try extending your work hours in Settings.
              </div>
            ) : (
              aiSuggestion.options.map((opt) => {
                const badge = STRATEGY_BADGES[opt.strategy] || {
                  label: opt.strategy,
                  color: "#ffd166",
                };
                return (
                  <div
                    key={opt.id}
                    style={{
                      padding: "0.65rem 0.75rem",
                      borderRadius: "6px",
                      background: opt.recommended
                        ? "rgba(255, 140, 66, 0.1)"
                        : "rgba(255,255,255,0.03)",
                      border: opt.recommended
                        ? "1px solid rgba(255, 140, 66, 0.5)"
                        : "1px solid rgba(255,255,255,0.09)",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "0.75rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <div style={{ flex: "1 1 200px", minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", flexWrap: "wrap" }}>
                        <strong style={{ fontSize: "0.88rem" }}>
                          {formatDateTimeShort(opt.proposed_start)} – {formatTime(opt.proposed_end)}
                        </strong>
                        <span
                          className="priority-badge"
                          style={{
                            background: `${badge.color}22`,
                            color: badge.color,
                            fontSize: "0.68rem",
                          }}
                        >
                          {badge.label}
                        </span>
                        {opt.recommended && (
                          <span
                            className="priority-badge"
                            style={{
                              background: "rgba(122,199,79,0.22)",
                              color: "#7ac74f",
                              fontSize: "0.68rem",
                            }}
                          >
                            Recommended
                          </span>
                        )}
                      </div>
                      <div
                        style={{
                          fontSize: "0.79rem",
                          color: "rgba(255,255,255,0.7)",
                          marginTop: "0.25rem",
                        }}
                      >
                        {opt.explanation}
                      </div>
                      {opt.reschedules?.length > 0 && (
                        <div style={{ fontSize: "0.75rem", color: "#ffd166", marginTop: "0.25rem" }}>
                          Moves: {opt.reschedules.map((r) => `"${r.title}" (${r.priority}) → ${formatDateTimeShort(r.proposed_start)}`).join(", ")}
                        </div>
                      )}
                    </div>
                    <button
                      type="button"
                      className={opt.recommended ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
                      disabled={applyingOptionId === opt.id}
                      onClick={() => handleApplyOption(opt)}
                    >
                      {applyingOptionId === opt.id ? "Applying..." : "Apply"}
                    </button>
                  </div>
                );
              })
            )}
          </div>
        ) : null}
      </div>
    );
  };

  // Combine scheduled + unscheduled into one highlighted Priority Queue ordered by smart score
  const combinedQueue = [...unscheduledTasks, ...scheduledTasks].sort(
    (a, b) => (b.priority_score || 0) - (a.priority_score || 0)
  );
  const topUnscheduled = unscheduledTasks[0] || null;
  const now = new Date();

  return (
    <div className="schedule-page" style={{ padding: "1rem 0" }}>
      {/* Date Navigation & Primary Actions */}
      <div
        className="glass card"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "1rem",
          marginBottom: "1.25rem",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <img src="/assets/icons/coffee.png" className="px" alt="" />
          <h2 style={{ margin: 0, fontSize: "1.25rem", fontWeight: 600 }}>Schedule</h2>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
          <button className="btn-secondary btn-sm" onClick={() => shiftDay(-1)}>
            ◀
          </button>
          <button className="btn-secondary btn-sm" onClick={handleToday}>
            Today
          </button>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => {
              setSelectedDate(e.target.value);
              setOpenRescheduleTaskId(null);
              setAiSuggestion(null);
            }}
            style={{
              padding: "0.35rem 0.6rem",
              borderRadius: "6px",
              background: "rgba(255, 255, 255, 0.08)",
              color: "inherit",
              border: "1px solid rgba(255, 255, 255, 0.15)",
            }}
          />
          <button className="btn-secondary btn-sm" onClick={() => shiftDay(1)}>
            ▶
          </button>
        </div>

        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
          <span className="priority-badge" style={{ background: "rgba(255, 140, 66, 0.18)", color: "var(--accent)" }}>
            {combinedQueue.length} Active
          </span>
          <span className="priority-badge" style={{ background: "rgba(122, 199, 79, 0.2)", color: "#7ac74f" }}>
            {scheduledTasks.length} Planned
          </span>
          {conflicts.length > 0 && (
            <span className="priority-badge" style={{ background: "rgba(255, 107, 107, 0.2)", color: "#ff6b6b" }}>
              {conflicts.length} Overlap{conflicts.length > 1 ? "s" : ""}
            </span>
          )}
          <button className="btn-primary btn-sm" onClick={() => setShowPlanModal(true)}>
            Auto-Plan Day
          </button>
        </div>
      </div>

      {statusMessage && (
        <div
          className="glass card"
          style={{
            marginBottom: "1rem",
            padding: "0.7rem 1rem",
            borderLeft: "4px solid var(--accent, #ffd166)",
          }}
        >
          {statusMessage}
        </div>
      )}

      {/* Overlap Warning Banner */}
      {conflicts.length > 0 && (
        <div
          className="glass card"
          style={{
            marginBottom: "1.25rem",
            background: "rgba(255, 107, 107, 0.08)",
            border: "1px solid rgba(255, 107, 107, 0.3)",
          }}
        >
          <div className="card-title" style={{ color: "#ff6b6b" }}>
            <span>Overlapping Tasks</span>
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
                  <strong>{c.task_a_title}</strong> overlaps with <strong>{c.task_b_title}</strong> by{" "}
                  <span style={{ color: "#ff6b6b" }}>{c.overlap_minutes}m</span>
                </div>
                <button
                  className="btn-primary btn-sm"
                  onClick={() => toggleRescheduleDropdown(c.task_b_id)}
                >
                  AI Reschedule
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* MAIN GRID: Highlighted Priority Queue (Main) + Compact Timeline */}
      <div className="schedule-grid">
        {/* MAIN PANEL: Highlighted Priority Queue */}
        <div
          className="glass card"
          style={{
            border: "1.5px solid rgba(255, 140, 66, 0.55)",
            boxShadow: "0 8px 28px rgba(255, 140, 66, 0.12)",
          }}
        >
          <div className="card-title" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <img src="/assets/icons/fire.png" className="px" alt="" />
              <span style={{ fontSize: "1.1rem", fontWeight: 700, color: "var(--accent)" }}>
                Priority Queue
              </span>
            </div>
            <span style={{ fontSize: "0.78rem", color: "rgba(255,255,255,0.6)" }}>
              Click Reschedule for AI-assisted slot & swap options
            </span>
          </div>

          {loading ? (
            <p style={{ color: "rgba(255,255,255,0.5)", textAlign: "center" }}>Loading priority queue...</p>
          ) : combinedQueue.length === 0 ? (
            <div style={{ textAlign: "center", padding: "2rem 0", color: "rgba(255,255,255,0.65)" }}>
              All caught up! No active tasks waiting.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {combinedQueue.map((task) => {
                const isMissed =
                  Boolean(task.scheduled_start) && new Date(task.scheduled_start) < now;
                const isDropdownOpen = openRescheduleTaskId === task.id;

                return (
                  <div
                    key={task.id}
                    style={{
                      borderLeft: `4px solid ${PRIORITY_COLORS[task.priority] || "var(--accent)"}`,
                      padding: "0.85rem 1rem",
                      borderRadius: "8px",
                      background: isMissed
                        ? "rgba(255, 107, 107, 0.08)"
                        : "rgba(255,255,255,0.035)",
                      border: isDropdownOpen
                        ? "1px solid rgba(255, 140, 66, 0.5)"
                        : "1px solid rgba(255,255,255,0.06)",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: "0.75rem",
                        flexWrap: "wrap",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: "0.65rem", minWidth: 0, flex: "1 1 200px" }}>
                        <button
                          type="button"
                          className="quick-task-check"
                          onClick={() => handleComplete(task)}
                          title="Mark as done"
                          aria-label={`Mark "${task.title}" done`}
                          style={{
                            borderColor: PRIORITY_COLORS[task.priority],
                            background: "transparent",
                            cursor: "pointer",
                            padding: 0,
                          }}
                        />
                        <div style={{ minWidth: 0 }}>
                          <div style={{ fontWeight: 600, fontSize: "0.98rem" }}>
                            {task.title}
                            {task.is_locked && (
                              <span className="locked-badge" style={{ marginLeft: 6 }} title="Fixed time">
                                🔒
                              </span>
                            )}
                          </div>
                          <div
                            style={{
                              display: "flex",
                              gap: "0.45rem",
                              alignItems: "center",
                              flexWrap: "wrap",
                              fontSize: "0.78rem",
                              color: "rgba(255,255,255,0.65)",
                              marginTop: "0.2rem",
                            }}
                          >
                            <span
                              className="priority-badge"
                              style={{
                                background: `${PRIORITY_COLORS[task.priority]}22`,
                                color: PRIORITY_COLORS[task.priority],
                                fontSize: "0.7rem",
                              }}
                            >
                              {task.priority}
                            </span>
                            {isMissed && (
                              <span
                                className="priority-badge"
                                style={{
                                  background: "rgba(255,107,107,0.22)",
                                  color: "#ff6b6b",
                                  fontSize: "0.7rem",
                                }}
                              >
                                Missed
                              </span>
                            )}
                            {!isMissed &&
                              task.priority_reason &&
                              task.priority_reason.toUpperCase() !== task.priority && (
                                <span
                                  className="priority-badge"
                                  style={{
                                    background: "rgba(255,255,255,0.08)",
                                    color: "rgba(255,255,255,0.85)",
                                    fontSize: "0.7rem",
                                  }}
                                >
                                  {task.priority_reason}
                                </span>
                              )}
                            <span>{task.duration_minutes || 30}m</span>
                            {task.scheduled_start ? (
                              <span>• {formatTime(task.scheduled_start)} – {formatTime(task.scheduled_end)}</span>
                            ) : (
                              <span style={{ color: "#ffd166" }}>• Unscheduled</span>
                            )}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                        {!task.scheduled_start && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => handleQuickBook(task)}
                          >
                            Add
                          </button>
                        )}
                        <button
                          type="button"
                          className={isDropdownOpen ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
                          onClick={() => toggleRescheduleDropdown(task.id)}
                        >
                          {isDropdownOpen ? "Reschedule ▴" : "Reschedule ▾"}
                        </button>
                        {task.scheduled_start && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => handleUnschedule(task)}
                            title="Return to unscheduled queue"
                          >
                            ✕
                          </button>
                        )}
                      </div>
                    </div>

                    {/* Inline AI-Assisted Reschedule Dropdown (only visible when pressed) */}
                    {renderRescheduleDropdown(task.id)}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* SIDE PANEL: Compact Day Timeline + Clickable Open Slots */}
        <div className="glass card">
          <div className="card-title">
            <span>Timeline ({selectedDate})</span>
          </div>

          {loading ? (
            <p style={{ color: "rgba(255,255,255,0.5)", fontSize: "0.9rem" }}>Loading...</p>
          ) : scheduledTasks.length === 0 ? (
            <p style={{ color: "rgba(255,255,255,0.55)", fontSize: "0.9rem" }}>
              Nothing booked for this day yet.
            </p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.55rem" }}>
              {[...scheduledTasks]
                .sort((a, b) => new Date(a.scheduled_start) - new Date(b.scheduled_start))
                .map((task) => (
                  <div
                    key={task.id}
                    style={{
                      padding: "0.6rem 0.75rem",
                      borderRadius: "6px",
                      background: "rgba(255,255,255,0.03)",
                      borderLeft: `3px solid ${PRIORITY_COLORS[task.priority] || "#ffd166"}`,
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>{task.title}</div>
                    <div style={{ fontSize: "0.78rem", color: "rgba(255,255,255,0.6)", marginTop: "0.15rem" }}>
                      {formatTime(task.scheduled_start)} – {formatTime(task.scheduled_end)} ({task.duration_minutes || 30}m)
                    </div>
                  </div>
                ))}
            </div>
          )}

          {freeSlots.length > 0 && (
            <div style={{ marginTop: "1.25rem" }}>
              <div style={{ fontSize: "0.84rem", fontWeight: 600, marginBottom: "0.45rem", color: "#7ac74f" }}>
                Open Slots{topUnscheduled ? ` — click for "${topUnscheduled.title}"` : ""}
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                {freeSlots.map((slot, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => topUnscheduled && handleQuickBook(topUnscheduled, slot.start)}
                    disabled={!topUnscheduled}
                    style={{
                      background: "rgba(122, 199, 79, 0.1)",
                      border: "1px dashed rgba(122, 199, 79, 0.45)",
                      color: "inherit",
                      padding: "0.3rem 0.55rem",
                      borderRadius: "6px",
                      fontSize: "0.78rem",
                      cursor: topUnscheduled ? "pointer" : "default",
                    }}
                  >
                    {formatTime(slot.start)} – {formatTime(slot.end)} ({slot.duration_minutes}m)
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {showPlanModal && (
        <DayPlanModal
          date={selectedDate}
          defaultBuffer={defaultBuffer}
          onClose={() => setShowPlanModal(false)}
          onApplied={(res) => {
            flash(`Scheduled ${res.summary?.planned_count || 0} task(s)!`);
            loadScheduleData();
          }}
        />
      )}
    </div>
  );
}
