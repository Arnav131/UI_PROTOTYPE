import { useState } from "react";

/**
 * ProductivityHeatmap - 90-day GitHub-style activity grid for productivity tracking.
 * @param {Array} data - Array of { date: string, count: number, intensity: number (0-4) }
 */
export default function ProductivityHeatmap({ data = [] }) {
  const [hoveredCell, setHoveredCell] = useState(null);

  if (!data || data.length === 0) {
    return (
      <div className="glass card" style={{ padding: 20, textAlign: "center", color: "var(--text-dim)" }}>
        No activity recorded in the past 90 days.
      </div>
    );
  }

  // Split 90 days into columns of 7 days (weeks)
  const columns = [];
  let currentWeek = [];

  data.forEach((day, index) => {
    currentWeek.push(day);
    if (currentWeek.length === 7 || index === data.length - 1) {
      columns.push(currentWeek);
      currentWeek = [];
    }
  });

  const getCellColor = (intensity) => {
    switch (intensity) {
      case 1:
        return "rgba(122, 199, 79, 0.35)";
      case 2:
        return "rgba(122, 199, 79, 0.6)";
      case 3:
        return "rgba(122, 199, 79, 0.85)";
      case 4:
        return "var(--green)";
      default:
        return "rgba(255, 255, 255, 0.05)";
    }
  };

  const totalCompletions = data.reduce((acc, curr) => acc + (curr.count || 0), 0);

  const formatDate = (isoString) => {
    if (!isoString) return "";
    const parts = isoString.split("-").map(Number);
    const d =
      parts.length === 3
        ? new Date(parts[0], parts[1] - 1, parts[2])
        : new Date(isoString);
    return d.toLocaleDateString([], { month: "short", day: "numeric", year: "numeric" });
  };

  return (
    <div
      className="glass card"
      style={{
        padding: "20px",
        border: "1px solid var(--glass-border)",
        position: "relative",
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "16px",
        }}
      >
        <div>
          <h3 style={{ margin: 0, fontSize: "16px", color: "var(--text)" }}>Productivity Activity</h3>
          <div style={{ fontSize: "12px", color: "var(--text-dim)", marginTop: "2px" }}>
            {totalCompletions} focus milestones & tasks completed in the last 90 days
          </div>
        </div>

        {/* Legend */}
        <div style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "11px", color: "var(--text-dim)" }}>
          <span>Less</span>
          {[0, 1, 2, 3, 4].map((lvl) => (
            <div
              key={lvl}
              style={{
                width: 11,
                height: 11,
                borderRadius: 2,
                backgroundColor: getCellColor(lvl),
                border: "1px solid rgba(255, 255, 255, 0.08)",
              }}
            />
          ))}
          <span>More</span>
        </div>
      </div>

      {/* Grid Container */}
      <div style={{ overflowX: "auto", paddingBottom: "6px" }}>
        <div style={{ display: "flex", gap: "4px", minWidth: "fit-content" }}>
          {columns.map((week, wIdx) => (
            <div key={wIdx} style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
              {week.map((day) => (
                <div
                  key={day.date}
                  onMouseEnter={() => setHoveredCell(day)}
                  onMouseLeave={() => setHoveredCell(null)}
                  style={{
                    width: "13px",
                    height: "13px",
                    borderRadius: "3px",
                    backgroundColor: getCellColor(day.intensity),
                    border: "1px solid rgba(255, 255, 255, 0.06)",
                    cursor: "pointer",
                    transition: "transform 0.15s ease",
                    transform: hoveredCell?.date === day.date ? "scale(1.3)" : "none",
                  }}
                />
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* Hover Info Tooltip */}
      <div
        style={{
          marginTop: "10px",
          minHeight: "20px",
          fontSize: "12px",
          color: "var(--text)",
          textAlign: "right",
        }}
      >
        {hoveredCell ? (
          <span>
            <strong>{formatDate(hoveredCell.date)}:</strong> {hoveredCell.count}{" "}
            {hoveredCell.count === 1 ? "focus / task milestone" : "focus & task milestones"}
          </span>
        ) : (
          <span style={{ color: "var(--text-dim)" }}>Hover over any day to see details</span>
        )}
      </div>
    </div>
  );
}
