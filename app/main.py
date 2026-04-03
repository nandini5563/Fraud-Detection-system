from fastapi import FastAPI, File, UploadFile, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import librosa
import io
import json
import numpy as np
import joblib
import os
import tempfile
import soundfile as sf
import speech_recognition as sr

app = FastAPI()

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Model Loading
model_path = "final_master_model.pkl"
model = None
if os.path.exists(model_path):
    try:
        model = joblib.load(model_path)
        print("✅ SUCCESS: Model loaded perfectly!")
    except Exception as e:
        print(f"❌ LOAD ERROR: {e}")
else:
    print(f"❌ ERROR: {model_path} NOT FOUND in app folder!")

# --- Leader requirement: multimodal keyword list (case-insensitive) ---
LEADER_SCAM_PHRASES = ["account blocked"]
LEADER_SCAM_WORDS = ["otp", "bank", "urgent", "kyc", "lottery", "winner", "verify"]

# --- Hybrid detection: high-risk phrases (text/url) ---
SCAM_PHRASES = [
    "account blocked",
    "account suspended",
    "account locked",
    "verify your identity",
    "verify your account",
    "unusual activity",
    "confirm your identity",
    "click here",
    "act now",
    "limited time",
    "wire transfer",
    "social security",
    "credit card",
    "tax refund",
    "package delivery",
    "delivery failed",
    "congratulations you",
    "you have won",
    "won a prize",
]

SCAM_KEYWORDS = [
    "lottery",
    "won",
    "winner",
    "urgent",
    "verify",
    "verification",
    "kyc",
    "prize",
    "bank",
    "official",
    "gift",
    "click",
    "otp",
    "password",
    "phishing",
    "malware",
    "bitcoin",
    "crypto",
    "refund",
    "inheritance",
    "irs",
    "fedex",
    "dhl",
    "suspended",
    "locked",
    "http",
    "https",
    "free money",
    "reward",
    "cash prize",
]

AUDIO_UNCERTAIN_LOW = 0.36
AUDIO_UNCERTAIN_HIGH = 0.64

# --- Speech-to-text ---
def transcribe_audio(file_path: str) -> str | None:
    """
    Transcribe a WAV (or mono PCM) file to text using SpeechRecognition (Google Web API).
    Returns None on failure.
    """
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(file_path) as source:
            audio = recognizer.record(source)
        text = recognizer.recognize_google(audio)
        return text if text else None
    except sr.UnknownValueError:
        print("Transcription: could not understand audio")
        return None
    except sr.RequestError as e:
        print(f"Transcription service error: {e}")
        return None
    except Exception as e:
        print(f"Transcription error: {e}")
        return None


