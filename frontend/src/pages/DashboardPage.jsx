/**
 * DashboardPage — greeting, server-side productivity analytics,
 * daily streak tracker, activity heatmap, upcoming tasks, and goals preview.
 */

import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { getTasks, getAnalyticsSummary, completeTask } from "../api/tasks.js";
import ProductivityHeatmap from "../components/analytics/ProductivityHeatmap.jsx";

function getGreeting() {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [completingId, setCompletingId] = useState(null);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      const [tasksRes, analyticsRes] = await Promise.allSettled([
        getTasks({ ordering: "smart" }),
        getAnalyticsSummary(),
      ]);

      if (tasksRes.status === "fulfilled") {
        setTasks(tasksRes.value.results || tasksRes.value || []);
      }
      if (analyticsRes.status === "fulfilled") {
        setAnalytics(analyticsRes.value);
      }
    } catch (err) {
      console.error("Error loading dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteTask = async (task) => {
    if (completingId) return;
    setCompletingId(task.id);
    try {
      await completeTask(task.id);
      await loadDashboardData();
    } catch (err) {
      console.error("Failed to complete task:", err);
    } finally {
      setCompletingId(null);
    }
  };

  const activeTasks = tasks.filter(
    (t) => t.status === "TODO" || t.status === "IN_PROGRESS"
  );

  const upcomingScheduled = activeTasks
    .filter((t) => t.scheduled_start)
    .sort((a, b) => a.scheduled_start.localeCompare(b.scheduled_start))
    .slice(0, 5);

  const formatTime = (isoStr) => {
    if (!isoStr) return "";
    const d = new Date(isoStr);
    return d.toLocaleTimeString([], {
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    });
  };

  const priorityColor = (p) => {
    switch (p) {
      case "CRITICAL":
        return "#ff6b6b";
      case "HIGH":
        return "#ff8c42";
      case "MEDIUM":
        return "#ffd166";
      case "LOW":
        return "#7ac74f";
      default:
        return "var(--text-dim)";
    }
  };

  const name = user?.first_name || user?.username || "Boss";
  const progressPercent = analytics?.today_stats?.completion_rate ?? 0;
  const completedToday = analytics?.today_stats?.completed_today ?? 0;
  const scheduledToday = analytics?.today_stats?.scheduled_today ?? 0;
  const currentStreak = analytics?.streak_stats?.current_streak_days ?? 0;
  const bestStreak = analytics?.streak_stats?.best_streak_days ?? 0;
  const focusHours = analytics?.focus_stats?.focus_hours ?? 0;
  const activeGoalsCount = analytics?.goal_summary?.active ?? 0;

  return (
    <div className="dashboard">
      {/* Greeting Banner */}
      <div className="greeting-banner glass">
        <div className="greeting-text">
          <h1 className="greeting-title">
            {getGreeting()}, {name} 👋
          </h1>
          <p className="greeting-sub">
            {activeTasks.length > 0
              ? `You have ${activeTasks.length} active task${
                  activeTasks.length > 1 ? "s" : ""
                }. Let's get things done!`
              : "No active tasks. Enjoy your focus or plan ahead!"}
          </p>
        </div>
      </div>

      {/* Metric Cards Row */}
      <div className="dashboard-grid">
        {/* Today's Progress */}
        <div className="glass card dash-card">
          <div className="card-title">
            <img src="/assets/icons/fire.png" className="px" alt="" />
            <span>Today's Progress</span>
          </div>
          <div className="progress-ring-wrap">
            <svg width="120" height="120" viewBox="0 0 120 120">
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="rgba(255,255,255,0.08)"
                strokeWidth="10"
              />
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="var(--accent)"
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={314}
                strokeDashoffset={314 * (1 - progressPercent / 100)}
                transform="rotate(-90 60 60)"
                style={{ transition: "stroke-dashoffset 0.5s ease" }}
              />
            </svg>
            <div className="progress-ring-text">
              <span className="progress-pct">{progressPercent}%</span>
              <span className="progress-label">done</span>
            </div>
          </div>
          <div className="progress-stats">
            <span>
              {completedToday} of {Math.max(scheduledToday, completedToday)} tasks completed
            </span>
          </div>
        </div>

        {/* Daily Streak Card */}
        <div className="glass card dash-card">
          <div className="card-title">
            <span style={{ fontSize: 20 }}>🔥</span>
            <span>Completion Streak</span>
          </div>
          <div style={{ textAlign: "center", padding: "16px 0" }}>
            <div style={{ fontSize: "42px", fontWeight: "bold", color: "var(--accent)" }}>
              {currentStreak}
            </div>
            <div style={{ fontSize: "14px", color: "var(--text)", marginTop: 4 }}>
              {currentStreak === 1 ? "Day Streak" : "Days Streak"}
            </div>
            <div style={{ fontSize: "12px", color: "var(--text-dim)", marginTop: 6 }}>
              All-time record: <strong>{bestStreak} days</strong>
            </div>
          </div>
        </div>

        {/* Focus Hours Card */}
        <div className="glass card dash-card">
          <div className="card-title">
            <img src="/assets/icons/coffee.png" className="px" alt="" />
            <span>Focus Time</span>
          </div>
          <div style={{ textAlign: "center", padding: "16px 0" }}>
            <div style={{ fontSize: "42px", fontWeight: "bold", color: "var(--green)" }}>
              {focusHours}
            </div>
            <div style={{ fontSize: "14px", color: "var(--text)", marginTop: 4 }}>
              Total Focus Hours
            </div>
            <div style={{ fontSize: "12px", color: "var(--text-dim)", marginTop: 6 }}>
              From completed tasks
            </div>
          </div>
        </div>

        {/* Strategic Goals Card */}
        <div className="glass card dash-card">
          <div className="card-title">
            <img src="/assets/icons/folder.png" className="px" alt="" />
            <span>Strategic Goals</span>
            <Link to="/goals" className="card-link">View →</Link>
          </div>
          <div style={{ textAlign: "center", padding: "16px 0" }}>
            <div style={{ fontSize: "42px", fontWeight: "bold", color: "var(--yellow)" }}>
              {activeGoalsCount}
            </div>
            <div style={{ fontSize: "14px", color: "var(--text)", marginTop: 4 }}>
              Active Goals Tracked
            </div>
            <div style={{ marginTop: 12 }}>
              <Link to="/goals" className="btn btn-secondary btn-sm" style={{ fontSize: 12 }}>
                Manage Goals
              </Link>
            </div>
          </div>
        </div>

        {/* 90-Day Contribution Heatmap (Full Width) */}
        <div style={{ gridColumn: "1 / -1", marginTop: "10px" }}>
          <ProductivityHeatmap data={analytics?.heatmap_90d || []} />
        </div>

        {/* Upcoming Tasks */}
        <div className="glass card dash-card">
          <div className="card-title">
            <img src="/assets/icons/bolt.png" className="px" alt="" />
            <span>Upcoming Schedule</span>
            <Link to="/schedule" className="card-link">Timeline →</Link>
          </div>
          {loading ? (
            <div className="dash-loading">Loading...</div>
          ) : upcomingScheduled.length === 0 ? (
            <div className="dash-empty">No scheduled tasks upcoming</div>
          ) : (
            <div className="upcoming-list">
              {upcomingScheduled.map((task) => (
                <div key={task.id} className="upcoming-item">
                  <div className="upcoming-time">{formatTime(task.scheduled_start)}</div>
                  <div className="upcoming-info">
                    <span className="upcoming-title">{task.title}</span>
                    <div className="upcoming-meta">
                      <span
                        className="priority-dot"
                        style={{ background: priorityColor(task.priority) }}
                      />
                      <span>{task.priority}</span>
                      {task.is_locked && (
                        <span className="locked-badge">🔒 Locked</span>
                      )}
                      {task.duration_minutes && (
                        <span>{task.duration_minutes}min</span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Active Tasks List */}
        <div className="glass card dash-card">
          <div className="card-title">
            <img src="/assets/icons/todo.png" className="px" alt="" />
            <span>Active Tasks</span>
            <Link to="/tasks" className="card-link">View all →</Link>
          </div>
          {loading ? (
            <div className="dash-loading">Loading...</div>
          ) : activeTasks.length === 0 ? (
            <div className="dash-empty">
              No active tasks.{" "}
              <Link to="/tasks" className="auth-link">
                Create one
              </Link>
            </div>
          ) : (
            <div className="quick-task-list">
              {activeTasks.slice(0, 6).map((task) => (
                <div key={task.id} className="quick-task-item">
                  <button
                    type="button"
                    className="quick-task-check"
                    onClick={() => handleCompleteTask(task)}
                    disabled={completingId === task.id}
                    aria-label={`Mark "${task.title}" done`}
                    title="Mark as done"
                    style={{
                      borderColor: priorityColor(task.priority),
                      background: "transparent",
                      cursor: "pointer",
                      padding: 0,
                    }}
                  >
                    {completingId === task.id ? "…" : task.status === "COMPLETED" ? "✓" : ""}
                  </button>
                  <span className="quick-task-title">{task.title}</span>
                  {task.deadline && (
                    <span className="quick-task-deadline">
                      {new Date(task.deadline).toLocaleDateString()}
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
