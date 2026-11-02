import { describe, it, expect, vi, beforeEach } from "vitest";
import client from "./client.js";
import {
  sendChatMessage,
  getChatSessions,
  createChatSession,
  getChatSessionDetail,
  deleteChatSession,
  clearChat,
} from "./assistant.js";

vi.mock("./client.js", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

describe("Assistant API Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("sendChatMessage posts user message and returns payload", async () => {
    client.post.mockResolvedValueOnce({
      data: {
        session_id: "session-123",
        assistant_message: { text: "Hello! How can I help?" },
      },
    });

    const result = await sendChatMessage("Hello", "session-123");
    expect(client.post).toHaveBeenCalledWith("/assistant/chat/", {
      message: "Hello",
      session_id: "session-123",
    });
    expect(result.session_id).toBe("session-123");
    expect(result.assistant_message.text).toBe("Hello! How can I help?");
  });

  it("getChatSessions fetches session list", async () => {
    client.get.mockResolvedValueOnce({
      data: [{ id: "s1", title: "Chat 1" }, { id: "s2", title: "Chat 2" }],
    });

    const result = await getChatSessions();
    expect(client.get).toHaveBeenCalledWith("/assistant/sessions/");
    expect(result).toHaveLength(2);
  });

  it("createChatSession creates a new thread", async () => {
    client.post.mockResolvedValueOnce({
      data: { id: "s-new", title: "Custom Title" },
    });

    const result = await createChatSession("Custom Title");
    expect(client.post).toHaveBeenCalledWith("/assistant/sessions/", {
      title: "Custom Title",
    });
    expect(result.id).toBe("s-new");
  });

  it("getChatSessionDetail fetches thread history", async () => {
    client.get.mockResolvedValueOnce({
      data: {
        id: "s1",
        messages: [{ sender: "user", text: "Hey" }],
      },
    });

    const result = await getChatSessionDetail("s1");
    expect(client.get).toHaveBeenCalledWith("/assistant/sessions/s1/");
    expect(result.messages).toHaveLength(1);
  });

  it("deleteChatSession removes a thread", async () => {
    client.delete.mockResolvedValueOnce({ data: { message: "Deleted" } });
    const result = await deleteChatSession("s1");
    expect(client.delete).toHaveBeenCalledWith("/assistant/sessions/s1/");
    expect(result.message).toBe("Deleted");
  });

  it("clearChat clears messages in session", async () => {
    client.post.mockResolvedValueOnce({ data: { message: "Cleared" } });
    const result = await clearChat("s1");
    expect(client.post).toHaveBeenCalledWith("/assistant/clear/", { session_id: "s1" });
    expect(result.message).toBe("Cleared");
  });
});