def _write_temp_audio_file(audio_bytes: bytes, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        return tmp.name


def transcribe_uploaded_audio(audio_bytes: bytes, filename: str) -> str | None:
    """
    Save bytes to a temp file and run transcribe_audio.
    Tries .wav directly; on failure, pydub normalizes to WAV for other formats.
    """
    ext = os.path.splitext(filename or "")[1].lower() or ".wav"
    path = _write_temp_audio_file(audio_bytes, ext)
    wav_path = None
    try:
        text = transcribe_audio(path)
        if text:
            return text
        try:
            from pydub import AudioSegment

            fmt = ext.lstrip(".") or "wav"
            seg = AudioSegment.from_file(path, format=fmt)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as w:
                wav_path = w.name
            seg.export(wav_path, format="wav")
            return transcribe_audio(wav_path)
        except Exception as e:
            print(f"pydub normalize failed: {e}")
            return None
    finally:
        for p in (path, wav_path):
            if p and os.path.isfile(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass


def scan_leader_keywords(text: str) -> list[str]:
    """
    Leader keyword list. If any appear in text, multimodal rules treat as scam.
    Returns display labels e.g. ['OTP', 'Bank', 'account blocked'].
    """
    if not text:
        return []
    t = text.lower()
    hits: list[str] = []
    seen: set[str] = set()
    for phrase in sorted(LEADER_SCAM_PHRASES, key=len, reverse=True):
        if phrase in t and phrase not in seen:
            hits.append(phrase)
            seen.add(phrase)
    display_word = {
        "otp": "OTP",
        "bank": "Bank",
        "urgent": "Urgent",
        "kyc": "KYC",
        "lottery": "Lottery",
        "winner": "Winner",
        "verify": "Verify",
    }
    for w in LEADER_SCAM_WORDS:
        if w in t and w not in seen:
            hits.append(display_word.get(w, w.title()))
            seen.add(w)
    return hits


def find_scam_matches(text: str) -> list:
    if not text:
        return []
    t = text.lower()
    hits = []
    seen = set()
    for phrase in sorted(SCAM_PHRASES, key=len, reverse=True):
        if phrase in t and phrase not in seen:
            hits.append(phrase)
            seen.add(phrase)
    for kw in SCAM_KEYWORDS:
        if kw in t and kw not in seen:
            hits.append(kw)
            seen.add(kw)
    return hits


def keyword_risk_score(matches: list) -> float:
    if not matches:
        return 12.0
    base = 58.0 + min(38.0, len(matches) * 9.0 + sum(min(4, len(m) / 5) for m in matches))
    return float(min(100.0, base))


def apply_scam_risk_floor(is_scam: bool, risk: float) -> float:
    """Any scam detection must report risk > 85% per product requirement."""
    if not is_scam:
        return min(100.0, risk)
    return max(float(risk), 86.0)


def hybrid_text_result(input_text: str, input_type: str):
    matches = find_scam_matches(input_text)
    keyword_hit = len(matches) > 0
    kw_risk = keyword_risk_score(matches)
    is_scam = keyword_hit
    risk = apply_scam_risk_floor(is_scam, kw_risk if is_scam else 12.0)
    prediction = "Scam / High Risk" if is_scam else "Safe / Low Risk"

    if is_scam:
        preview = ", ".join(matches[:8])
        if len(matches) > 8:
            preview += "…"
        explanation = (
            f"Detected high-risk scam keywords/phrases: {preview}. "
            "Hybrid engine elevated risk based on lexical signals."
        )
    else:
        explanation = (
            f"No high-risk scam patterns matched for {input_type}. "
            "Content appears consistent with lower-risk messaging."
        )

    return prediction, round(risk, 2), explanation


def parse_phone_payload(data: str) -> dict:
    raw = (data or "").strip()
    if not raw:
        return {}
    if raw.startswith("{"):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    # Legacy CSV: Duration, Frequency, Reports — map to call_frequency if numeric
    parts = [p.strip() for p in raw.split(",")]
    out = {}
    if len(parts) >= 2:
        try:
            out["call_frequency"] = float(parts[1])
        except ValueError:
            pass
    return out


def phone_multimodal_result(payload: dict, raw_data: str) -> tuple[str, float, str]:
    """
    Phone tab: Unknown caller + (freq > 3 OR night) OR leader keywords in text → Scam.
    """
    caller = str(
        payload.get("caller_type")
        or payload.get("callerType")
        or ""
    ).strip()
    freq_raw = payload.get("call_frequency")
    if freq_raw is None:
        freq_raw = payload.get("callFrequency")
    try:
        call_frequency = float(freq_raw) if freq_raw is not None else 0.0
    except (TypeError, ValueError):
        call_frequency = 0.0

    call_time = str(
        payload.get("call_time") or payload.get("callTime") or ""
    ).strip().lower()

    text_for_scan = raw_data + " " + json.dumps(payload, default=str)
    leader_hits = scan_leader_keywords(text_for_scan)

    unknown_night_or_freq = (
        caller.lower() == "unknown"
        and (call_frequency > 3 or call_time == "night")
    )
    keyword_scam = len(leader_hits) > 0
    is_scam = unknown_night_or_freq or keyword_scam

    parts: list[str] = []
    if unknown_night_or_freq:
        if call_time == "night":
            parts.append("Suspicious night call from Unknown number")
        else:
            parts.append(
                f"Suspicious call pattern: Unknown caller with high frequency ({call_frequency})"
            )
    if keyword_scam:
        parts.append(f"Scam keywords detected: {', '.join(leader_hits)}")

    if is_scam:
        risk = apply_scam_risk_floor(True, 88.0)
        prediction = "Scam / High Risk"
        explanation = (
            " ".join(parts)
            if parts
            else "Multimodal phone analysis flagged scam indicators."
        )
    else:
        prediction = "Safe / Low Risk"
        risk = 12.0
        explanation = (
            "Caller metadata and keyword scan show no scam indicators "
            f"(caller_type={caller or 'n/a'}, frequency={call_frequency}, time={call_time or 'n/a'})."
        )

    return prediction, round(risk, 2), explanation


class InputData(BaseModel):
    type: str
    data: str = ""
    caller_type: str | None = None
    call_frequency: float | None = None
    call_time: str | None = None


@app.get("/")
def home():
    return {"status": "online"}


@app.post("/analyze")
async def analyze_general(data: InputData):
    try:
        if data.type == "phone":
            payload = parse_phone_payload(data.data)
            # Merge explicit body fields (if client sends them)
            if data.caller_type is not None:
                payload["caller_type"] = data.caller_type
            if data.call_frequency is not None:
                payload["call_frequency"] = data.call_frequency
            if data.call_time is not None:
                payload["call_time"] = data.call_time
            prediction, risk, explanation = phone_multimodal_result(payload, data.data or "")
        else:
            prediction, risk, explanation = hybrid_text_result(data.data or "", data.type)
        return {
            "prediction": prediction,
            "risk_score": risk,
            "explanation": explanation,
        }
    except Exception as e:
        print(f"🔴 Text Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def extract_audio_features(data_audio: np.ndarray, samplerate: int) -> list:
    mfcc = librosa.feature.mfcc(y=data_audio, sr=samplerate, n_mfcc=13)
    mfcc_scaled = np.mean(mfcc.T, axis=0)
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y=data_audio)))
    delta_mfcc = librosa.feature.delta(mfcc)
    delta_mean = float(np.mean(delta_mfcc))
    features = [float(x) for x in np.asarray(mfcc_scaled).reshape(-1)] + [zcr, delta_mean]
    return features


