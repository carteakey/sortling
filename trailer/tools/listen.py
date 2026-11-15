#!/usr/bin/env python3
"""Ask a Gemini model (AI Studio, via k-squared's shared/gemini_api.py with GEMINI_BACKEND=studio) to listen to a take.
usage: K2=~/repos/k-squared listen.py take.wav "question" """
import base64, json, os, subprocess, sys, tempfile
os.environ.setdefault("GEMINI_BACKEND", "studio")
sys.path.insert(0, os.path.expanduser(os.environ.get("K2", "~/repos/k-squared")))
from shared import gemini_api, models
f, q = sys.argv[1], sys.argv[2]
with tempfile.NamedTemporaryFile(suffix=".mp3") as t:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-b:a", "128k", t.name], check=True)
    data = base64.b64encode(open(t.name, "rb").read()).decode()
body = {"contents": [{"parts": [{"inlineData": {"mimeType": "audio/mp3", "data": data}}, {"text": q}]}]}
for m in models.FALLBACK:
    try:
        d = gemini_api.generate(m, body, timeout=300)
        print(f"[{m}]\n" + "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])); break
    except Exception as e:
        print(f"[{m}] {str(e)[:160]}", file=sys.stderr)
