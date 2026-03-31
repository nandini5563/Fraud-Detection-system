import React, { useState, useEffect } from "react";
import "./App.css";

const ICONS = {
  text: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="4 7 4 4 20 4 20 7" />
      <line x1="9" y1="20" x2="15" y2="20" />
      <line x1="12" y1="4" x2="12" y2="20" />
    </svg>
  ),
  url: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <line x1="2" y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  ),
  voice: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
      <line x1="12" y1="19" x2="12" y2="23" />
      <line x1="8" y1="23" x2="16" y2="23" />
    </svg>
  ),
  phone: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12 19.79 19.79 0 0 1 1.62 3.38 2 2 0 0 1 3.6 1.21h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.91 8.69a16 16 0 0 0 6 6l.46-.46a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 21 16.92z" />
    </svg>
  ),
  sun: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="5" />
      <line x1="12" y1="1" x2="12" y2="3" />
      <line x1="12" y1="21" x2="12" y2="23" />
      <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
      <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
      <line x1="1" y1="12" x2="3" y2="12" />
      <line x1="21" y1="12" x2="23" y2="12" />
      <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
      <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
    </svg>
  ),
  moon: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
    </svg>
  ),
  shield: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    </svg>
  ),
  alert: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <triangle points="10.29 3.86 1.82 18 22.18 18 13.71 3.86 10.29 3.86" stroke="currentColor" fill="none"/>
      <path d="M10.29 3.86L1.82 18 22.18 18 13.71 3.86z" />
      <line x1="12" y1="9" x2="12" y2="13" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  ),
  check: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  ),
};

const INPUT_TYPES = [
  { id: "text", label: "Text", icon: "text" },
  { id: "url", label: "URL", icon: "url" },
  { id: "voice", label: "Voice", icon: "voice", disabled: true },
  { id: "phone", label: "Phone", icon: "phone", disabled: true },
];

function Spinner() {
  return (
    <div className="spinner-wrapper">
      <div className="spinner-ring">
        <div></div><div></div><div></div><div></div>
      </div>
      <p className="spinner-text">Analyzing for threats…</p>
    </div>
  );
}

function RiskBar({ score }) {
  const pct = Math.min(100, Math.round(score || 0));
  const color = pct >= 70 ? "#ef4444" : pct >= 40 ? "#f59e0b" : "#10b981";
  return (
    <div className="risk-bar-track">
      <div
        className="risk-bar-fill"
        style={{ width: `${pct}%`, background: color }}
      />
    </div>
  );
}