def ensure_feature_length(features: list, n_expected: int) -> list:
    out = [float(x) for x in features]
    while len(out) < n_expected:
        out.append(0.0)
    return out[:n_expected]


def hybrid_audio_result(
    filename: str,
    proba_scam: float,
    prediction_idx: int,
    transcript: str | None,
    leader_hits: list[str],
    hits_from_transcript: bool,
) -> tuple[str, float, str]:
    """RF + filename; leader keyword hits from transcription/filename override to Scam."""
    model_scam = int(prediction_idx) == 1
    safe_name = (filename or "").replace("_", " ").replace("-", " ")
    name_matches = find_scam_matches(safe_name)
    filename_scam = len(name_matches) > 0

    leader_scam = len(leader_hits) > 0
    uncertain = AUDIO_UNCERTAIN_LOW <= proba_scam <= AUDIO_UNCERTAIN_HIGH
    model_risk = float(proba_scam * 100.0)
    name_risk = keyword_risk_score(name_matches) if filename_scam else 0.0

    is_scam = leader_scam or model_scam or filename_scam
    risk = max(model_risk, name_risk)
    if uncertain and filename_scam:
        risk = min(100.0, max(risk, name_risk + 12.0))
    elif uncertain and not filename_scam:
        risk = min(100.0, model_risk + 6.0)

    if leader_scam:
        kw_str = ", ".join(leader_hits)
        if hits_from_transcript:
            explanation = f"Scam keywords detected in transcription: {kw_str}."
        elif transcript is None:
            explanation = (
                f"Scam keywords detected in file name (transcription unavailable): {kw_str}."
            )
        else:
            explanation = (
                f"Scam keywords detected in file name (no leader keywords in transcription): {kw_str}."
            )
        risk = apply_scam_risk_floor(True, max(risk, 88.0))
        prediction = "Scam / High Risk"
        if model_scam or (filename_scam and not hits_from_transcript):
            extra = []
            if model_scam:
                extra.append("Acoustic model also flagged suspicious patterns.")
            if filename_scam and not hits_from_transcript:
                extra.append(f"Additional lexical signals in file name: {', '.join(name_matches[:4])}.")
            if extra:
                explanation += " " + " ".join(extra)
        return prediction, round(risk, 2), explanation

    if is_scam:
        risk = apply_scam_risk_floor(True, max(risk, 55.0))
    else:
        risk = min(100.0, risk)

    if model_scam and filename_scam:
        explanation = (
            "AI model flagged suspicious voice patterns (acoustic features); "
            f"file name also matched high-risk terms: {', '.join(name_matches[:6])}"
            + ("…" if len(name_matches) > 6 else "")
        )
    elif filename_scam and not model_scam:
        explanation = (
            "Filename/metadata matched high-risk scam keywords "
            f"({', '.join(name_matches[:6])}{'…' if len(name_matches) > 6 else ''}). "
            + (
                "Acoustic model was less confident; lexical signal drove the alert."
                if uncertain or not model_scam
                else "Combined with acoustic analysis for hybrid scoring."
            )
        )
    elif model_scam:
        explanation = (
            "AI model flagged suspicious voice patterns based on MFCC, ZCR, and delta-MFCC features."
        )
    else:
        explanation = (
            "Voice analysis complete. No leader-list keywords in transcription or file name; "
            "acoustic model indicates lower risk for this clip."
        )

    prediction = "Scam / High Risk" if is_scam else "Safe / Low Risk"
    risk = apply_scam_risk_floor(is_scam, risk)
    return prediction, round(risk, 2), explanation


