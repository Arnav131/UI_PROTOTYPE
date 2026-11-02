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
