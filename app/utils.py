from app.model_loader import model, vectorizer
import re
from urllib.parse import urlparse

def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    return text

def predict_message(text):
    cleaned = clean_text(text)
    vectorized = vectorizer.transform([cleaned])
    
    prediction = model.predict(vectorized)[0]
    probability = model.predict_proba(vectorized)[0].max() * 100
    
    return {
        "prediction": str(prediction),
        "confidence": float(probability)
    }

def extract_features(text):
    text = text.lower()
    
    urgency_words = ["urgent", "now", "immediately", "verify", "click"]
    reward_words = ["win", "won", "prize", "free", "reward"]
    threat_words = ["blocked", "suspend", "account", "limited"]
    
    keywords = []
    
    for word in urgency_words + reward_words + threat_words:
        if word in text:
            keywords.append(word)
    
    return {
        "keywords": keywords,
        "keyword_count": len(keywords)
    }

def detect_psychology(text):
    text = text.lower()
    
    emotions = []
    
    if any(word in text for word in ["urgent", "now", "immediately"]):
        emotions.append("Fear/Urgency")
    
    if any(word in text for word in ["win", "won", "prize", "free"]):
        emotions.append("Greed")
    
    if any(word in text for word in ["bank", "account", "verify"]):
        emotions.append("Authority/Trust")
    
    return emotions


def analyze_url(url):
    risk_score = 0
    reasons = []
    
    parsed = urlparse(url)
    
    if parsed.scheme != "https":
        risk_score += 30
        reasons.append("Uses insecure HTTP")
    
    suspicious_domains = ["bit.ly", "tinyurl", "shorturl"]
    
    if any(domain in url for domain in suspicious_domains):
        risk_score += 40
        reasons.append("Uses URL shortener")
    
    if len(url) > 50:
        risk_score += 10
        reasons.append("URL is unusually long")
    
    return {
        "risk_score": risk_score,
        "reasons": reasons
    }


def generate_explanation(text):
    features = extract_features(text)
    psychology = detect_psychology(text)
    
    reasons = []
    
    if features["keyword_count"] > 0:
        reasons.append(f"Suspicious keywords detected: {', '.join(features['keywords'])}")
    
    if "Greed" in psychology:
        reasons.append("Message tries to lure you with rewards")
    
    if "Fear/Urgency" in psychology:
        reasons.append("Message creates urgency to pressure you")
    
    if "Authority/Trust" in psychology:
        reasons.append("Message pretends to be from an authority")
    
    if not reasons:
        reasons.append("No strong scam signals detected")
    
    return "This message is likely a scam because:\n- " + "\n- ".join(reasons)


def analyze_input(input_type, data):
    
    if input_type == "text":
        prediction = predict_message(data)
        features = extract_features(data)
        psychology = detect_psychology(data)
        explanation = generate_explanation(data)
        
        return {
            "prediction": prediction["prediction"],
            "risk_score": prediction["confidence"],
            "keywords": features["keywords"],
            "psychology": psychology,
            "explanation": explanation,
            "advice": "Avoid clicking links or sharing personal information."
        }
    
    elif input_type == "url":
        url_result = analyze_url(data)
        
        return {
            "prediction": "Scam" if url_result["risk_score"] > 50 else "Safe",
            "risk_score": url_result["risk_score"],
            "keywords": [],
            "psychology": [],
            "explanation": ", ".join(url_result["reasons"]),
            "advice": "Do not open suspicious links."
        }
    
    else:
        return {"error": "Invalid input type"}