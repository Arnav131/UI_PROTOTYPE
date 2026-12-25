import client from "./client.js";

/**
 * Fetch calculated free time slots for a specific date (YYYY-MM-DD).
 */
export async function getFreeSlots(dateStr) {
  const params = dateStr ? { date: dateStr } : {};
  const res = await client.get("/schedule/free-slots/", { params });
  return res.data;
}

/**
 * Check pairwise task conflicts for a specific date (YYYY-MM-DD).
 */
export async function getConflicts(dateStr) {
  const params = dateStr ? { date: dateStr } : {};
  const res = await client.get("/schedule/conflicts/", { params });
  return res.data;
}

/**
 * Generate a schedule proposal for an existing unscheduled or scheduled task.
 */
export async function proposeSchedule(taskId) {
  const res = await client.post("/schedule/propose/", { task_id: taskId });
  return res.data;
}

/**
 * Atomically apply proposed schedule times and reschedules to the database.
 */
export async function applyScheduleProposal(payload) {
  const res = await client.post("/schedule/apply/", payload);
  return res.data;
}

/**
 * Deterministically plan a full day of prioritized unscheduled tasks.
 * Pass { date, buffer_minutes, task_ids, max_tasks, apply: false | true }.
 */
export async function planDay(payload = {}) {
  const res = await client.post("/schedule/plan-day/", payload);
  return res.data;
}

/**
 * Directly book a task into a chosen time slot without proposal ceremony.
 */
export async function bookSlot(payload) {
  const res = await client.post("/schedule/book-slot/", payload);
  return res.data;
}

/**
 * Fetch AI-assisted reschedule options (read-only; user explicitly applies chosen option).
 */
export async function aiSuggestReschedule(taskId, dateStr) {
  const payload = { task_id: taskId };
  if (dateStr) payload.date = dateStr;
  const res = await client.post("/schedule/ai-suggest/", payload);
  return res.data;
}
