/**
 * TasksPage — unified, priority-first task hub.
 *
 * Features:
 * - Always-visible inline quick-add (title + priority chip + duration pill + when).
 * - Smart Priority Queue ordering (priority + overdue/deadline urgency + quick wins).
 * - One-click priority cycling, Plan (next open slot), Unschedule, and Complete.
 * - One-click "Auto-Plan Day" button powered by the deterministic DayPlanner.
 * - Progressive disclosure modal (basic fields visible; advanced options collapsed).
 */

import { useState, useEffect, useCallback, useRef } from "react";
import {
  getTasks,
  createTask,
  updateTask,
  deleteTask,
  completeTask,
  reopenTask,
  unscheduleTask,
} from "../api/tasks.js";
import { getFreeSlots, bookSlot } from "../api/schedule.js";
import { getPreferences } from "../api/preferences.js";
import { toLocalDateString, toLocalDatetimeInputString } from "../utils.js";
import DayPlanModal from "../components/schedule/DayPlanModal.jsx";
import ConfirmDialog from "../components/ConfirmDialog.jsx";

const PRIORITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"];
const PRIORITY_SHORT = { LOW: "L", MEDIUM: "M", HIGH: "H", CRITICAL: "C" };
const DURATION_OPTIONS = [15, 30, 45, 60];

const PRIORITY_COLORS = {
  CRITICAL: "#ff6b6b",
  HIGH: "#ff8c42",
  MEDIUM: "#ffd166",
  LOW: "#7ac74f",
};

const TABS = [
  { id: "queue", label: "Priority Queue" },
  { id: "today", label: "Today" },
  { id: "unscheduled", label: "Unscheduled" },
  { id: "done", label: "Done" },
];

const EMPTY_FORM = {
  title: "",
  description: "",
  notes: "",
  priority: "MEDIUM",
  deadline: "",
  scheduled_start: "",
  estimated_duration_minutes: 30,
  is_locked: false,
  is_flexible: true,
};

function nextPriority(current) {
  const idx = PRIORITIES.indexOf(current);
  return PRIORITIES[(idx + 1) % PRIORITIES.length];
}