function App() {
  const [dark, setDark] = useState(true);
  const [type, setType] = useState("text");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [animIn, setAnimIn] = useState(false);

  useEffect(() => {
    document.body.setAttribute("data-theme", dark ? "dark" : "light");
  }, [dark]);

  const analyze = async () => {
    if (!input.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    setAnimIn(false);
    try {
      const res = await fetch("http://127.0.0.1:8000/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type, data: input }),
      });
      if (!res.ok) throw new Error(`Server error: ${res.status}`);
      const data = await res.json();
      setResult(data);
      setTimeout(() => setAnimIn(true), 50);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === "Enter") analyze();
  };

  const isScam = result?.prediction?.toLowerCase().includes("scam");
  const riskPct = Math.min(100, Math.round(result?.risk_score || 0));

  return (
    <div className="app-root">
      {/* Background orbs */}
      <div className="orb orb-1" />
      <div className="orb orb-2" />
      <div className="orb orb-3" />

      <div className="container">
        {/* Header */}
        <header className="header">
          <div className="logo">
            <span className="logo-icon">{ICONS.shield}</span>
            <div>
              <h1 className="logo-title">EMAFIS <span className="logo-ver">2.0</span></h1>
              <p className="logo-sub">AI-Powered Scam Detection Engine</p>
            </div>
          </div>
          <button
            className="theme-toggle"
            onClick={() => setDark((d) => !d)}
            aria-label="Toggle theme"
          >
            <span className="theme-icon">{dark ? ICONS.sun : ICONS.moon}</span>
            <span className="theme-label">{dark ? "Light" : "Dark"}</span>
          </button>
        </header>

        {/* Main card */}
        <main className="main-card">
          {/* Type selector */}
          <div className="type-tabs">
            {INPUT_TYPES.map((t) => (
              <button
                key={t.id}
                className={`type-btn ${type === t.id ? "active" : ""} ${t.disabled ? "disabled" : ""}`}
                onClick={() => !t.disabled && setType(t.id)}
                title={t.disabled ? "Coming soon" : t.label}
              >
                <span className="type-btn-icon">{ICONS[t.icon]}</span>
                <span className="type-btn-label">{t.label}</span>
                {t.disabled && <span className="coming-soon">Soon</span>}
              </button>
            ))}
          </div>

          {/* Input area */}
          <div className="input-group">
            <div className="input-wrapper">
              <span className="input-prefix-icon">{ICONS[type]}</span>
              {type === "text" ? (
                <textarea
                  className="main-input"
                  placeholder="Paste suspicious text here to analyze…"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  rows={4}
                />
              ) : (
                <input
                  className="main-input single-line"
                  type="text"
                  placeholder={
                    type === "url"
                      ? "Paste a suspicious URL (e.g. https://...)"
                      : type === "voice"
                      ? "Voice analysis coming soon…"
                      : "Phone number coming soon…"
                  }
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKey}
                  disabled={type === "voice" || type === "phone"}
                />
              )}
            </div>

            <button
              className={`analyze-btn ${loading ? "loading" : ""}`}
              onClick={analyze}
              disabled={loading || !input.trim() || type === "voice" || type === "phone"}
            >
              {loading ? (
                <span className="btn-spinner" />
              ) : (
                <>
                  <span className="btn-icon">{ICONS.shield}</span>
                  Analyze Now
                </>
              )}
            </button>
          </div>

          {/* Error */}
          {error && (
            <div className="error-banner">
              ⚠️ &nbsp;{error}
            </div>
          )}

          {/* Loading overlay */}
          {loading && <Spinner />}

          {/* Results */}
          {result && !loading && (
            <div className={`results ${animIn ? "results-visible" : ""}`}>
              <div className="results-grid">
                {/* Prediction card */}
                <div className={`result-card prediction-card ${isScam ? "scam" : "safe"}`}>
                  <div className="card-label">Prediction</div>
                  <div className="prediction-badge">
                    <span className="pred-icon">{isScam ? ICONS.alert : ICONS.check}</span>
                    <span className="pred-text">{result.prediction}</span>
                  </div>
                </div>

                {/* Risk score card */}
                <div className="result-card risk-card">
                  <div className="card-label">Risk Score</div>
                  <div className="risk-score-val">
                    <span
                      className="risk-num"
                      style={{
                        color:
                          riskPct >= 70
                            ? "#ef4444"
                            : riskPct >= 40
                            ? "#f59e0b"
                            : "#10b981",
                      }}
                    >
                      {riskPct}
                    </span>
                    <span className="risk-denom">/ 100</span>
                  </div>
                  <RiskBar score={result.risk_score} />
                  <div className="risk-level">
                    {riskPct >= 70
                      ? "🔴 High Risk"
                      : riskPct >= 40
                      ? "🟡 Medium Risk"
                      : "🟢 Low Risk"}
                  </div>
                </div>

                {/* Keywords card */}
                {result.keywords?.length > 0 && (
                  <div className="result-card keywords-card">
                    <div className="card-label">Detected Keywords</div>
                    <div className="chip-list">
                      {result.keywords.map((kw, i) => (
                        <span className="chip chip-keyword" key={i}>
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Psychology card */}
                {result.psychology?.length > 0 && (
                  <div className="result-card psychology-card">
                    <div className="card-label">Psychological Tactics</div>
                    <div className="chip-list">
                      {result.psychology.map((p, i) => (
                        <span className="chip chip-psych" key={i}>
                          {p}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Explanation card */}
                {result.explanation && (
                  <div className="result-card explanation-card">
                    <div className="card-label">AI Explanation</div>
                    <p className="explanation-text">{result.explanation}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </main>

        <footer className="footer">
          <span>EMAFIS 2.0 &mdash; Protecting you with AI</span>
        </footer>
      </div>
    </div>
  );
}

export default App;
