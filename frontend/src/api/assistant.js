import client from "./client.js";

/**
 * Send a chat message to the AI Assistant.
 * @param {string} message - User message text
 * @param {string|null} sessionId - Optional UUID of existing conversation session
 */
export async function sendChatMessage(message, sessionId = null) {
  const payload = { message };
  if (sessionId) {
    payload.session_id = sessionId;
  }
  const res = await client.post("/assistant/chat/", payload);
  return res.data;
}

/**
 * List all chat sessions for the authenticated user.
 */
export async function getChatSessions() {
  const res = await client.get("/assistant/sessions/");
  return res.data;
}

/**
 * Create a new empty conversation session.
 * @param {string} title
 */
export async function createChatSession(title = "New Conversation") {
  const res = await client.post("/assistant/sessions/", { title });
  return res.data;
}

/**
 * Get full conversation history for a session.
 * @param {string} sessionId
 */
export async function getChatSessionDetail(sessionId) {
  const res = await client.get(`/assistant/sessions/${sessionId}/`);
  return res.data;
}

/**
 * Delete a conversation session.
 * @param {string} sessionId
 */
export async function deleteChatSession(sessionId) {
  const res = await client.delete(`/assistant/sessions/${sessionId}/`);
  return res.data;
}

/**
 * Clear chat history for a session or all sessions.
 * @param {string|null} sessionId
 */
export async function clearChat(sessionId = null) {
  const payload = sessionId ? { session_id: sessionId } : {};
  const res = await client.post("/assistant/clear/", payload);
  return res.data;
}
