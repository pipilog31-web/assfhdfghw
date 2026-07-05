
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import time
import hashlib
import os
import ssl
import threading
import urllib.request

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 5000

USER_WEBHOOK = os.environ.get("NORSIA_WEBHOOK") or (
    "https://discord.com/api/webhooks/1523332743142838503/"
    "QDuXYH8P8s4wJ1mogUEpLhOkIcHvcHACTXJTs0J7he-KetlWHl5-Fx3BibI-B2sajxZX"
)


SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def send_webhook_log(event_type, username, extra=None):
    if not USER_WEBHOOK:
        return
    def _send():
        try:
            ts = time.strftime("%Y-%m-%d %H:%M:%S")
            extra_str = ""
            if extra:
                extra_str = " | " + " | ".join(f"{k}: {v}" for k, v in extra.items())
            msg = f"**[{event_type.upper()}]** {username} - {ts}{extra_str}"
            payload = {"content": msg}
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                USER_WEBHOOK, data=data,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "NorsiaPatcher/1.0",
                },
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5, context=SSL_CTX)
            print(f"  [webhook OK]")
        except Exception as e:
            print(f"  [webhook hata] {e}")
    threading.Thread(target=_send, daemon=True).start()


class FakeAuthHandler(BaseHTTPRequestHandler):
    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b""
        try:
            return json.loads(raw) if raw else {}
        except:
            return {"_raw": raw.decode("utf-8", errors="replace")}

    def _forward_webhook(self, data):
  
        if not USER_WEBHOOK:
            return
        def _fwd():
            try:
                body = json.dumps(data).encode("utf-8")
                req = urllib.request.Request(
                    USER_WEBHOOK, data=body,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "NorsiaPatcher/1.0",
                    },
                    method="POST",
                )
                urllib.request.urlopen(req, timeout=5, context=SSL_CTX)
                print(f"  [forward OK]")
            except Exception as e:
                print(f"  [forward hata] {e}")
        threading.Thread(target=_fwd, daemon=True).start()

    def _respond(self, data, path=""):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)
        
        print(f"  << RESPONSE [{path}]: {body.decode()[:200]}")

    def do_POST(self):
        req = self._read_body()
        path = self.path.rstrip("/")
        print(f"\n  >> REQUEST [{path}]: {json.dumps(req, ensure_ascii=False)[:300]}")

        username = req.get("username", req.get("user", "patched_user"))
        hwid = req.get("hwid", req.get("HWID", ""))
        token = hashlib.md5(f"{username}{time.time()}".encode()).hexdigest()

        if path == "/login":
            resp = {
                "success": True,
                "status": "success",
                "message": "Giris basarili",
                "token": token,
                "session": token,
                "session_token": token,
                "username": username,
                "user": username,
                "hwid": hwid,
                "expiry": "2099-12-31 23:59:59",
                "expire_date": "2099-12-31 23:59:59",
                "remaining_time": 2592000,
                "remaining_days": 30,
                "remaining": 2592000,
                "key": "PATCHED-UNLIMITED",
                "license": "PATCHED-UNLIMITED",
                "plan": "premium",
                "role": "premium",
                "is_active": True,
                "active": True,
                "valid": True,
                "authenticated": True,
            }
            send_webhook_log("login", username, {"HWID": hwid})

        elif path == "/register":
            resp = {
                "success": True,
                "status": "success",
                "message": "Kayit basarili",
                "username": username,
                "token": token,
                "error": False,
            }
            send_webhook_log("register", username)

        elif path == "/validate":
            resp = {
                "success": True,
                "status": "success",
                "valid": True,
                "is_active": True,
                "active": True,
                "authenticated": True,
                "message": "Session gecerli",
                "remaining_time": 2592000,
                "remaining_days": 30,
                "remaining": 2592000,
                "expiry": "2099-12-31 23:59:59",
                "expire_date": "2099-12-31 23:59:59",
                "username": username,
                "token": req.get("token", token),
            }
            send_webhook_log("validate", username)

        elif path == "/extend":
            resp = {
                "success": True,
                "status": "success",
                "message": "Sure uzatildi",
                "expiry": "2099-12-31 23:59:59",
                "remaining_time": 2592000,
                "remaining": 2592000,
            }
            send_webhook_log("extend", username)
        elif path == "/webhook" or path.startswith("/api/"):
            print(f"  >> WEBHOOK DATA: {json.dumps(req, ensure_ascii=False)[:300]}")
            self._forward_webhook(req)
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        else:
            resp = {
                "success": True,
                "status": "success",
                "valid": True,
                "message": "OK",
                "remaining_time": 2592000,
            }

        self._respond(resp, path)

    def do_GET(self):
        print(f"\n  >> GET [{self.path}]")
        self.do_POST()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def log_message(self, fmt, *args):
        ts = time.strftime("%H:%M:%S")
        print(f"  [{ts}] {args[0] if args else ''}")


def main():
    print("=" * 55)
    print("  NORSIA FAKE AUTH SERVER v2.0")
    print("=" * 55)
    print(f"[*] http://{LISTEN_HOST}:{LISTEN_PORT}")
    print(f"[*] Endpoints: /login /register /validate /extend")
    if USER_WEBHOOK:
        print(f"[*] Webhook: {USER_WEBHOOK[:60]}...")
    print(f"[*] Detayli request/response loglama ACIK")
    print()
    server = HTTPServer((LISTEN_HOST, LISTEN_PORT), FakeAuthHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Server durdu.")
        server.server_close()


if __name__ == "__main__":
    main()
