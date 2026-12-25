import { useEffect, useRef, useState } from "react";
import { addSession } from "../../api.js";

const pad = (n) => String(n).padStart(2, "0");
const R = 110;
const CIRC = 2 * Math.PI * R;

export default function PomodoroClock() {
  const [hours, setHours] = useState(0);
  const [minutes, setMinutes] = useState(25);
  const [seconds, setSeconds] = useState(0);
  const [running, setRunning] = useState(false);
  const [remaining, setRemaining] = useState(25 * 60);
  const [saved, setSaved] = useState(false);
  const [isFloating, setIsFloating] = useState(false);
  const [pipOpen, setPipOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [position, setPosition] = useState({ x: 24, y: 110 });

  const endTimeRef = useRef(null);
  const totalRef = useRef(25 * 60);
  const pipWindowRef = useRef(null);
  const dragStart = useRef({ x: 0, y: 0 });

  const total = hours * 3600 + minutes * 60 + seconds;

  function applyDuration() {
    totalRef.current = total;
    if (!running) setRemaining(total);
    setSaved(false);
  }

  useEffect(() => {
    applyDuration();
  }, [hours, minutes, seconds]);

  useEffect(() => {
    if (!running) return;
    endTimeRef.current = Date.now() + remaining * 1000;
    const host = pipWindowRef.current || window;
    const id = host.setInterval(() => {
      const left = Math.max(0, Math.round((endTimeRef.current - Date.now()) / 1000));
      setRemaining(left);
      if (left <= 0) {
        host.clearInterval(id);
        setRunning(false);
        handleComplete();
      }
    }, 250);
    return () => host.clearInterval(id);
  }, [running, pipOpen]);

  async function handleComplete() {
    try {
      await addSession({
        label: "Pomodoro",
        durationMinutes: Math.round(totalRef.current / 60),
        mode: "focus",
      });
      setSaved(true);
      if ("Notification" in window && Notification.permission === "granted") {
        new Notification("Pomodoro Complete!", { body: "Great focus session — take a short break!" });
      }
    } catch (e) {
      console.error(e);
    }
  }

  function start() {
    if (total <= 0) return;
    if (!running && remaining <= 0) setRemaining(total);
    setRunning(true);
  }
  function pause() {
    setRunning(false);
  }
  function toggleRunning() {
    if (running) pause();
    else start();
  }
  function reset() {
    setRunning(false);
    setRemaining(total);
    setSaved(false);
  }

  const mm = Math.floor(remaining / 60);
  const ss = remaining % 60;
  const hh = Math.floor(mm / 60);
  const mmOnly = mm % 60;
  const displayTime = `${pad(hh)}:${pad(mmOnly)}:${pad(ss)}`;

  const actionsRef = useRef({ toggleRunning, reset });
  useEffect(() => {
    actionsRef.current = { toggleRunning, reset };
  });

  // ---------- DOCUMENT PICTURE-IN-PICTURE ----------
  const openPiP = async () => {
    if (pipWindowRef.current) {
      pipWindowRef.current.close();
      return;
    }
    if (!("documentPictureInPicture" in window)) {
      setNotice("Document PiP isn't supported in this browser — use Float instead, or try Chrome/Edge/Brave.");
      return;
    }
    try {
      const pip = await window.documentPictureInPicture.requestWindow({ width: 300, height: 240 });
      pipWindowRef.current = pip;
      setPipOpen(true);

      pip.document.body.innerHTML = `
        <div class="pip-wrap">
          <div id="pip-mode">POMODORO</div>
          <div id="pip-time">${displayTime}</div>
          <div id="pip-status">${running ? "● FOCUSING" : "❚❚ PAUSED"}</div>
          <div class="pip-btns">
            <button id="pip-play">${running ? "❚" : "▶"}</button>
            <button id="pip-reset">↺</button>
          </div>
        </div>`;

      const style = pip.document.createElement("style");
      style.textContent = `
        body{margin:0;background:#14172a;color:#f5ead6;font-family:'VT323',monospace;}
        .pip-wrap{height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;}
        #pip-mode{font-size:14px;letter-spacing:3px;color:#ff8c42;font-weight:700;}
        #pip-time{font-size:58px;font-weight:800;color:#ff8c42;}
        #pip-status{font-size:14px;font-weight:700;}
        .pip-btns{display:flex;gap:10px;margin-top:8px;}
        .pip-btns button{width:52px;height:40px;border:none;border-radius:10px;background:#2a2f45;color:#f5ead6;font-size:18px;cursor:pointer;}
        .pip-btns button:hover{background:#3a4060;}
      `;
      pip.document.head.appendChild(style);

      pip.document.getElementById("pip-play").addEventListener("click", () => actionsRef.current.toggleRunning());
      pip.document.getElementById("pip-reset").addEventListener("click", () => actionsRef.current.reset());

      pip.addEventListener("pagehide", () => {
        pipWindowRef.current = null;
        setPipOpen(false);
      });
    } catch (e) {
      console.error(e);
      setNotice("Could not open PiP window. Try Float instead.");
    }
  };

  useEffect(() => {
    const doc = pipWindowRef.current?.document;
    if (!doc) return;
    const t = doc.getElementById("pip-time");
    const s = doc.getElementById("pip-status");
    const p = doc.getElementById("pip-play");
    if (t) t.textContent = displayTime;
    if (s) {
      s.textContent = running ? "● FOCUSING" : "❚❚ PAUSED";
      s.style.color = running ? "#7ac74f" : "#ff6b6b";
    }
    if (p) p.textContent = running ? "❚" : "▶";
  }, [displayTime, running]);

  // ---------- DRAG HANDLER FOR MINI FLOAT ----------
  const handleMouseDown = (e) => {
    dragStart.current = { x: e.clientX - position.x, y: e.clientY - position.y };
    const move = (ev) =>
      setPosition({ x: ev.clientX - dragStart.current.x, y: ev.clientY - dragStart.current.y });
    const up = () => {
      document.removeEventListener("mousemove", move);
      document.removeEventListener("mouseup", up);
    };
    document.addEventListener("mousemove", move);
    document.addEventListener("mouseup", up);
  };

  const icon = (name) => <img src={`/assets/icons/${name}.png`} className="px" alt="" />;

  // ---------- FLOATING MINI WIDGET ----------
  if (isFloating) {
    return (
      <div
        className="floating-timer"
        style={{ left: position.x, top: position.y }}
        onMouseDown={handleMouseDown}
      >
        <div className="float-header">
          {icon("tomato")}
          <span className="float-mode">POMO</span>
        </div>
        <div className="float-time">{displayTime}</div>
        <div className="float-controls">
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleRunning();
            }}
            title={running ? "Pause" : "Start"}
          >
            {icon(running ? "pause" : "play")}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              openPiP();
            }}
            title={pipOpen ? "Close PiP" : "Open PiP window"}
          >
            {icon("image")}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              setIsFloating(false);
            }}
            title="Expand"
          >
            {icon("folder")}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              reset();
            }}
            title="Reset"
          >
            {icon("close")}
          </button>
        </div>
      </div>
    );
  }

  const progress = total > 0 ? remaining / total : 0;
  const dash = CIRC * (1 - progress);

  return (
    <div className="glass card">
      <div className="card-title" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <img src="/assets/icons/tomato.png" className="px" alt="" />
          <span>Pomodoro Timer</span>
        </div>
        <div className="tools-actions">
          <button type="button" className="pip-btn" onClick={openPiP}>
            {icon("image")} {pipOpen ? "Close PiP" : "PiP Mode"}
          </button>
          <button type="button" className="float-btn" onClick={() => setIsFloating(true)}>
            {icon("download")} Float
          </button>
        </div>
      </div>

      <div className="settings">
        <div className="stepper glass-inset">
          <span>Hours</span>
          <button onClick={() => setHours((h) => Math.max(0, h - 1))}>-</button>
          <input type="number" min="0" max="12" value={hours} onChange={(e) => setHours(Number(e.target.value) || 0)} />
          <button onClick={() => setHours((h) => Math.min(12, h + 1))}>+</button>
        </div>
        <div className="stepper glass-inset">
          <span>Min</span>
          <button onClick={() => setMinutes((m) => Math.max(0, m - 1))}>-</button>
          <input type="number" min="0" max="59" value={minutes} onChange={(e) => setMinutes(Number(e.target.value) || 0)} />
          <button onClick={() => setMinutes((m) => Math.min(59, m + 1))}>+</button>
        </div>
        <div className="stepper glass-inset">
          <span>Sec</span>
          <button onClick={() => setSeconds((s) => Math.max(0, s - 1))}>-</button>
          <input type="number" min="0" max="59" value={seconds} onChange={(e) => setSeconds(Number(e.target.value) || 0)} />
          <button onClick={() => setSeconds((s) => Math.min(59, s + 1))}>+</button>
        </div>
      </div>

      <div className="clock-wrap">
        <svg width="260" height="260" viewBox="0 0 260 260">
          <circle cx="130" cy="130" r={R} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="14" />
          <circle
            className="ring-progress"
            cx="130"
            cy="130"
            r={R}
            fill="none"
            stroke="#ff8c42"
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={CIRC}
            strokeDashoffset={dash}
            transform="rotate(-90 130 130)"
          />
        </svg>
        <div className="clock-face">
          <div className="clock-time">{displayTime}</div>
          <div className="clock-label">{running ? "Focusing" : "Ready"}</div>
        </div>
      </div>

      <div className="controls">
        <button className="btn-primary" onClick={toggleRunning}>
          <img src={`/assets/icons/${running ? "pause" : "play"}.png`} className="px" alt="" />
          {running ? "Pause" : "Start"}
        </button>
        <button className="btn-secondary" onClick={reset}>
          <img src="/assets/icons/reset.png" className="px" alt="" />
          Reset
        </button>
      </div>

      {notice && (
        <div className="inline-notice" role="status">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice("")} aria-label="Dismiss">✕</button>
        </div>
      )}

      {saved && (
        <div className="saved-note">
          <img src="/assets/icons/check.png" className="px" alt="" /> Session saved
        </div>
      )}
    </div>
  );
}
