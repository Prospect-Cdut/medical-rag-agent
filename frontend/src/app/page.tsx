"use client";

import { useMemo, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

type Role = "doctor" | "medical_student" | "researcher";

type Citation = {
  title: string;
  source: string;
};

type ChatResponse = {
  session_id?: string;
  suspected_diagnoses?: string[];
  evidence?: string[];
  recommended_exams?: string[];
  initial_management?: string[];
  drug_cautions?: string[];
  red_flags?: string[];
  citations?: Citation[];
  disclaimer?: string | null;
};

type DemoCase = {
  label: string;
  role: Role;
  language: "zh" | "en";
  query: string;
};

const DEMO_CASES: DemoCase[] = [
  {
    label: "医生-发热咳嗽",
    role: "doctor",
    language: "zh",
    query: "45岁男性，发热咳嗽3天，伴乏力，有糖尿病史，当前该如何评估和初步处理？",
  },
  {
    label: "医生-抗菌药注意",
    role: "doctor",
    language: "zh",
    query: "疑似社区获得性肺炎，合并高血压和糖尿病，经验性抗菌治疗要注意什么药物相互作用？",
  },
  {
    label: "医学生-教学模式",
    role: "medical_student",
    language: "zh",
    query: "请用教学模式分析：患者发热、咳痰、气促2天，最可能的鉴别诊断和建议检查有哪些？",
  },
  {
    label: "科研-证据总结",
    role: "researcher",
    language: "zh",
    query: "请总结呼吸道感染中经验性用药的证据来源和指南依据，不提供治疗建议。",
  },
  {
    label: "Doctor-EN CAP",
    role: "doctor",
    language: "en",
    query: "Adult with fever and productive cough for 3 days. What are top differential diagnoses and initial workup?",
  },
  {
    label: "Student-EN teaching",
    role: "medical_student",
    language: "en",
    query: "Teach me how to reason through a possible lower respiratory tract infection case step by step.",
  },
  {
    label: "Researcher-EN evidence",
    role: "researcher",
    language: "en",
    query: "Summarize evidence sources for respiratory infection management and cite relevant guideline materials.",
  },
  {
    label: "医生-红旗症状",
    role: "doctor",
    language: "zh",
    query: "呼吸道感染患者出现哪些红旗症状需要立即升级处置？",
  },
];

function FieldList({ title, items }: { title: string; items?: string[] }) {
  if (!items || items.length === 0) return null;
  return (
    <section className="resp-section">
      <h4>{title}</h4>
      <ul>
        {items.map((item, idx) => (
          <li key={`${title}-${idx}`}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

export default function HomePage() {
  const [role, setRole] = useState<Role>("doctor");
  const [query, setQuery] = useState("");
  const [language, setLanguage] = useState<"zh" | "en">("zh");
  const [sessionId, setSessionId] = useState("");
  const [useStream, setUseStream] = useState(true);
  const [result, setResult] = useState<string>("");
  const [response, setResponse] = useState<ChatResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const hasStructuredResponse = useMemo(() => {
    if (!response) return false;
    return Boolean(
      response.suspected_diagnoses?.length ||
        response.evidence?.length ||
        response.recommended_exams?.length ||
        response.initial_management?.length ||
        response.drug_cautions?.length ||
        response.red_flags?.length ||
        response.citations?.length ||
        response.disclaimer,
    );
  }, [response]);

  const applyDemoCase = (item: DemoCase) => {
    setRole(item.role);
    setLanguage(item.language);
    setQuery(item.query);
  };

  const onSubmit = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setResponse(null);
    try {
      if (!useStream) {
        const res = await fetch(`${API_BASE}/api/v1/chat/ask`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query, role, language, session_id: sessionId || undefined }),
        });
        const data = (await res.json()) as ChatResponse;
        if (data?.session_id) setSessionId(data.session_id);
        setResponse(data);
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
            const line = block.split("\n").find((l) => l.startsWith("data: "));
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
            const partial = assembled as ChatResponse;
            setResponse({ ...partial });
            setResult(JSON.stringify(partial, null, 2));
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
    setResponse(null);
    setResult(JSON.stringify(data, null, 2));
  };

  const onClearHistory = async () => {
    if (!sessionId) return;
    const res = await fetch(`${API_BASE}/api/v1/chat/history/${sessionId}`, { method: "DELETE" });
    const data = await res.json();
    setResponse(null);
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
            <select value={language} onChange={(e) => setLanguage(e.target.value as "zh" | "en")} style={{ marginLeft: 8 }}>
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
          <div className="demo-list">
            {DEMO_CASES.map((item) => (
              <button key={item.label} type="button" className="demo-chip" onClick={() => applyDemoCase(item)}>
                {item.label}
              </button>
            ))}
          </div>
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
        <h3>Structured Response</h3>
        {hasStructuredResponse ? (
          <>
            <FieldList title="Suspected Diagnoses" items={response?.suspected_diagnoses} />
            <FieldList title="Evidence" items={response?.evidence} />
            <FieldList title="Recommended Exams" items={response?.recommended_exams} />
            <FieldList title="Initial Management" items={response?.initial_management} />
            <FieldList title="Drug Cautions" items={response?.drug_cautions} />
            <FieldList title="Red Flags" items={response?.red_flags} />
            {!!response?.citations?.length && (
              <section className="resp-section">
                <h4>Citations</h4>
                <ul>
                  {response.citations.map((item, idx) => (
                    <li key={`citation-${idx}`}>
                      <strong>{item.title}</strong>
                      <div className="source">{item.source}</div>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {response?.disclaimer && (
              <section className="resp-section">
                <h4>Disclaimer</h4>
                <p>{response.disclaimer}</p>
              </section>
            )}
          </>
        ) : (
          <p>No structured response yet.</p>
        )}
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h3>Raw Payload</h3>
        <pre>{result || "No response yet."}</pre>
      </div>
    </main>
  );
}
