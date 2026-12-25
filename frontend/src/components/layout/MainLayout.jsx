/**
 * MainLayout — sidebar navigation + main content area.
 * Uses the existing glassmorphism design system.
 *
 * Phase 2B: Includes ReminderProvider (single global polling loop)
 * and NotificationToast for in-app reminder delivery.
 */

import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import { ReminderProvider } from "../../context/ReminderContext.jsx";
import LiveClock from "../tools/LiveClock.jsx";
import YearCountdown from "../tools/YearCountdown.jsx";
import NotificationToast from "../NotificationToast.jsx";

const PRIMARY_NAV_ITEMS = [
  { to: "/", icon: "fire", label: "Dashboard" },
  { to: "/tasks", icon: "todo", label: "Tasks" },
  { to: "/schedule", icon: "coffee", label: "Schedule" },
  { to: "/goals", icon: "folder", label: "Goals" },
];

const SECONDARY_NAV_ITEMS = [
  { to: "/tools", icon: "play", label: "Tools" },
  { to: "/assistant", icon: "star", label: "Assistant", hint: "Optional" },
  { to: "/settings", icon: "gear", label: "Settings" },
];

export default function MainLayout() {
  const { user, logoutUser } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logoutUser();
    navigate("/login");
  };

  return (
    <ReminderProvider>
      <div className="app-layout">
        {/* Sidebar */}
        <aside className="sidebar glass">
          <div className="sidebar-brand">
            <img src="/assets/icons/tomato.png" className="px px-lg" alt="" />
            <span className="sidebar-title">Productivy</span>
          </div>

          <nav className="sidebar-nav">
            {PRIMARY_NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `sidebar-link${isActive ? " active" : ""}`
                }
              >
                <img
                  src={`/assets/icons/${item.icon}.png`}
                  className="px"
                  alt=""
                />
                <span>{item.label}</span>
              </NavLink>
            ))}

            <div
              style={{
                borderTop: "1px solid rgba(255,255,255,0.08)",
                margin: "0.75rem 0 0.35rem",
                paddingTop: "0.5rem",
              }}
            >
              {SECONDARY_NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `sidebar-link${isActive ? " active" : ""}`
                  }
                  title={item.hint ? `${item.label} (${item.hint})` : item.label}
                >
                  <img
                    src={`/assets/icons/${item.icon}.png`}
                    className="px"
                    alt=""
                  />
                  <span>{item.label}</span>
                  {item.hint && (
                    <span
                      style={{
                        marginLeft: "auto",
                        fontSize: "0.65rem",
                        opacity: 0.55,
                        textTransform: "uppercase",
                        letterSpacing: "0.04em",
                      }}
                    >
                      {item.hint}
                    </span>
                  )}
                </NavLink>
              ))}
            </div>
          </nav>

          <div className="sidebar-footer">
            <div className="sidebar-user">
              <div className="sidebar-avatar">
                {user?.first_name?.[0] || user?.username?.[0] || "U"}
              </div>
              <span className="sidebar-username">
                {user?.first_name || user?.username}
              </span>
            </div>
            <button
              className="sidebar-logout"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              <img src="/assets/icons/close.png" className="px" alt="" />
            </button>
          </div>
        </aside>

        {/* Main content */}
        <div className="main-content">
          <header className="main-topbar">
            <YearCountdown compact />
            <LiveClock />
          </header>
          <main className="main-body">
            <Outlet />
          </main>
        </div>

        {/* Global notification toasts — positioned fixed */}
        <NotificationToast />
      </div>
    </ReminderProvider>
  );
}

