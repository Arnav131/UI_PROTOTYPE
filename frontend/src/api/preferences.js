import client from "./client.js";

/**
 * Fetch current user preferences (timezone, working hours, tone, defaults).
 */
export async function getPreferences() {
  const res = await client.get("/preferences/");
  return res.data;
}

/**
 * Update current user preferences.
 */
export async function updatePreferences(data) {
  const res = await client.put("/preferences/", data);
  return res.data;
}
