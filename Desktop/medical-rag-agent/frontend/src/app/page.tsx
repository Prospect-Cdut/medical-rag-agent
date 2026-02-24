"use client";

import { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

type Role = "doctor" | "medical_student" | "researcher";

export default function HomePage() {
  const [role, setRole] = useState<Role>("doctor");
  const [query, setQuery] = useState("");
  const [language, setLanguage] = useState("zh");
  const [sessionId, setSessionId] = useState("");
  const [useStream, setUseStream] = useState(true);
  const [result, setResult] = useState<string>("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      if (!useStream) {
        const res = await fetch(`${API_BASE}/api/v1/chat/ask`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, role, language, session_id: sessionId || undefined }),
        });
        const data = await res.json();
        if (data?.session_id) setSessionId(data.session_id);
        setResult(JSON.stringify(data, null, 2));
      } else {
        const res = await fetch(`${API_BASE}/api/v1/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, role, language, session_id: sessionId || undefined }),
        });

        if (!res.body) {
          throw new Error("No stream body returned.");
        }
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        const assembled: Record<string, unknown> = {};
        let buffer = "";

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() ?? "";

          for (const block of blocks) {
            const line = block
              .split("\n")
              .find((l) => l.startsWith("data: "));
            if (!line) continue;
            const payload = line.replace(/^data:\s*/, "");
            if (payload === "[DONE]") {
              continue;
            }
            const event = JSON.parse(payload) as { field: string; content: unknown };
            assembled[event.field] = event.content;
            if (event.field === "session_id" && typeof event.content === "string") {
              setSessionId(event.content);
            }
            setResult(JSON.stringify(assembled, null, 2));
          }
        }
      }
    } catch (err) {
      setResult(String(err));
    } finally {
      setLoading(false);
    }
  };

  const onLoadHistory = async () => {
    if (!sessionId) return;
    const res = await fetch(`${API_BASE}/api/v1/chat/history/${sessionId}`);
    const data = await res.json();
    setResult(JSON.stringify(data, null, 2));
  };

  const onClearHistory = async () => {
    if (!sessionId) return;
    const res = await fetch(`${API_BASE}/api/v1/chat/history/${sessionId}`, { method: "DELETE" });
    const data = await res.json();
    setResult(JSON.stringify(data, null, 2));
  };

  return (
    <main>
      <h1>Medical RAG Agent</h1>
      <p>Respiratory + Infectious diseases (V1), bilingual output.</p>
      <div className="card">
        <div style={{ display: "grid", gap: 12 }}>
          <label>
            Role
            <select value={role} onChange={(e) => setRole(e.target.value as Role)} style={{ marginLeft: 8 }}>
              <option value="doctor">Doctor</option>
              <option value="medical_student">Medical Student</option>
              <option value="researcher">Researcher</option>
            </select>
          </label>
          <label>
            Language
            <select value={language} onChange={(e) => setLanguage(e.target.value)} style={{ marginLeft: 8 }}>
              <option value="zh">Chinese</option>
              <option value="en">English</option>
            </select>
          </label>
          <label>
            Session ID
            <input
              value={sessionId}
              onChange={(e) => setSessionId(e.target.value)}
              placeholder="optional, auto-generated if empty"
              style={{ marginLeft: 8, width: "70%" }}
            />
          </label>
          <label>
            Stream Mode
            <input
              type="checkbox"
              checked={useStream}
              onChange={(e) => setUseStream(e.target.checked)}
              style={{ marginLeft: 8 }}
            />
          </label>
          <textarea
            rows={7}
            placeholder="Describe patient symptoms or ask medical question..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button onClick={onSubmit} disabled={loading}>
            {loading ? "Running..." : "Ask"}
          </button>
          <div style={{ display: "flex", gap: 8 }}>
            <button onClick={onLoadHistory} disabled={!sessionId || loading}>
              Load History
            </button>
            <button onClick={onClearHistory} disabled={!sessionId || loading}>
              Clear History
            </button>
          </div>
        </div>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3>Response</h3>
        <pre>{result || "No response yet."}</pre>
      </div>
    </main>
  );
}
