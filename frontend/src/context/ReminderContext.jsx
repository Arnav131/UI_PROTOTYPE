/**
 * ReminderContext — single global polling loop for due reminders.
 *
 * Production hardening:
 * - Pauses network polling while the browser tab is hidden
 * - Immediately checks once when the user returns to the tab
 * - Exponential backoff on consecutive API errors (15s -> 30s -> 60s -> 120s)
 */

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef,
  useCallback,
} from "react";
import { getDueReminders } from "../api/reminders.js";
import { processReminder } from "../services/notificationService.js";

const ReminderContext = createContext(null);

const BASE_POLL_INTERVAL_MS = 15_000;
const MAX_BACKOFF_MS = 120_000;
export const TOAST_DURATION_MS = 8_000;

export function ReminderProvider({ children }) {
  const [notifications, setNotifications] = useState([]);
  const [debugInfo, setDebugInfo] = useState({
    active: false,
    lastCheck: null,
    dueCount: 0,
    error: null,
  });

  const timerRef = useRef(null);
  const mountedRef = useRef(false);
  const failureCountRef = useRef(0);

  const dismissNotification = useCallback((id) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  }, []);

  const dismissAll = useCallback(() => {
    setNotifications([]);
  }, []);

  const checkReminders = useCallback(async () => {
    try {
      const data = await getDueReminders();
      failureCountRef.current = 0;
      const reminders = data.reminders || [];

      setDebugInfo((prev) => ({
        ...prev,
        lastCheck: new Date().toLocaleTimeString(),
        dueCount: reminders.length,
        error: null,
      }));

      if (reminders.length === 0) return;

      const newNotifications = reminders.map(processReminder);
      setNotifications((prev) => {
        const existingIds = new Set(prev.map((n) => n.id));
        const unique = newNotifications.filter((n) => !existingIds.has(n.id));
        return [...prev, ...unique];
      });
    } catch (err) {
      failureCountRef.current = Math.min(failureCountRef.current + 1, 4);
      setDebugInfo((prev) => ({
        ...prev,
        lastCheck: new Date().toLocaleTimeString(),
        error: err.message || "API error",
      }));
      if (import.meta.env.DEV) {
        console.warn("[ReminderService] API check failed:", err.message);
      }
    }
  }, []);

  useEffect(() => {
    if (mountedRef.current) return;
    mountedRef.current = true;

    const clearScheduled = () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };

    const scheduleNext = () => {
      clearScheduled();
      const delay = Math.min(
        MAX_BACKOFF_MS,
        BASE_POLL_INTERVAL_MS * Math.pow(2, failureCountRef.current)
      );
      timerRef.current = setTimeout(async () => {
        if (!mountedRef.current) return;
        if (document.visibilityState !== "hidden") {
          await checkReminders();
        }
        if (mountedRef.current) {
          scheduleNext();
        }
      }, delay);
    };

    const handleVisibilityChange = () => {
      if (document.visibilityState === "visible" && mountedRef.current) {
        checkReminders().finally(() => {
          if (mountedRef.current) scheduleNext();
        });
      }
    };

    checkReminders().finally(() => {
      if (mountedRef.current) scheduleNext();
    });
    document.addEventListener("visibilitychange", handleVisibilityChange);
    setDebugInfo((prev) => ({ ...prev, active: true }));

    return () => {
      mountedRef.current = false;
      clearScheduled();
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      setDebugInfo((prev) => ({ ...prev, active: false }));
    };
  }, [checkReminders]);

  useEffect(() => {
    if (notifications.length === 0) return;

    const timers = notifications.map((n) => {
      const age = Date.now() - n.timestamp;
      const remaining = Math.max(0, TOAST_DURATION_MS - age);
      return setTimeout(() => dismissNotification(n.id), remaining);
    });

    return () => timers.forEach(clearTimeout);
  }, [notifications, dismissNotification]);

  return (
    <ReminderContext.Provider
      value={{
        notifications,
        dismissNotification,
        dismissAll,
        debugInfo,
      }}
    >
      {children}
    </ReminderContext.Provider>
  );
}

export function useReminders() {
  const ctx = useContext(ReminderContext);
  if (!ctx) {
    throw new Error("useReminders must be used within ReminderProvider");
  }
  return ctx;
}
