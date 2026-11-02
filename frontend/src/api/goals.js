import client from "./client.js";

/**
 * Fetch all goals for the authenticated user with optional status filter.
 * @param {Object} params - { status?: 'ACTIVE' | 'COMPLETED' | 'PAUSED' }
 */
export async function getGoals(params = {}) {
  const res = await client.get("/goals/", { params });
  return res.data;
}

/**
 * Fetch a single goal by its ID with all associated tasks.
 * @param {string} id - Goal UUID
 */
export async function getGoal(id) {
  const res = await client.get(`/goals/${id}/`);
  return res.data;
}

/**
 * Create a new goal.
 * @param {Object} data - { title, description?, status?, target_date? }
 */
export async function createGoal(data) {
  const res = await client.post("/goals/", data);
  return res.data;
}

/**
 * Update an existing goal.
 * @param {string} id - Goal UUID
 * @param {Object} data - fields to update
 */
export async function updateGoal(id, data) {
  const res = await client.patch(`/goals/${id}/`, data);
  return res.data;
}

/**
 * Delete a goal.
 * @param {string} id - Goal UUID
 */
export async function deleteGoal(id) {
  const res = await client.delete(`/goals/${id}/`);
  return res.data;
}

/**
 * Link an existing task to this goal.
 * @param {string} goalId - Goal UUID
 * @param {string} taskId - Task UUID
 */
export async function linkTaskToGoal(goalId, taskId) {
  const res = await client.post(`/goals/${goalId}/link_task/`, { task_id: taskId });
  return res.data;
}

/**
 * Unlink a task from this goal.
 * @param {string} goalId - Goal UUID
 * @param {string} taskId - Task UUID
 */
export async function unlinkTaskFromGoal(goalId, taskId) {
  const res = await client.post(`/goals/${goalId}/unlink_task/`, { task_id: taskId });
  return res.data;
}

/**
 * Mark a goal as completed.
 * @param {string} goalId - Goal UUID
 */
export async function completeGoal(goalId) {
  const res = await client.post(`/goals/${goalId}/complete/`);
  return res.data;
}

/**
 * Fetch tasks associated with a goal.
 * @param {string} goalId - Goal UUID
 */
export async function getGoalTasks(goalId) {
  const res = await client.get(`/goals/${goalId}/tasks/`);
  return res.data;
}