async def _analyze_audio_impl(file: UploadFile):
    try:
        audio_data = await file.read()
        data_audio, samplerate = sf.read(io.BytesIO(audio_data))

        if len(data_audio.shape) > 1:
            data_audio = np.mean(data_audio, axis=1)

        fname = file.filename or ""

        transcript = transcribe_uploaded_audio(audio_bytes=audio_data, filename=fname)
        leader_hits: list[str] = []
        hits_from_transcript = False
        if transcript:
            leader_hits = scan_leader_keywords(transcript)
            hits_from_transcript = len(leader_hits) > 0
        if not leader_hits:
            leader_hits = scan_leader_keywords(fname.replace("_", " ").replace("-", " "))

        features = extract_audio_features(data_audio, samplerate)
        n_expected = int(getattr(model, "n_features_in_", 15)) if model is not None else 15
        features = ensure_feature_length(features, n_expected)

        if model is not None:
            prediction_idx = int(model.predict([features])[0])
            proba_scam = float(model.predict_proba([features])[0][1])
            prediction, risk_score, explanation = hybrid_audio_result(
                fname,
                proba_scam,
                prediction_idx,
                transcript,
                leader_hits,
                hits_from_transcript,
            )
        else:
            if leader_hits:
                prediction = "Scam / High Risk"
                risk_score = apply_scam_risk_floor(True, 88.0)
                if transcript and hits_from_transcript:
                    src_note = "transcription"
                elif transcript is None:
                    src_note = "file name (transcription unavailable)"
                else:
                    src_note = "file name"
                explanation = (
                    f"Scam keywords detected ({src_note}): {', '.join(leader_hits)}. "
                    "Acoustic model unavailable; lexical multimodal result only."
                )
            else:
                prediction = "Safe / Low Risk"
                risk_score = 50.0
                explanation = (
                    "Model unavailable; no leader-list keywords in transcription or file name."
                )

        return {
            "prediction": prediction,
            "risk_score": float(risk_score),
            "explanation": explanation,
        }
    except Exception as e:
        print(f"🔴 Audio Error: {str(e)}")
        return {"prediction": "Error", "risk_score": 0.0, "explanation": str(e)}


@app.post("/analyze-audio")
async def analyze_audio(file: UploadFile = File(...)):
    return await _analyze_audio_impl(file)


@app.post("/analyze-voice")
async def analyze_voice(file: UploadFile = File(...)):
    return await _analyze_audio_impl(file)
