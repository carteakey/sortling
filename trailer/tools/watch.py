#!/usr/bin/env python3
"""Ask a Gemini model (AI Studio) to watch a review copy. usage: watch.py video.mp4 "question" """
import base64, os, sys
os.environ.setdefault("GEMINI_BACKEND", "studio")
sys.path.insert(0, os.path.expanduser(os.environ.get("K2", "~/repos/k-squared")))
from shared import gemini_api, models
f, q = sys.argv[1], sys.argv[2]
body = {"contents": [{"parts": [{"inlineData": {"mimeType": "video/mp4", "data": base64.b64encode(open(f, "rb").read()).decode()}}, {"text": q}]}],
        "generationConfig": {"mediaResolution": "MEDIA_RESOLUTION_HIGH"}}
for m in models.FALLBACK:
    try:
        d = gemini_api.generate(m, body, timeout=600)
        print(f"[{m}]\n" + "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])); break
    except Exception as e:
        print(f"[{m}] {str(e)[:200]}", file=sys.stderr)
