import React, { useState, useEffect } from "react";
import "./App.css";

const ICONS = {
  text: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="4 7 4 4 20 4 20 7" /><line x1="9" y1="20" x2="15" y2="20" /><line x1="12" y1="4" x2="12" y2="20" /></svg>,
  url: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10" /><line x1="2" y1="12" x2="22" y2="12" /><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" /></svg>,
  voice: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" /><path d="M19 10v2a7 7 0 0 1-14 0v-2" /><line x1="12" y1="19" x2="12" y2="23" /><line x1="8" y1="23" x2="16" y2="23" /></svg>,
  phone: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12 19.79 19.79 0 0 1 1.62 3.38 2 2 0 0 1 3.6 1.21h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.91 8.69a16 16 0 0 0 6 6l.46-.46a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 21 16.92z" /></svg>,
  sun: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="5" /><line x1="12" y1="1" x2="12" y2="3" /><line x1="12" y1="21" x2="12" y2="23" /><line x1="4.22" y1="4.22" x2="5.64" y2="5.64" /><line x1="18.36" y1="18.36" x2="19.78" y2="19.78" /><line x1="1" y1="12" x2="3" y2="12" /><line x1="21" y1="12" x2="23" y2="12" /><line x1="4.22" y1="19.78" x2="5.64" y2="18.36" /><line x1="18.36" y1="5.64" x2="19.78" y2="4.22" /></svg>,
  moon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" /></svg>,
  shield: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>,
  alert: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M10.29 3.86L1.82 18 22.18 18 13.71 3.86z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" /></svg>,
  check: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="20 6 9 17 4 12" /></svg>,
  upload: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" /></svg>,
};

const INPUT_TYPES = [
  { id: "text", label: "Text", icon: "text" },
  { id: "url", label: "URL", icon: "url" },
  { id: "voice", label: "Voice", icon: "voice" },
  { id: "phone", label: "Phone", icon: "phone" },
];

function RiskBar({ score }) {
  const pct = Math.min(100, Math.round(score || 0));
  const color = pct >= 70 ? "#ef4444" : pct >= 40 ? "#f59e0b" : "#10b981";
  return (
    <div className="risk-bar-track">
      <div className="risk-bar-fill" style={{ width: `${pct}%`, background: color }} />
    </div>
  );
}

