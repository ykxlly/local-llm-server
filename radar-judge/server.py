# -*- coding: utf-8 -*-
"""
機会レーダー一次仕分け API (RadarJudge)

案件テキストと質問を受け取り、ローカル LLM (Ollama の qwen2.5:7b) に
「質問への答えが Yes である確率」を判定させて返す、小さな HTTP API。

依存は Python 標準ライブラリのみ。

エンドポイント:
  GET  /health  -> {"status": "ok", "model": "qwen2.5:7b", "ollama": true/false}
  POST /judge   -> {"question": "...", "items": [{"id": "...", "text": "..."}]}
                   に対して {"results": [{"id", "probability", "reason"}], "elapsed_ms"}

環境変数:
  RADAR_JUDGE_HOST  バインド先 (既定 0.0.0.0)
  RADAR_JUDGE_PORT  ポート (既定 8765)
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Windows のコンソール/ログでも日本語が化けないようにする
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HOST = os.environ.get("RADAR_JUDGE_HOST", "0.0.0.0")
PORT = int(os.environ.get("RADAR_JUDGE_PORT", "8765"))
OLLAMA_BASE = "http://127.0.0.1:11434"
MODEL = "qwen2.5:7b"
OLLAMA_TIMEOUT = 300  # 秒。CPU 推論は遅いので長めに取る

# Ollama に返させる JSON の形
JUDGE_FORMAT = {
    "type": "object",
    "properties": {
        "probability": {"type": "number"},
        "reason": {"type": "string"},
    },
    "required": ["probability", "reason"],
}


LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server.log")


def log(message):
    """タイムスタンプ付きで標準出力と server.log の両方に書く。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{now}] {message}"
    print(line, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def build_prompt(question, text):
    """判定用のプロンプトを組み立てる。"""
    return (
        "あなたは応募案件の一次仕分け担当です。\n"
        "下の「案件」と「質問」を読み、質問への答えが Yes である確率を判定してください。\n\n"
        f"質問: {question}\n\n"
        f"案件: {text}\n\n"
        "確率の目安:\n"
        "- 条件を明確に満たすなら 0.9 以上\n"
        "- 満たす可能性が高いが一部不明なら 0.6〜0.8\n"
        "- 判断材料が乏しく五分五分なら 0.5 前後\n"
        "- 満たさない可能性が高いなら 0.2〜0.4\n"
        "- 条件に明確に反する (国籍・在籍などの制限に抵触) なら 0.1 以下\n\n"
        "probability (0.0〜1.0 の数値) と reason (日本語で1文、40文字以内) を JSON で返してください。"
    )


def call_ollama(prompt):
    """Ollama の /api/generate を呼び、(probability, reason) を返す。失敗時は例外。"""
    body = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": JUDGE_FORMAT,
        "options": {"temperature": 0, "num_predict": 300},
    }
    req = urllib.request.Request(
        f"{OLLAMA_BASE}/api/generate",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    # format を指定したので response は JSON 文字列のはず
    parsed = json.loads(data["response"])
    probability = float(parsed["probability"])
    probability = max(0.0, min(1.0, probability))  # 0.0〜1.0 にクランプ
    reason = str(parsed.get("reason", ""))[:120]
    return probability, reason


def judge_item(question, item):
    """1件を判定する。失敗しても例外にせず probability=None で返す。"""
    item_id = item.get("id", "")
    text = item.get("text", "")
    started = time.time()
    try:
        probability, reason = call_ollama(build_prompt(question, text))
        took = time.time() - started
        log(f"judge id={item_id} probability={probability} ({took:.1f}s)")
        return {"id": item_id, "probability": probability, "reason": reason}
    except Exception as error:
        took = time.time() - started
        log(f"judge id={item_id} ERROR {error} ({took:.1f}s)")
        return {"id": item_id, "probability": None, "reason": f"error: {error}"}


def check_ollama():
    """Ollama が生きているか /api/tags で確認する。"""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status == 200
    except Exception:
        return False


class Handler(BaseHTTPRequestHandler):
    # 既定のアクセスログは log() に任せるので黙らせる
    def log_message(self, format, *args):
        pass

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {
                "status": "ok",
                "model": MODEL,
                "ollama": check_ollama(),
            })
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/judge":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            request = json.loads(raw.decode("utf-8"))
            question = str(request["question"])
            items = request["items"]
            if not isinstance(items, list) or not items:
                raise ValueError("items must be a non-empty list")
        except Exception as error:
            self.send_json(400, {"error": f"bad request: {error}"})
            return

        log(f"/judge question={question[:40]}... items={len(items)}")
        started = time.time()
        results = [judge_item(question, item) for item in items]
        elapsed_ms = round((time.time() - started) * 1000, 1)
        self.send_json(200, {"results": results, "elapsed_ms": elapsed_ms})


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    log(f"RadarJudge started: http://{HOST}:{PORT} model={MODEL}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("stopped")


if __name__ == "__main__":
    main()