export default function TasksPage() {
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("queue");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [page, setPage] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [defaultBuffer, setDefaultBuffer] = useState(10);
  const [showPlanModal, setShowPlanModal] = useState(false);

  // Quick-add state
  const quickInputRef = useRef(null);
  const [quickTitle, setQuickTitle] = useState("");
  const [quickPriority, setQuickPriority] = useState("MEDIUM");
  const [quickDuration, setQuickDuration] = useState(30);
  const [quickWhen, setQuickWhen] = useState("queue"); // queue | today | tomorrow
  const [addingQuick, setAddingQuick] = useState(false);

  // Confirm delete dialog
  const [pendingDelete, setPendingDelete] = useState(null);

  // Modal state
  const [showModal, setShowModal] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const flash = (msg) => {
    setStatusMessage(msg);
    setTimeout(() => setStatusMessage(""), 3500);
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

  const loadTasks = useCallback(async () => {
    try {
      const filters = { ordering: "smart", page };
      if (priorityFilter) filters.priority = priorityFilter;

      if (activeTab === "done") {
        filters.status = "COMPLETED";
      } else if (activeTab === "today") {
        filters.date = toLocalDateString();
      } else if (activeTab === "unscheduled") {
        filters.unscheduled = true;
      }

      const data = await getTasks(filters);
      let list = Array.isArray(data) ? data : data.results || [];
      if (!Array.isArray(data)) {
        setTotalCount(data.count || list.length);
        setHasNextPage(Boolean(data.next));
      } else {
        setTotalCount(list.length);
        setHasNextPage(false);
      }
      if (activeTab === "queue") {
        list = list.filter((t) => t.status === "TODO" || t.status === "IN_PROGRESS");
      }
      setTasks(list);
    } catch {
      flash("Could not load tasks. Please retry.");
    } finally {
      setLoading(false);
    }
  }, [activeTab, priorityFilter, page]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  // Keyboard shortcuts: "/" focuses quick-add, Escape closes modal
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape" && showModal) {
        setShowModal(false);
        return;
      }
      if (
        e.key === "/" &&
        !showModal &&
        !showPlanModal &&
        !pendingDelete &&
        !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)
      ) {
        e.preventDefault();
        quickInputRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [showModal, showPlanModal, pendingDelete]);

  const handleQuickAdd = async (e) => {
    e.preventDefault();
    const title = quickTitle.trim();
    if (!title || addingQuick) return;

    setAddingQuick(true);
    try {
      const payload = {
        title,
        priority: quickPriority,
        estimated_duration_minutes: quickDuration,
        is_flexible: true,
        is_locked: false,
      };

      if (quickWhen === "today" || quickWhen === "tomorrow") {
        const target = new Date();
        if (quickWhen === "tomorrow") target.setDate(target.getDate() + 1);
        const dateStr = toLocalDateString(target);
        const created = await createTask(payload);
        // Try booking the earliest free slot on that day automatically
        try {
          const slots = await getFreeSlots(dateStr);
          const fit = (Array.isArray(slots) ? slots : []).find(
            (s) => s.duration_minutes >= quickDuration
          );
          if (fit) {
            await bookSlot({ task_id: created.id, start: fit.start });
            flash(`Added & planned for ${quickWhen}.`);
          } else {
            flash(`Added to queue — no ${quickDuration}m gap left ${quickWhen}.`);
          }
        } catch {
          flash("Added to your priority queue.");
        }
      } else {
        await createTask(payload);
        flash("Added to your priority queue.");
      }

      setQuickTitle("");
      await loadTasks();
    } catch {
      flash("Failed to add task.");
    } finally {
      setAddingQuick(false);
    }
  };

  const handleCyclePriority = async (e, task) => {
    e.stopPropagation();
    const updatedPriority = nextPriority(task.priority);
    try {
      await updateTask(task.id, { priority: updatedPriority });
      await loadTasks();
    } catch {
      flash("Could not update priority.");
    }
  };

  const handleQuickPlanTask = async (e, task) => {
    e.stopPropagation();
    const todayStr = toLocalDateString();
    const dur = task.duration_minutes || 30;
    try {
      const slots = await getFreeSlots(todayStr);
      const fit = (Array.isArray(slots) ? slots : []).find((s) => s.duration_minutes >= dur);
      if (!fit) {
        flash(`No ${dur}m open slot left today. Try Auto-Plan Day.`);
        return;
      }
      await bookSlot({ task_id: task.id, start: fit.start });
      const timeLabel = new Date(fit.start).toLocaleTimeString([], {
        hour: "numeric",
        minute: "2-digit",
        hour12: true,
      });
      flash(`Planned "${task.title}" at ${timeLabel}.`);
      await loadTasks();
    } catch (err) {
      const msg = err.response?.data?.start || "Could not place task.";
      flash(String(msg));
    }
  };

  const handleUnschedule = async (e, task) => {
    e.stopPropagation();
    try {
      await unscheduleTask(task.id);
      flash(`Moved "${task.title}" back to queue.`);
      await loadTasks();
    } catch {
      flash("Could not unschedule task.");
    }
  };

  const openCreate = () => {
    setEditingTask(null);
    setForm({ ...EMPTY_FORM });
    setShowAdvanced(false);
    setError("");
    setShowModal(true);
  };

  const openEdit = (task) => {
    setEditingTask(task);
    setForm({
      title: task.title,
      description: task.description || "",
      notes: task.notes || "",
      priority: task.priority,
      deadline: toLocalDatetimeInputString(task.deadline),
      scheduled_start: toLocalDatetimeInputString(task.scheduled_start),
      estimated_duration_minutes: task.duration_minutes || 30,
      is_locked: task.is_locked,
      is_flexible: task.is_flexible,
    });
    setShowAdvanced(Boolean(task.deadline || task.description || task.notes || task.is_locked));
    setError("");
    setShowModal(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);

    const payload = { ...form };
    payload.deadline = payload.deadline ? new Date(payload.deadline).toISOString() : null;
    payload.scheduled_start = payload.scheduled_start
      ? new Date(payload.scheduled_start).toISOString()
      : null;

    try {
      if (editingTask) {
        await updateTask(editingTask.id, payload);
      } else {
        await createTask(payload);
      }
      setShowModal(false);
      await loadTasks();
    } catch (err) {
      const data = err.response?.data;
      if (data) {
        const msg =
          typeof data === "string"
            ? data
            : Object.entries(data)
                .map(([k, v]) => `${k}: ${[].concat(v).join(", ")}`)
                .join("; ");
        setError(msg);
      } else {
        setError("Failed to save task.");
      }
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = (task) => {
    setPendingDelete(task);
  };

  const confirmDelete = async () => {
    const task = pendingDelete;
    setPendingDelete(null);
    if (!task) return;
    try {
      await deleteTask(task.id);
      flash(`Deleted "${task.title}".`);
      await loadTasks();
    } catch {
      flash("Could not delete task.");
    }
  };

  const handleComplete = async (task) => {
    try {
      if (task.status === "COMPLETED") {
        await reopenTask(task.id);
      } else {
        await completeTask(task.id);
      }
      await loadTasks();
    } catch {
      flash("Could not update task status.");
    }
  };

  const set = (key) => (e) => {
    const val = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setForm((prev) => {
      const next = { ...prev, [key]: val };
      if (key === "is_locked" && val) next.is_flexible = false;
      return next;
    });
  };

  const formatTime = (iso) => {
    if (!iso) return "";
    return new Date(iso).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    });
  };

  return (
    <div className="tasks-page">
      <div className="tasks-header">
        <h1 className="page-title">
          <img src="/assets/icons/todo.png" className="px px-lg" alt="" />
          Tasks
        </h1>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <button className="btn-primary" onClick={() => setShowPlanModal(true)}>
            Auto-Plan Day
          </button>
          <button className="btn-secondary" onClick={openCreate}>
            Full Form
          </button>
        </div>
      </div>

      {/* Inline Quick-Add Bar */}
      <form
        onSubmit={handleQuickAdd}
        className="glass card"
        style={{
          padding: "0.85rem 1rem",
          marginBottom: "1rem",
          display: "flex",
          flexWrap: "wrap",
          gap: "0.6rem",
          alignItems: "center",
        }}
      >
        <input
          ref={quickInputRef}
          type="text"
          className="form-input glass-inset"
          value={quickTitle}
          onChange={(e) => setQuickTitle(e.target.value)}
          placeholder="Quick add a task (press / to focus, Enter to save)..."
          style={{ flex: "1 1 220px", minWidth: "180px" }}
        />

        {/* Priority pills */}
        <div style={{ display: "flex", gap: "0.25rem" }} title="Priority">
          {PRIORITIES.map((p) => {
            const active = quickPriority === p;
            return (
              <button
                key={p}
                type="button"
                onClick={() => setQuickPriority(p)}
                title={p}
                style={{
                  padding: "0.35rem 0.55rem",
                  borderRadius: "6px",
                  fontSize: "0.75rem",
                  fontWeight: 600,
                  cursor: "pointer",
                  border: `1px solid ${active ? PRIORITY_COLORS[p] : "rgba(255,255,255,0.12)"}`,
                  background: active ? `${PRIORITY_COLORS[p]}33` : "transparent",
                  color: active ? PRIORITY_COLORS[p] : "rgba(255,255,255,0.6)",
                }}
              >
                {PRIORITY_SHORT[p]}
              </button>
            );
          })}
        </div>

        {/* Duration pills */}
        <select
          className="filter-select glass-inset"
          value={quickDuration}
          onChange={(e) => setQuickDuration(Number(e.target.value))}
          title="Duration"
        >
          {DURATION_OPTIONS.map((m) => (
            <option key={m} value={m}>
              {m}m
            </option>
          ))}
        </select>

        {/* When selector */}
        <select
          className="filter-select glass-inset"
          value={quickWhen}
          onChange={(e) => setQuickWhen(e.target.value)}
          title="When to schedule"
        >
          <option value="queue">Queue</option>
          <option value="today">Today</option>
          <option value="tomorrow">Tomorrow</option>
        </select>

        <button
          type="submit"
          className="btn-primary btn-sm"
          disabled={!quickTitle.trim() || addingQuick}
        >
          {addingQuick ? "Adding..." : "+ Add"}
        </button>
      </form>

      {statusMessage && (
        <div
          className="glass card"
          style={{
            marginBottom: "0.85rem",
            padding: "0.6rem 0.9rem",
            borderLeft: "4px solid var(--accent, #ffd166)",
            fontSize: "0.9rem",
          }}
        >
          {statusMessage}
        </div>
      )}

      {/* View Tabs & Priority Filter */}
      <div
        className="task-filters"
        style={{ justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}
      >
        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={activeTab === tab.id ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
              onClick={() => {
                setActiveTab(tab.id);
                setPage(1);
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <select
          className="filter-select glass-inset"
          value={priorityFilter}
          onChange={(e) => {
            setPriorityFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All Priorities</option>
          {PRIORITIES.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </div>

      {/* Task List */}
      {loading ? (
        <div className="tasks-loading">Loading tasks...</div>
      ) : tasks.length === 0 ? (
        <div className="tasks-empty glass">
          <img src="/assets/icons/star.png" className="px px-lg" alt="" />
          <p>
            {activeTab === "done"
              ? "No completed tasks yet."
              : activeTab === "today"
              ? "Nothing planned for today yet. Click Auto-Plan Day to fill open time."
              : "All clear! Type above to add your next task."}
          </p>
        </div>
      ) : (
        <div className="task-list">
          {tasks.map((task) => {
            const reason = task.priority_reason;
            const showReasonTag =
              reason &&
              reason !== "Done" &&
              reason !== "Cancelled" &&
              reason.toUpperCase() !== task.priority;

            return (
              <div
                key={task.id}
                className={`task-card glass${task.status === "COMPLETED" ? " task-done" : ""}`}
              >
                <button
                  className="task-check-btn"
                  onClick={() => handleComplete(task)}
                  style={{ borderColor: PRIORITY_COLORS[task.priority] }}
                  title={task.status === "COMPLETED" ? "Reopen task" : "Complete task"}
                >
                  {task.status === "COMPLETED" && (
                    <img src="/assets/icons/check.png" className="px" alt="" />
                  )}
                </button>

                <div className="task-body" onClick={() => openEdit(task)}>
                  <div className="task-title-row">
                    <span className="task-title">{task.title}</span>
                    {task.is_locked && (
                      <span className="locked-badge" title="Locked time slot">
                        🔒
                      </span>
                    )}
                  </div>
                  <div className="task-meta">
                    <button
                      type="button"
                      className="priority-badge"
                      onClick={(e) => handleCyclePriority(e, task)}
                      title={`Click to change priority (score ${task.priority_score ?? "—"})`}
                      style={{
                        background: PRIORITY_COLORS[task.priority] + "22",
                        color: PRIORITY_COLORS[task.priority],
                        border: "none",
                        cursor: "pointer",
                      }}
                    >
                      {task.priority}
                    </button>
                    {showReasonTag && (
                      <span
                        className="priority-badge"
                        style={{
                          background:
                            reason === "Overdue"
                              ? "rgba(255,107,107,0.18)"
                              : "rgba(255,255,255,0.08)",
                          color:
                            reason === "Overdue"
                              ? "#ff6b6b"
                              : "rgba(255,255,255,0.8)",
                          fontSize: "0.72rem",
                        }}
                      >
                        {reason}
                      </span>
                    )}
                    {task.scheduled_start && (
                      <span className="task-time">📅 {formatTime(task.scheduled_start)}</span>
                    )}
                    {task.duration_minutes && (
                      <span className="task-duration">⏱ {task.duration_minutes}m</span>
                    )}
                    {task.deadline && (
                      <span className={`task-deadline${task.is_overdue ? " overdue" : ""}`}>
                        ⏰ {formatTime(task.deadline)}
                      </span>
                    )}
                  </div>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                  {task.status !== "COMPLETED" && task.status !== "CANCELLED" && (
                    task.scheduled_start ? (
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={(e) => handleUnschedule(e, task)}
                        title="Return to unscheduled queue"
                      >
                        Unschedule
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={(e) => handleQuickPlanTask(e, task)}
                        title="Place in earliest free slot today"
                      >
                        Plan
                      </button>
                    )
                  )}
                  <button
                    className="task-delete-btn"
                    onClick={() => handleDelete(task)}
                    title="Delete task"
                  >
                    <img src="/assets/icons/trash.png" className="px" alt="" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Pagination controls when more than one page exists */}
      {(page > 1 || hasNextPage) && (
        <div
          style={{
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            gap: "0.75rem",
            marginTop: "1rem",
          }}
        >
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            ← Prev
          </button>
          <span style={{ fontSize: "0.85rem", opacity: 0.75 }}>
            Page {page}{totalCount > 0 ? ` (${totalCount} total)` : ""}
          </span>
          <button
            type="button"
            className="btn-secondary btn-sm"
            disabled={!hasNextPage}
            onClick={() => setPage((p) => p + 1)}
          >
            Next →
          </button>
        </div>
      )}

      {/* Simplified Create/Edit Modal with Progressive Disclosure */}
      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal glass" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{editingTask ? "Edit Task" : "New Task"}</h2>
              <button className="modal-close" onClick={() => setShowModal(false)}>
                <img src="/assets/icons/close.png" className="px" alt="" />
              </button>
            </div>

            {error && <div className="auth-error">{error}</div>}

            <form onSubmit={handleSave} className="task-form">
              <div className="form-group">
                <label>Title</label>
                <input
                  type="text"
                  className="form-input glass-inset"
                  value={form.title}
                  onChange={set("title")}
                  placeholder="What needs to be done?"
                  required
                  autoFocus
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Priority</label>
                  <select
                    className="form-input glass-inset"
                    value={form.priority}
                    onChange={set("priority")}
                  >
                    {PRIORITIES.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label>Duration (min)</label>
                  <input
                    type="number"
                    className="form-input glass-inset"
                    value={form.estimated_duration_minutes}
                    onChange={set("estimated_duration_minutes")}
                    min="5"
                    max="480"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Planned Start (optional)</label>
                <input
                  type="datetime-local"
                  className="form-input glass-inset"
                  value={form.scheduled_start}
                  onChange={set("scheduled_start")}
                />
              </div>

              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => setShowAdvanced((v) => !v)}
                style={{ alignSelf: "flex-start" }}
              >
                {showAdvanced ? "▾ Hide advanced options" : "▸ Advanced options (deadline, notes, lock)"}
              </button>

              {showAdvanced && (
                <>
                  <div className="form-group">
                    <label>Deadline</label>
                    <input
                      type="datetime-local"
                      className="form-input glass-inset"
                      value={form.deadline}
                      onChange={set("deadline")}
                    />
                  </div>

                  <div className="form-group">
                    <label>Description</label>
                    <textarea
                      className="form-input form-textarea glass-inset"
                      value={form.description}
                      onChange={set("description")}
                      placeholder="Add details..."
                      rows={2}
                    />
                  </div>

                  <div className="form-row form-checks">
                    <label className="form-check">
                      <input
                        type="checkbox"
                        checked={form.is_locked}
                        onChange={set("is_locked")}
                      />
                      <span>🔒 Fixed time</span>
                      <small>Auto-plan will not move this</small>
                    </label>
                    <label className="form-check">
                      <input
                        type="checkbox"
                        checked={form.is_flexible}
                        onChange={set("is_flexible")}
                        disabled={form.is_locked}
                      />
                      <span>🔄 Flexible</span>
                      <small>Can shift if needed</small>
                    </label>
                  </div>

                  <div className="form-group">
                    <label>Notes</label>
                    <textarea
                      className="form-input form-textarea glass-inset"
                      value={form.notes}
                      onChange={set("notes")}
                      placeholder="Personal notes..."
                      rows={2}
                    />
                  </div>
                </>
              )}

              <div className="modal-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setShowModal(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary" disabled={saving}>
                  <img src="/assets/icons/check.png" className="px" alt="" />
                  {saving ? "Saving..." : editingTask ? "Update Task" : "Create Task"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showPlanModal && (
        <DayPlanModal
          date={toLocalDateString()}
          defaultBuffer={defaultBuffer}
          onClose={() => setShowPlanModal(false)}
          onApplied={(res) => {
            flash(`Scheduled ${res.summary?.planned_count || 0} task(s) for today.`);
            loadTasks();
          }}
        />
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete Task"
        message={pendingDelete ? `Delete "${pendingDelete.title}"? This cannot be undone.` : ""}
        confirmLabel="Delete"
        destructive
        onConfirm={confirmDelete}
        onCancel={() => setPendingDelete(null)}
      />
    </div>
  );
}
