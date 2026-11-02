/**
 * Local storage session persistence for focus/Pomodoro tools.
 */

export async function getSessions() {
  try {
    const raw = localStorage.getItem("productivity_focus_sessions");
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export async function addSession(session) {
  const current = await getSessions();
  const newSession = {
    ...session,
    id: Date.now().toString(),
    timestamp: new Date().toISOString(),
  };
  const updated = [newSession, ...current].slice(0, 50);
  try {
    localStorage.setItem("productivity_focus_sessions", JSON.stringify(updated));
  } catch (e) {
    console.warn("Could not save session to localStorage", e);
  }
  return newSession;
}

export async function deleteSession(id) {
  const current = await getSessions();
  const updated = current.filter((s) => s.id !== id);
  try {
    localStorage.setItem("productivity_focus_sessions", JSON.stringify(updated));
  } catch (e) {
    console.warn("Could not delete session from localStorage", e);
  }
  return { success: true };
}
