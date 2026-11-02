/**
 * AssistantPage - AI Productivity Assistant with tool calling, schedule synthesis,
 * conversational task orchestration, and interactive proposal approval cards.
 */

import { useState, useEffect, useRef, useCallback } from "react";
import {
  sendChatMessage,
  getChatSessions,
  createChatSession,
  getChatSessionDetail,
  deleteChatSession,
  clearChat,
} from "../api/assistant.js";
import { applyScheduleProposal } from "../api/schedule.js";

const QUICK_PROMPTS = [
  "📅 What tasks do I have today?",
  "⚡ Suggest an optimal 45 min focus slot",
  "➕ Create a high priority task: Review sprint deliverables (45 min)",
  "⚠️ Check if my schedule has any overlapping conflicts",
];

export default function AssistantPage() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [appliedProposals, setAppliedProposals] = useState({});
  const [applyingProposal, setApplyingProposal] = useState(null);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  // Load user's chat sessions on mount
  const loadSessions = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const sessionList = await getChatSessions();
      setSessions(sessionList);
      if (sessionList.length > 0) {
        setActiveSessionId(sessionList[0].id);
      } else {
        // Create an initial session
        const newSession = await createChatSession("Productivity Chat");
        setSessions([newSession]);
        setActiveSessionId(newSession.id);
      }
    } catch (err) {
      setError("Failed to load chat history. Please verify your connection.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  // When active session changes, load its message thread
  useEffect(() => {
    if (!activeSessionId) return;

    let isMounted = true;
    async function loadThread() {
      try {
        const detail = await getChatSessionDetail(activeSessionId);
        if (isMounted) {
          setMessages(detail.messages || []);
        }
      } catch (err) {
        console.error("Failed to load thread messages:", err);
      }
    }
    loadThread();

    return () => {
      isMounted = false;
    };
  }, [activeSessionId]);

  // Handle sending a user message
  const handleSendMessage = async (textToSend = null) => {
    const text = (textToSend || inputMessage).trim();
    if (!text || sending) return;

    setInputMessage("");
    setSending(true);
    setError("");

    // Optimistically append user message to UI
    const tempUserMsg = {
      id: `temp-${Date.now()}`,
      sender: "user",
      text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const response = await sendChatMessage(text, activeSessionId);
      
      // Update active session ID if a new session was created on backend
      if (response.session_id && response.session_id !== activeSessionId) {
        setActiveSessionId(response.session_id);
      }

      // Replace or update messages with validated backend records
      setMessages((prev) => {
        const filtered = prev.filter((m) => m.id !== tempUserMsg.id);
        return [...filtered, response.user_message, response.assistant_message];
      });

      // Refresh session titles if updated
      if (response.session_title) {
        setSessions((prev) =>
          prev.map((s) =>
            s.id === response.session_id ? { ...s, title: response.session_title } : s
          )
        );
      }
    } catch (err) {
      console.error("Send message error:", err);
      setError("Failed to get response from AI Assistant. Please try again.");
    } finally {
      setSending(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleCreateNewSession = async () => {
    try {
      const newSession = await createChatSession("New Conversation");
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(newSession.id);
      setMessages([]);
    } catch (err) {
      console.error("Failed to create new session:", err);
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    if (!window.confirm("Delete this conversation thread?")) return;

    try {
      await deleteChatSession(sessionId);
      const remaining = sessions.filter((s) => s.id !== sessionId);
      setSessions(remaining);
      if (activeSessionId === sessionId) {
        if (remaining.length > 0) {
          setActiveSessionId(remaining[0].id);
        } else {
          handleCreateNewSession();
        }
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleClearCurrentChat = async () => {
    if (!activeSessionId) return;
    if (!window.confirm("Clear all messages in this conversation?")) return;

    try {
      await clearChat(activeSessionId);
      setMessages([]);
    } catch (err) {
      console.error("Failed to clear chat:", err);
    }
  };

  // Speak assistant message via Web Speech API
  const handleSpeak = (text) => {
    if (!("speechSynthesis" in window)) {
      alert("Text-to-speech is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/[*_#`]/g, "");
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    window.speechSynthesis.speak(utterance);
  };

  // Handle interactive proposal approval from card
  const handleApproveProposal = async (proposal) => {
    const propKey = `${proposal.task_id}-${proposal.proposed_start}`;
    setApplyingProposal(propKey);
    try {
      await applyScheduleProposal({
        task_id: proposal.task_id,
        proposed_start: proposal.proposed_start,
        proposed_end: proposal.proposed_end,
        reschedules: proposal.reschedules || [],
      });
      setAppliedProposals((prev) => ({ ...prev, [propKey]: true }));
    } catch (err) {
      console.error("Failed to apply schedule proposal:", err);
      alert("Failed to confirm schedule proposal. Please check for conflicting locked tasks.");
    } finally {
      setApplyingProposal(null);
    }
  };

  const formatDateTime = (isoString) => {
    if (!isoString) return "";
    const dt = new Date(isoString);
    return dt.toLocaleTimeString([], { hour: "numeric", minute: "2-digit", hour12: true });
  };

  const formatDateLabel = (isoString) => {
    if (!isoString) return "";
    const dt = new Date(isoString);
    return dt.toLocaleDateString([], { month: "short", day: "numeric", weekday: "short" });
  };

  return (
    <div className="page-container" style={{ maxWidth: 1200, margin: "0 auto", height: "calc(100vh - 120px)" }}>
      <div
        className="glass card"
        style={{
          display: "flex",
          height: "100%",
          padding: 0,
          overflow: "hidden",
          border: "1px solid var(--glass-border)",
        }}
      >
        {/* ========================================================= */}
        {/* Left Sidebar: Conversation Threads */}
        {/* ========================================================= */}
        <div
          style={{
            width: 280,
            borderRight: "1px solid var(--glass-border)",
            background: "rgba(10, 8, 18, 0.45)",
            display: "flex",
            flexDirection: "column",
          }}
        >
          {/* Sidebar Header */}
          <div style={{ padding: "16px", borderBottom: "1px solid var(--glass-border)" }}>
            <button
              onClick={handleCreateNewSession}
              className="btn btn-primary"
              style={{
                width: "100%",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: 8,
                fontSize: 14,
              }}
            >
              <span>✨</span> New Chat
            </button>
          </div>

          {/* Session List */}
          <div style={{ flex: 1, overflowY: "auto", padding: "10px" }}>
            {sessions.map((s) => {
              const isActive = s.id === activeSessionId;
              return (
                <div
                  key={s.id}
                  onClick={() => setActiveSessionId(s.id)}
                  style={{
                    padding: "10px 12px",
                    borderRadius: "var(--radius-sm)",
                    marginBottom: 6,
                    cursor: "pointer",
                    background: isActive ? "rgba(255, 140, 66, 0.16)" : "transparent",
                    border: isActive ? "1px solid var(--accent)" : "1px solid transparent",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    transition: "all 0.2s ease",
                  }}
                >
                  <div style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1 }}>
                    <div style={{ fontSize: 14, color: isActive ? "var(--text)" : "var(--text-dim)", fontWeight: isActive ? 600 : 400 }}>
                      {s.title || "Conversation"}
                    </div>
                    {s.message_count !== undefined && (
                      <div style={{ fontSize: 11, color: "var(--text-dim)", opacity: 0.7, marginTop: 2 }}>
                        {s.message_count} {s.message_count === 1 ? "message" : "messages"}
                      </div>
                    )}
                  </div>
                  {sessions.length > 1 && (
                    <button
                      onClick={(e) => handleDeleteSession(e, s.id)}
                      title="Delete thread"
                      style={{
                        background: "none",
                        border: "none",
                        color: "var(--text-dim)",
                        cursor: "pointer",
                        fontSize: 12,
                        padding: "4px",
                        opacity: 0.6,
                      }}
                      onMouseEnter={(e) => (e.currentTarget.style.opacity = 1)}
                      onMouseLeave={(e) => (e.currentTarget.style.opacity = 0.6)}
                    >
                      ✕
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* ========================================================= */}
        {/* Right Pane: Active Chat Conversation */}
        {/* ========================================================= */}
        <div style={{ flex: 1, display: "flex", flexDirection: "column", height: "100%", background: "rgba(18, 16, 28, 0.4)" }}>
          {/* Header */}
          <div
            style={{
              padding: "14px 20px",
              borderBottom: "1px solid var(--glass-border)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              background: "rgba(18, 16, 28, 0.6)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: 10,
                  background: "linear-gradient(135deg, var(--accent), #ff6b6b)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 18,
                  boxShadow: "0 0 12px var(--accent-glow)",
                }}
              >
                🤖
              </div>
              <div>
                <h3 style={{ margin: 0, fontSize: 16, color: "var(--text)" }}>AI Productivity Assistant</h3>
                <div style={{ fontSize: 12, color: "var(--green)", display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{ width: 6, height: 6, borderRadius: "50%", background: "var(--green)", display: "inline-block" }}></span>
                  Online • Groq LPU Fast Inference
                </div>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <button
                onClick={handleClearCurrentChat}
                className="btn btn-secondary btn-sm"
                title="Clear message history in this thread"
                style={{ fontSize: 12 }}
              >
                Clear History
              </button>
            </div>
          </div>

          {/* Error Banner */}
          {error && (
            <div
              style={{
                padding: "8px 16px",
                background: "rgba(255, 107, 107, 0.18)",
                borderBottom: "1px solid var(--red)",
                color: "var(--red)",
                fontSize: 13,
              }}
            >
              ⚠️ {error}
            </div>
          )}

          {/* Message Thread Body */}
          <div
            style={{
              flex: 1,
              overflowY: "auto",
              padding: "20px",
              display: "flex",
              flexDirection: "column",
              gap: 16,
            }}
          >
            {/* Welcome State if Thread is Empty */}
            {messages.length === 0 && (
              <div style={{ textAlign: "center", margin: "auto", maxWidth: 540, padding: 20 }}>
                <div style={{ fontSize: 42, marginBottom: 12 }}>✨</div>
                <h3 style={{ color: "var(--text)", margin: "0 0 8px 0" }}>How can I organize your day?</h3>
                <p style={{ color: "var(--text-dim)", fontSize: 14, lineHeight: 1.5, margin: "0 0 24px 0" }}>
                  I can automatically schedule tasks, find conflict-free time slots, adjust deadlines, and optimize your focus time.
                </p>

                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {QUICK_PROMPTS.map((prompt, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSendMessage(prompt)}
                      className="glass"
                      style={{
                        padding: "10px 14px",
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--glass-border)",
                        color: "var(--text)",
                        background: "rgba(255, 255, 255, 0.04)",
                        cursor: "pointer",
                        fontSize: 13,
                        textAlign: "left",
                        transition: "all 0.2s ease",
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.borderColor = "var(--accent)";
                        e.currentTarget.style.transform = "translateX(4px)";
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.borderColor = "var(--glass-border)";
                        e.currentTarget.style.transform = "none";
                      }}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Render Messages */}
            {messages.map((msg, index) => {
              const isUser = msg.sender === "user";

              return (
                <div
                  key={msg.id || index}
                  style={{
                    display: "flex",
                    justifyContent: isUser ? "flex-end" : "flex-start",
                    alignItems: "flex-start",
                    gap: 10,
                  }}
                >
                  {/* Assistant Avatar */}
                  {!isUser && (
                    <div
                      style={{
                        width: 30,
                        height: 30,
                        borderRadius: 8,
                        background: "rgba(255, 140, 66, 0.2)",
                        border: "1px solid var(--accent)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 14,
                        flexShrink: 0,
                        marginTop: 4,
                      }}
                    >
                      🤖
                    </div>
                  )}

                  {/* Message Bubble Container */}
                  <div style={{ maxWidth: "75%" }}>
                    <div
                      style={{
                        padding: "12px 16px",
                        borderRadius: isUser ? "16px 16px 4px 16px" : "16px 16px 16px 4px",
                        background: isUser
                          ? "linear-gradient(135deg, rgba(255, 140, 66, 0.25), rgba(255, 107, 107, 0.25))"
                          : "rgba(255, 255, 255, 0.05)",
                        border: isUser ? "1px solid var(--accent)" : "1px solid var(--glass-border)",
                        color: "var(--text)",
                        fontSize: 15,
                        lineHeight: 1.55,
                        whiteSpace: "pre-wrap",
                        boxShadow: isUser ? "0 4px 12px rgba(255, 140, 66, 0.15)" : "none",
                      }}
                    >
                      {msg.text}

                      {/* Tool Execution Badges */}
                      {!isUser && msg.tool_calls && msg.tool_calls.length > 0 && (
                        <div style={{ marginTop: 10, display: "flex", flexWrap: "wrap", gap: 6 }}>
                          {msg.tool_calls.map((tc, tcIdx) => (
                            <span
                              key={tcIdx}
                              style={{
                                fontSize: 11,
                                padding: "2px 8px",
                                borderRadius: 6,
                                background: "rgba(107, 182, 255, 0.18)",
                                border: "1px solid var(--blue)",
                                color: "var(--blue)",
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 4,
                              }}
                            >
                              ⚡ Executed {tc.name}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Interactive Schedule Proposal Cards */}
                    {!isUser && msg.proposals && msg.proposals.length > 0 && (
                      <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 8 }}>
                        {msg.proposals.map((prop, propIdx) => {
                          const propKey = `${prop.task_id}-${prop.proposed_start}`;
                          const isApplied = appliedProposals[propKey];
                          const isApplying = applyingProposal === propKey;

                          return (
                            <div
                              key={propIdx}
                              className="glass"
                              style={{
                                padding: "14px 16px",
                                borderRadius: "var(--radius-sm)",
                                border: "1px solid rgba(255, 209, 102, 0.4)",
                                background: "rgba(255, 209, 102, 0.06)",
                              }}
                            >
                              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }}>
                                <span style={{ fontSize: 12, color: "var(--yellow)", fontWeight: 600 }}>
                                  📅 PROPOSED SCHEDULE SLOT
                                </span>
                                {prop.has_conflicts && (
                                  <span style={{ fontSize: 11, color: "var(--accent)" }}>
                                    ⚠️ Moves {prop.reschedules?.length || 0} flexible task(s)
                                  </span>
                                )}
                              </div>

                              <div style={{ fontSize: 15, fontWeight: 600, color: "var(--text)", marginBottom: 4 }}>
                                {prop.task_title || "Task"}
                              </div>

                              <div style={{ fontSize: 13, color: "var(--text-dim)", marginBottom: 10 }}>
                                ⏰ {formatDateLabel(prop.proposed_start)}: {formatDateTime(prop.proposed_start)} – {formatDateTime(prop.proposed_end)}
                              </div>

                              {prop.reschedules && prop.reschedules.length > 0 && (
                                <div
                                  style={{
                                    fontSize: 12,
                                    color: "var(--text-dim)",
                                    background: "rgba(0, 0, 0, 0.2)",
                                    padding: "6px 10px",
                                    borderRadius: 6,
                                    marginBottom: 10,
                                  }}
                                >
                                  <strong>Conflict Resolution:</strong>
                                  {prop.reschedules.map((r, rIdx) => (
                                    <div key={rIdx} style={{ marginTop: 2 }}>
                                      • Reschedule "{r.title}" to {formatDateTime(r.new_start || r.proposed_start)}
                                    </div>
                                  ))}
                                </div>
                              )}

                              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                                {isApplied ? (
                                  <div
                                    style={{
                                      fontSize: 13,
                                      color: "var(--green)",
                                      fontWeight: 600,
                                      display: "flex",
                                      alignItems: "center",
                                      gap: 6,
                                    }}
                                  >
                                    <span>✅</span> Slot Booked & Confirmed!
                                  </div>
                                ) : (
                                  <>
                                    <button
                                      onClick={() => handleApproveProposal(prop)}
                                      disabled={isApplying}
                                      className="btn btn-primary btn-sm"
                                      style={{ fontSize: 12, padding: "6px 12px" }}
                                    >
                                      {isApplying ? "Booking..." : "Approve & Book Slot"}
                                    </button>
                                  </>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {/* Speech / Timestamp Controls */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                        marginTop: 4,
                        fontSize: 11,
                        color: "var(--text-dim)",
                        justifyContent: isUser ? "flex-end" : "flex-start",
                      }}
                    >
                      <span>{formatDateTime(msg.created_at)}</span>
                      {!isUser && msg.text && (
                        <button
                          onClick={() => handleSpeak(msg.text)}
                          title="Read aloud"
                          style={{
                            background: "none",
                            border: "none",
                            color: "var(--text-dim)",
                            cursor: "pointer",
                            fontSize: 12,
                            padding: 0,
                          }}
                        >
                          🔊
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}

            {/* Pulsing Loading / Thinking Indicator */}
            {sending && (
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <div
                  style={{
                    width: 30,
                    height: 30,
                    borderRadius: 8,
                    background: "rgba(255, 140, 66, 0.2)",
                    border: "1px solid var(--accent)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 14,
                  }}
                >
                  🤖
                </div>
                <div
                  className="glass"
                  style={{
                    padding: "10px 16px",
                    borderRadius: "16px 16px 16px 4px",
                    border: "1px solid var(--glass-border)",
                    color: "var(--text-dim)",
                    fontSize: 14,
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                  }}
                >
                  <span>Synthesizing schedule & tasks</span>
                  <span style={{ display: "inline-flex", gap: 3 }}>
                    <span className="dot-pulse" style={{ animation: "pulse 1.4s infinite", animationDelay: "0s" }}>•</span>
                    <span className="dot-pulse" style={{ animation: "pulse 1.4s infinite", animationDelay: "0.2s" }}>•</span>
                    <span className="dot-pulse" style={{ animation: "pulse 1.4s infinite", animationDelay: "0.4s" }}>•</span>
                  </span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Bottom Message Input Bar */}
          <div
            style={{
              padding: "16px 20px",
              borderTop: "1px solid var(--glass-border)",
              background: "rgba(18, 16, 28, 0.7)",
            }}
          >
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <input
                ref={inputRef}
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask assistant to schedule tasks, resolve conflicts, or plan your day..."
                disabled={sending}
                className="input"
                style={{
                  flex: 1,
                  padding: "12px 16px",
                  borderRadius: "var(--radius-sm)",
                  background: "rgba(255, 255, 255, 0.05)",
                  border: "1px solid var(--glass-border)",
                  color: "var(--text)",
                  fontSize: 15,
                  outline: "none",
                }}
              />
              <button
                onClick={() => handleSendMessage()}
                disabled={!inputMessage.trim() || sending}
                className="btn btn-primary"
                style={{
                  padding: "12px 20px",
                  borderRadius: "var(--radius-sm)",
                  fontSize: 14,
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                  opacity: !inputMessage.trim() || sending ? 0.6 : 1,
                  cursor: !inputMessage.trim() || sending ? "not-allowed" : "pointer",
                }}
              >
                <span>Send</span>
                <span>➤</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
