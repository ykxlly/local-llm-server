# -*- coding: utf-8 -*-
"""
local-llm-worker/worker.py

キュー (queue フォルダ) に入った仕事を順番に Ollama へ投げて、
結果を done フォルダに書く常駐ワーカー。

仕事の形式は2通り:
  1) .json ファイル  {"prompt": "...", "model": "qwen2.5:7b"}  (model は省略可)
  2) .txt ファイル   中身がそのままプロンプトになる

結果は done/<名前>.result.json に保存される。
失敗が3回続いた仕事は failed フォルダへ移す。
Ollama が落ちている間は、仕事を消さずに待って再試行する。
"""

import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

# ===== 設定 =====
BASE = Path(__file__).parent
QUEUE_DIR = BASE / "queue"
DONE_DIR = BASE / "done"
FAILED_DIR = BASE / "failed"
LOG_FILE = BASE / "worker.log"

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
DEFAULT_MODEL = "qwen2.5:7b"
POLL_SECONDS = 5          # キューを何秒ごとに見るか
TIMEOUT_SECONDS = 900     # 1回の生成の待ち時間の上限 (CPU推論は遅いので長め)
MAX_ATTEMPTS = 3          # 失敗が何回続いたら failed へ移すか

# 全リクエスト共通の設定 (2026-12-05 実測に基づく効率化)
# モデルや num_ctx が変わるたびに再読み込み (10秒以上) が走るので、
# 設定は全ジョブで統一し、モデルもなるべく1つに寄せるのが一番効く。
FIXED_OPTIONS = {"temperature": 0, "num_predict": 256, "num_ctx": 2048}
KEEP_ALIVE = "30m"        # 使ったモデルを30分メモリに残す


def log(message):
    """時刻つきでログファイルと画面に1行書く。"""
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}"
    print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def ask_ollama(prompt, model, extra_options=None):
    """Ollama に1回質問して、結果の dict を返す。"""
    options = dict(FIXED_OPTIONS)
    if extra_options:
        options.update(extra_options)
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": options,
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL, data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as res:
        return json.loads(res.read().decode("utf-8"))


def read_job(job_path):
    """仕事ファイルを読んで (prompt, model, options) を返す。"""
    if job_path.suffix == ".json":
        data = json.loads(job_path.read_text(encoding="utf-8"))
        return data["prompt"], data.get("model", DEFAULT_MODEL), data.get("options")
    # .txt は中身がそのままプロンプト
    return job_path.read_text(encoding="utf-8"), DEFAULT_MODEL, None


def peek_model(job_path):
    """並び替え用に、仕事のモデル名だけ先に読む (読めなければ既定モデル)。"""
    try:
        if job_path.suffix == ".json":
            data = json.loads(job_path.read_text(encoding="utf-8"))
            return data.get("model", DEFAULT_MODEL)
    except Exception:
        pass
    return DEFAULT_MODEL


def process(job_path, attempts):
    """仕事を1件処理する。成功したら True。"""
    prompt, model, extra_options = read_job(job_path)
    log(f"開始: {job_path.name} (model={model})")
    start = time.time()
    result = ask_ollama(prompt, model, extra_options)
    seconds = round(time.time() - start, 1)

    out = {
        "job": job_path.name,
        "model": model,
        "prompt": prompt,
        "response": result.get("response", ""),
        "eval_count": result.get("eval_count"),
        "seconds": seconds,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
    }
    out_path = DONE_DIR / (job_path.stem + ".result.json")
    out_path.write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    job_path.rename(DONE_DIR / job_path.name)  # 元の仕事も done に残す
    attempts.pop(job_path.name, None)
    log(f"完了: {job_path.name} ({seconds}秒)")
    return True


def main():
    for d in (QUEUE_DIR, DONE_DIR, FAILED_DIR):
        d.mkdir(exist_ok=True)
    log("ワーカー起動。キューを監視します。")
    attempts = {}  # 仕事名 -> 失敗回数

    while True:
        jobs = list(QUEUE_DIR.glob("*.json")) + list(QUEUE_DIR.glob("*.txt"))
        if not jobs:
            time.sleep(POLL_SECONDS)
            continue
        # 同じモデルの仕事を続けて処理する (モデルの入れ替えは再読み込みで高い)
        jobs.sort(key=lambda p: (peek_model(p), p.name))

        job_path = jobs[0]
        try:
            process(job_path, attempts)
        except urllib.error.URLError as e:
            # Ollama が起動していない等。仕事は消さず、少し待って再試行。
            log(f"接続できません ({e})。30秒待って再試行します。")
            time.sleep(30)
        except Exception as e:
            attempts[job_path.name] = attempts.get(job_path.name, 0) + 1
            log(f"失敗 {attempts[job_path.name]}回目: {job_path.name}: {e}")
            if attempts[job_path.name] >= MAX_ATTEMPTS:
                job_path.rename(FAILED_DIR / job_path.name)
                log(f"failed へ移動: {job_path.name}")
                attempts.pop(job_path.name, None)
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
