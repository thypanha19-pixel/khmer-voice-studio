from http.server import BaseHTTPRequestHandler
import asyncio, hmac, json, os
import edge_tts

VOICES = {"female": "km-KH-SreymomNeural", "male": "km-KH-PisethNeural"}

async def speak(text, voice, rate):
    audio = b""
    async for c in edge_tts.Communicate(text, voice, rate=f"{rate:+d}%").stream():
        if c["type"] == "audio":
            audio += c["data"]
    return audio

class handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    def fail(self, code, msg):
        self.reply(code, json.dumps({"error": msg}).encode())

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 20_000:
                return self.fail(413, "អត្ថបទវែងពេក")
            req = json.loads(self.rfile.read(n))
            pw = os.environ.get("APP_PASSWORD", "")
            if not pw or not hmac.compare_digest(pw.encode(), str(req.get("password", "")).encode()):
                return self.fail(401, "ពាក្យសម្ងាត់មិនត្រឹមត្រូវ")
            text = str(req["text"]).strip()
            if not text or len(text) > 1200:
                return self.fail(400, "ប្រវែងអត្ថបទមិនត្រឹមត្រូវ")
            rate = max(-50, min(50, int(req.get("rate", 0))))
            voice = VOICES.get(req.get("voice"), VOICES["female"])
            self.reply(200, asyncio.run(speak(text, voice, rate)), "audio/mpeg")
        except Exception as e:
            self.fail(502, f"បង្កើតសម្លេងមិនបាន: {type(e).__name__}")
