"""Gemini connector (REST, stdlib only). Raises LLMUnavailable so callers can fall back to rule-based mode."""
import json, os, re, urllib.request, urllib.error

class LLMUnavailable(Exception): pass

def gemini_json(prompt, system="", timeout=30):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key: raise LLMUnavailable("GEMINI_API_KEY not set")
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}}
    if system: body["systemInstruction"] = {"parts": [{"text": system}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: data = json.loads(r.read())
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip())
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as e:
        raise LLMUnavailable(str(e))