function App() {
  const [dark, setDark] = useState(true);
  const [type, setType] = useState("text");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [riskScore, setRiskScore] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [error, setError] = useState(null);
  const [animIn, setAnimIn] = useState(false);
  const [voiceDrag, setVoiceDrag] = useState(false);

  useEffect(() => {
    document.body.setAttribute("data-theme", dark ? "dark" : "light");
  }, [dark]);

  const clearAnalysis = () => {
    setPrediction(null);
    setRiskScore(null);
    setExplanation(null);
  };

  /** Maps POST /analyze and POST /analyze-audio responses to UI state (snake_case or camelCase). */
  const applyAnalysisFromApi = (data) => {
    const pred = data.prediction ?? data.label ?? "";
    const raw =
      data.risk_score != null && data.risk_score !== ""
        ? data.risk_score
        : data.riskScore != null && data.riskScore !== ""
          ? data.riskScore
          : data.score;
    const risk = Number(raw);
    setPrediction(pred);
    setRiskScore(Number.isFinite(risk) ? risk : 0);
    setExplanation(data.explanation ?? "");
  };

  const analyze = async () => {
    if (!input.trim() && type !== "voice") return;
    setLoading(true);
    clearAnalysis();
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
      applyAnalysisFromApi(data);
      setTimeout(() => setAnimIn(true), 50);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleAudioUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setLoading(true);
    clearAnalysis();
    setError(null);
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch("http://127.0.0.1:8000/analyze-audio", { method: "POST", body: formData });
      if (!res.ok) throw new Error("Audio processing failed.");
      const data = await res.json();
      applyAnalysisFromApi(data);
      setTimeout(() => setAnimIn(true), 50);
    } catch (err) { setError(err.message); }
    finally { setLoading(false); }
  };

  const isScam = prediction?.toLowerCase().includes("scam");
  const riskPct = Math.min(100, Math.round(riskScore ?? 0));

  return (
    <div className="app-root">
      <div className="orb orb-1" /><div className="orb orb-2" /><div className="orb orb-3" />
      <div className="container">
        <header className="header">
          <div className="logo">
            <span className="logo-icon">{ICONS.shield}</span>
            <div>
              <h1 className="logo-title">EMAFIS <span className="logo-ver">2.0</span></h1>
              <p className="logo-sub">AI-Powered Scam Detection Engine</p>
            </div>
          </div>
          <button className="theme-toggle" onClick={() => setDark(!dark)}>
            <span className="theme-icon">{dark ? ICONS.sun : ICONS.moon}</span>
            <span className="theme-label">{dark ? "Light" : "Dark"}</span>
          </button>
        </header>

        <main className="main-card">
          <div className="type-tabs">
            {INPUT_TYPES.map((t) => (
              <button key={t.id} className={`type-btn ${type === t.id ? "active" : ""}`} onClick={() => { setType(t.id); setInput(""); clearAnalysis(); }}>
                <span className="type-btn-icon">{ICONS[t.icon]}</span>
                {t.label}
              </button>
            ))}
          </div>

          <div className="input-group">
            {type === "voice" ? (
              <div className="input-wrapper voice-input-wrapper">
                <span className="input-prefix-icon">{ICONS.voice}</span>
                <div className="voice-drop-card">
                  <input type="file" id="audio-up" accept="audio/*" onChange={handleAudioUpload} className="voice-file-input" />
                  <div
                    className={`voice-drop-zone ${voiceDrag ? "dragging" : ""}`}
                    onDragOver={(e) => {
                      e.preventDefault();
                      e.dataTransfer.dropEffect = "copy";
                    }}
                    onDragEnter={(e) => {
                      e.preventDefault();
                      setVoiceDrag(true);
                    }}
                    onDragLeave={(e) => {
                      if (!e.currentTarget.contains(e.relatedTarget)) setVoiceDrag(false);
                    }}
                    onDrop={(e) => {
                      e.preventDefault();
                      setVoiceDrag(false);
                      const files = e.dataTransfer?.files;
                      if (files?.length) handleAudioUpload({ target: { files } });
                    }}
                  >
                    <label htmlFor="audio-up" className="voice-drop-inner">
                      <span className="voice-drop-icon">{ICONS.upload}</span>
                      <span className="voice-drop-title">
                        {loading ? "Analyzing…" : "Drag and drop your .wav file here"}
                      </span>
                      <span className="voice-drop-hint">Accepted: audio files (e.g. .wav)</span>
                      <span className="voice-browse-btn">Browse Files</span>
                    </label>
                  </div>
                </div>
              </div>
            ) : (
              <div className="input-wrapper">
                <span className="input-prefix-icon">{ICONS[type]}</span>
                <input
                  className="main-input single-line"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder={
                    type === "phone"
                      ? '{"caller_type":"Unknown","call_frequency":5,"call_time":"night"}'
                      : `Enter ${type} here...`
                  }
                />
                <button className="analyze-btn" onClick={analyze} disabled={loading || !input.trim()}>Analyze</button>
              </div>
            )}
          </div>

          {error && <div className="error-banner">{error}</div>}

          {prediction !== null && riskScore !== null && !loading && (
            <div className={`results ${animIn ? "results-visible" : ""}`}>
              <div className="results-grid">
                <div className={`result-card prediction-card ${isScam ? "scam" : "safe"}`}>
                  <div className="card-label">Prediction</div>
                  <div className="prediction-badge">
                    <span className="pred-icon">{isScam ? ICONS.alert : ICONS.check}</span>
                    <span className="pred-text">{prediction}</span>
                  </div>
                </div>

                <div className="result-card risk-card">
                  <div className="card-label">Risk Score</div>
                  <div className="risk-score-val">
                    <span className="risk-num">{riskPct}</span>
                    <span className="risk-denom">/ 100</span>
                  </div>
                  <RiskBar score={riskPct} />
                </div>
              </div>

              {explanation ? (
                <div className="result-card explanation-card">
                  <div className="card-label">AI Explanation</div>
                  <p className="explanation-text">{explanation}</p>
                </div>
              ) : null}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;