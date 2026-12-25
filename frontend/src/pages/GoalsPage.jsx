import { useState, useEffect, useCallback } from "react";
import {
  getGoals,
  createGoal,
  updateGoal,
  deleteGoal,
  completeGoal,
  linkTaskToGoal,
  unlinkTaskFromGoal,
} from "../api/goals.js";
import { getTasks, completeTask, reopenTask } from "../api/tasks.js";
import ConfirmDialog from "../components/ConfirmDialog.jsx";

const STATUS_FILTERS = ["ALL", "ACTIVE", "COMPLETED", "PAUSED"];

export default function GoalsPage() {
  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeFilter, setActiveFilter] = useState("ALL");
  const [expandedGoalId, setExpandedGoalId] = useState(null);

  // Modal State
  const [modalOpen, setModalOpen] = useState(false);
  const [editingGoal, setEditingGoal] = useState(null);
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    status: "ACTIVE",
    target_date: "",
  });

  // Task Linking State
  const [availableTasks, setAvailableTasks] = useState([]);
  const [selectedTaskToLink, setSelectedTaskToLink] = useState("");
  const [linkingGoalId, setLinkingGoalId] = useState(null);
  const [pendingDeleteGoal, setPendingDeleteGoal] = useState(null);

  useEffect(() => {
    if (!modalOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") setModalOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [modalOpen]);

  const loadGoals = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = activeFilter === "ALL" ? {} : { status: activeFilter };
      const data = await getGoals(params);
      setGoals(data.results || data || []);
    } catch (err) {
      console.error("Error loading goals:", err);
      setError("Failed to load goals. Please verify your connection.");
    } finally {
      setLoading(false);
    }
  }, [activeFilter]);

  useEffect(() => {
    loadGoals();
  }, [loadGoals]);

  // Load unassigned/active tasks for the link dropdown
  const loadAvailableTasks = async () => {
    try {
      const data = await getTasks({ status: "TODO" });
      const tasks = data.results || data || [];
      setAvailableTasks(tasks);
    } catch (err) {
      console.error("Error loading tasks for linking:", err);
    }
  };

  const handleOpenCreateModal = () => {
    setEditingGoal(null);
    setFormData({
      title: "",
      description: "",
      status: "ACTIVE",
      target_date: "",
    });
    setModalOpen(true);
  };

  const handleOpenEditModal = (goal) => {
    setEditingGoal(goal);
    setFormData({
      title: goal.title || "",
      description: goal.description || "",
      status: goal.status || "ACTIVE",
      target_date: goal.target_date || "",
    });
    setModalOpen(true);
  };

  const handleSubmitModal = async (e) => {
    e.preventDefault();
    if (!formData.title.trim()) return;

    try {
      const payload = {
        title: formData.title.trim(),
        description: formData.description.trim(),
        status: formData.status,
        target_date: formData.target_date || null,
      };

      if (editingGoal) {
        await updateGoal(editingGoal.id, payload);
      } else {
        await createGoal(payload);
      }
      setModalOpen(false);
      loadGoals();
    } catch (err) {
      console.error("Error saving goal:", err);
      setError("Failed to save goal. Please check your inputs.");
    }
  };

  const handleDeleteGoal = (id, title) => {
    setPendingDeleteGoal({ id, title });
  };

  const confirmDeleteGoal = async () => {
    const target = pendingDeleteGoal;
    setPendingDeleteGoal(null);
    if (!target) return;
    try {
      await deleteGoal(target.id);
      setGoals((prev) => prev.filter((g) => g.id !== target.id));
    } catch (err) {
      console.error("Error deleting goal:", err);
      setError("Failed to delete goal.");
    }
  };

  const handleCompleteGoal = async (id) => {
    try {
      const updated = await completeGoal(id);
      setGoals((prev) => prev.map((g) => (g.id === id ? updated : g)));
    } catch (err) {
      console.error("Error completing goal:", err);
    }
  };

  const handleToggleTaskStatus = async (goalId, task) => {
    try {
      if (task.status === "COMPLETED") {
        await reopenTask(task.id);
      } else {
        await completeTask(task.id);
      }
      // Reload goals to update auto-calculated progress percentage
      loadGoals();
    } catch (err) {
      console.error("Error toggling task status:", err);
    }
  };

  const handleStartLinkTask = (goalId) => {
    setLinkingGoalId(goalId);
    setSelectedTaskToLink("");
    loadAvailableTasks();
  };

  const handleConfirmLinkTask = async (goalId) => {
    if (!selectedTaskToLink) return;
    try {
      const updatedGoal = await linkTaskToGoal(goalId, selectedTaskToLink);
      setGoals((prev) => prev.map((g) => (g.id === goalId ? updatedGoal : g)));
      setLinkingGoalId(null);
      setSelectedTaskToLink("");
    } catch (err) {
      console.error("Error linking task:", err);
      setError("Failed to link task.");
    }
  };

  const handleUnlinkTask = async (goalId, taskId) => {
    try {
      const updatedGoal = await unlinkTaskFromGoal(goalId, taskId);
      setGoals((prev) => prev.map((g) => (g.id === goalId ? updatedGoal : g)));
    } catch (err) {
      console.error("Error unlinking task:", err);
    }
  };

  const formatDaysRemaining = (targetDateStr) => {
    if (!targetDateStr) return null;
    const target = new Date(targetDateStr);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    target.setHours(0, 0, 0, 0);
    const diffTime = target - today;
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    if (diffDays < 0) return { label: `Overdue by ${Math.abs(diffDays)}d`, isOverdue: true };
    if (diffDays === 0) return { label: "Due Today", isDueSoon: true };
    if (diffDays === 1) return { label: "Due Tomorrow", isDueSoon: true };
    return { label: `${diffDays} days remaining`, isNormal: true };
  };

  return (
    <div className="page-container" style={{ maxWidth: 1100, margin: "0 auto" }}>
      {/* Page Header */}
      <div
        className="glass card"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "24px",
          padding: "20px 24px",
        }}
      >
        <div>
          <h2 style={{ margin: "0 0 6px 0", fontSize: "22px", color: "var(--text)" }}>Strategic Goals</h2>
          <p style={{ margin: 0, fontSize: "14px", color: "var(--text-dim)" }}>
            Organize high-level objectives, link key tasks, and track real-time completion progress.
          </p>
        </div>

        <button
          onClick={handleOpenCreateModal}
          className="btn btn-primary"
          style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "14px" }}
        >
          <span>✨</span> New Goal
        </button>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: "flex", gap: "10px", marginBottom: "20px" }}>
        {STATUS_FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setActiveFilter(f)}
            className={`btn btn-sm ${activeFilter === f ? "btn-primary" : "btn-secondary"}`}
            style={{
              padding: "6px 14px",
              borderRadius: "var(--radius-sm)",
              fontSize: "13px",
              textTransform: "capitalize",
            }}
          >
            {f.toLowerCase()}
          </button>
        ))}
      </div>

      {/* Error Message */}
      {error && (
        <div className="card" style={{ background: "rgba(255, 107, 107, 0.15)", border: "1px solid var(--red)", color: "var(--red)", marginBottom: 16 }}>
          ⚠️ {error}
        </div>
      )}

      {/* Goals List */}
      {loading ? (
        <div style={{ textAlign: "center", padding: "40px 0", color: "var(--text-dim)" }}>
          Loading your goals...
        </div>
      ) : goals.length === 0 ? (
        <div className="glass card" style={{ textAlign: "center", padding: "50px 20px" }}>
          <div style={{ fontSize: "40px", marginBottom: "12px" }}>🎯</div>
          <h3 style={{ margin: "0 0 8px 0", color: "var(--text)" }}>No goals found</h3>
          <p style={{ color: "var(--text-dim)", fontSize: "14px", marginBottom: "20px" }}>
            Set a goal to group tasks, monitor milestone progress, and stay focused.
          </p>
          <button onClick={handleOpenCreateModal} className="btn btn-primary">
            Create Your First Goal
          </button>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
          {goals.map((goal) => {
            const isExpanded = expandedGoalId === goal.id;
            const daysInfo = formatDaysRemaining(goal.target_date);
            const isCompleted = goal.status === "COMPLETED";

            return (
              <div
                key={goal.id}
                className="glass card"
                style={{
                  padding: "20px 24px",
                  border: isCompleted ? "1px solid rgba(122, 199, 79, 0.4)" : "1px solid var(--glass-border)",
                  background: isCompleted ? "rgba(122, 199, 79, 0.05)" : "var(--glass)",
                  transition: "all 0.2s ease",
                }}
              >
                {/* Goal Top Row */}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "12px" }}>
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "4px" }}>
                      <h3 style={{ margin: 0, fontSize: "18px", color: "var(--text)" }}>{goal.title}</h3>
                      <span
                        style={{
                          fontSize: "11px",
                          padding: "2px 8px",
                          borderRadius: "6px",
                          fontWeight: 600,
                          backgroundColor:
                            goal.status === "COMPLETED"
                              ? "rgba(122, 199, 79, 0.2)"
                              : goal.status === "PAUSED"
                              ? "rgba(255, 209, 102, 0.2)"
                              : "rgba(255, 140, 66, 0.2)",
                          color:
                            goal.status === "COMPLETED"
                              ? "var(--green)"
                              : goal.status === "PAUSED"
                              ? "var(--yellow)"
                              : "var(--accent)",
                          border: `1px solid ${
                            goal.status === "COMPLETED"
                              ? "var(--green)"
                              : goal.status === "PAUSED"
                              ? "var(--yellow)"
                              : "var(--accent)"
                          }`,
                        }}
                      >
                        {goal.status}
                      </span>
                    </div>

                    {goal.description && (
                      <p style={{ margin: 0, fontSize: "14px", color: "var(--text-dim)", lineHeight: 1.4 }}>
                        {goal.description}
                      </p>
                    )}
                  </div>

                  {/* Actions Dropdown / Buttons */}
                  <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                    {!isCompleted && (
                      <button
                        onClick={() => handleCompleteGoal(goal.id)}
                        className="btn btn-secondary btn-sm"
                        title="Mark goal as complete"
                        style={{ fontSize: "12px", color: "var(--green)" }}
                      >
                        ✓ Complete
                      </button>
                    )}
                    <button
                      onClick={() => handleOpenEditModal(goal)}
                      className="btn btn-secondary btn-sm"
                      title="Edit Goal"
                      style={{ fontSize: "12px" }}
                    >
                      Edit
                    </button>
                    <button
                      onClick={() => handleDeleteGoal(goal.id, goal.title)}
                      className="btn btn-secondary btn-sm"
                      title="Delete Goal"
                      style={{ fontSize: "12px", color: "var(--red)" }}
                    >
                      Delete
                    </button>
                  </div>
                </div>

                {/* Progress Bar & Target Date */}
                <div style={{ marginBottom: "16px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px", marginBottom: "6px" }}>
                    <span style={{ color: "var(--text-dim)" }}>
                      Progress: {goal.completed_task_count || 0} of {goal.task_count || 0} tasks completed
                    </span>
                    <span style={{ color: "var(--text)", fontWeight: 600 }}>{goal.progress_percent}%</span>
                  </div>

                  <div
                    style={{
                      height: "8px",
                      width: "100%",
                      backgroundColor: "rgba(255, 255, 255, 0.08)",
                      borderRadius: "4px",
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        height: "100%",
                        width: `${goal.progress_percent}%`,
                        backgroundColor: goal.progress_percent === 100 ? "var(--green)" : "var(--accent)",
                        transition: "width 0.4s ease",
                      }}
                    />
                  </div>

                  {daysInfo && (
                    <div style={{ marginTop: "6px", fontSize: "12px", color: daysInfo.isOverdue ? "var(--red)" : "var(--text-dim)" }}>
                      Target: {goal.target_date} ({daysInfo.label})
                    </div>
                  )}
                </div>

                {/* Toggle Tasks Accordion */}
                <div style={{ borderTop: "1px solid var(--glass-border)", paddingTop: "12px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <button
                      onClick={() => setExpandedGoalId(isExpanded ? null : goal.id)}
                      style={{
                        background: "none",
                        border: "none",
                        color: "var(--text)",
                        fontSize: "13px",
                        cursor: "pointer",
                        display: "flex",
                        alignItems: "center",
                        gap: "6px",
                        padding: 0,
                      }}
                    >
                      <span>{isExpanded ? "▼ Hide Tasks" : "▶ View Linked Tasks"}</span>
                      <span style={{ color: "var(--text-dim)" }}>({goal.tasks?.length || 0})</span>
                    </button>

                    <button
                      onClick={() => handleStartLinkTask(goal.id)}
                      className="btn btn-secondary btn-sm"
                      style={{ fontSize: "12px", padding: "4px 10px" }}
                    >
                      + Link Task
                    </button>
                  </div>

                  {/* Inline Task Linking Dropdown */}
                  {linkingGoalId === goal.id && (
                    <div
                      style={{
                        marginTop: "12px",
                        padding: "12px",
                        borderRadius: "var(--radius-sm)",
                        background: "rgba(0, 0, 0, 0.25)",
                        display: "flex",
                        gap: "8px",
                        alignItems: "center",
                      }}
                    >
                      <select
                        value={selectedTaskToLink}
                        onChange={(e) => setSelectedTaskToLink(e.target.value)}
                        className="input"
                        style={{ flex: 1, padding: "8px 12px", fontSize: "13px" }}
                      >
                        <option value="">Select a task to associate with this goal...</option>
                        {availableTasks.map((t) => (
                          <option key={t.id} value={t.id}>
                            [{t.priority}] {t.title}
                          </option>
                        ))}
                      </select>
                      <button
                        onClick={() => handleConfirmLinkTask(goal.id)}
                        disabled={!selectedTaskToLink}
                        className="btn btn-primary btn-sm"
                        style={{ fontSize: "12px" }}
                      >
                        Attach
                      </button>
                      <button
                        onClick={() => setLinkingGoalId(null)}
                        className="btn btn-secondary btn-sm"
                        style={{ fontSize: "12px" }}
                      >
                        Cancel
                      </button>
                    </div>
                  )}

                  {/* Expanded Task Checklist */}
                  {isExpanded && (
                    <div style={{ marginTop: "12px", display: "flex", flexDirection: "column", gap: "8px" }}>
                      {!goal.tasks || goal.tasks.length === 0 ? (
                        <div style={{ fontSize: "13px", color: "var(--text-dim)", padding: "8px 0" }}>
                          No tasks linked to this goal yet. Click "+ Link Task" to associate one.
                        </div>
                      ) : (
                        goal.tasks.map((task) => {
                          const isTaskDone = task.status === "COMPLETED";

                          return (
                            <div
                              key={task.id}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "space-between",
                                padding: "8px 12px",
                                borderRadius: "8px",
                                background: "rgba(255, 255, 255, 0.03)",
                                border: "1px solid rgba(255, 255, 255, 0.05)",
                              }}
                            >
                              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                                <input
                                  type="checkbox"
                                  checked={isTaskDone}
                                  onChange={() => handleToggleTaskStatus(goal.id, task)}
                                  style={{ cursor: "pointer", width: "16px", height: "16px" }}
                                />
                                <span
                                  style={{
                                    fontSize: "14px",
                                    color: isTaskDone ? "var(--text-dim)" : "var(--text)",
                                    textDecoration: isTaskDone ? "line-through" : "none",
                                  }}
                                >
                                  {task.title}
                                </span>
                                <span
                                  style={{
                                    fontSize: "10px",
                                    padding: "2px 6px",
                                    borderRadius: "4px",
                                    background: "rgba(255, 255, 255, 0.08)",
                                    color: "var(--text-dim)",
                                  }}
                                >
                                  {task.priority}
                                </span>
                                {task.duration_minutes && (
                                  <span style={{ fontSize: "11px", color: "var(--text-dim)" }}>
                                    ⏱ {task.duration_minutes}m
                                  </span>
                                )}
                              </div>

                              <button
                                onClick={() => handleUnlinkTask(goal.id, task.id)}
                                title="Unlink task from this goal"
                                style={{
                                  background: "none",
                                  border: "none",
                                  color: "var(--text-dim)",
                                  cursor: "pointer",
                                  fontSize: "12px",
                                }}
                              >
                                ✕
                              </button>
                            </div>
                          );
                        })
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Goal Create/Edit Modal */}
      {modalOpen && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0, 0, 0, 0.7)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 100,
            padding: "20px",
          }}
        >
          <div
            className="glass card"
            style={{
              width: "100%",
              maxWidth: "500px",
              padding: "24px",
              border: "1px solid var(--glass-border)",
            }}
          >
            <h3 style={{ margin: "0 0 16px 0", fontSize: "18px", color: "var(--text)" }}>
              {editingGoal ? "Edit Goal" : "Create New Goal"}
            </h3>

            <form onSubmit={handleSubmitModal}>
              <div style={{ marginBottom: "14px" }}>
                <label style={{ display: "block", fontSize: "13px", color: "var(--text-dim)", marginBottom: "4px" }}>
                  Goal Title *
                </label>
                <input
                  type="text"
                  required
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  placeholder="e.g. Master Backend System Design"
                  className="input"
                  style={{ width: "100%", padding: "10px 12px", fontSize: "14px" }}
                />
              </div>

              <div style={{ marginBottom: "14px" }}>
                <label style={{ display: "block", fontSize: "13px", color: "var(--text-dim)", marginBottom: "4px" }}>
                  Description
                </label>
                <textarea
                  rows={3}
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Key milestones, objectives, or success metrics..."
                  className="input"
                  style={{ width: "100%", padding: "10px 12px", fontSize: "14px" }}
                />
              </div>

              <div style={{ display: "flex", gap: "12px", marginBottom: "20px" }}>
                <div style={{ flex: 1 }}>
                  <label style={{ display: "block", fontSize: "13px", color: "var(--text-dim)", marginBottom: "4px" }}>
                    Status
                  </label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({ ...formData, status: e.target.value })}
                    className="input"
                    style={{ width: "100%", padding: "10px 12px", fontSize: "14px" }}
                  >
                    <option value="ACTIVE">Active</option>
                    <option value="COMPLETED">Completed</option>
                    <option value="PAUSED">Paused</option>
                  </select>
                </div>

                <div style={{ flex: 1 }}>
                  <label style={{ display: "block", fontSize: "13px", color: "var(--text-dim)", marginBottom: "4px" }}>
                    Target Date
                  </label>
                  <input
                    type="date"
                    value={formData.target_date}
                    onChange={(e) => setFormData({ ...formData, target_date: e.target.value })}
                    className="input"
                    style={{ width: "100%", padding: "10px 12px", fontSize: "14px" }}
                  />
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px" }}>
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="btn btn-secondary"
                  style={{ fontSize: "14px" }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!formData.title.trim()}
                  className="btn btn-primary"
                  style={{ fontSize: "14px" }}
                >
                  {editingGoal ? "Save Changes" : "Create Goal"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingDeleteGoal)}
        title="Delete Goal"
        message={
          pendingDeleteGoal
            ? `Delete goal "${pendingDeleteGoal.title}"? Linked tasks will remain in your task list.`
            : ""
        }
        confirmLabel="Delete"
        destructive
        onConfirm={confirmDeleteGoal}
        onCancel={() => setPendingDeleteGoal(null)}
      />
    </div>
  );
}
