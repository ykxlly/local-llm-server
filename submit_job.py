#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
submit_job.py — hiroto-1 のローカルLLMワーカーに仕事を投げる道具 (VM側)

使い方:
  python3 submit_job.py "分類して: ..."                # 投げるだけ
  python3 submit_job.py "要約して: ..." --wait         # 結果が返るまで待つ
  python3 submit_job.py --file prompt.txt --wait       # ファイルから読む
  python3 submit_job.py "..." --model llama3.2:3b --wait

仕事は PC の C:\\Users\\krin6\\local-llm-worker\\queue に置かれ、
結果は done\\<id>.result.json に書かれる。
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PC = "krin6@100.117.52.72"
SSH_OPTS = [
    "-i", "/home/hatch/.ssh/id_ed25519",
    "-o", "IdentitiesOnly=yes",
    "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts_hiroto",
    "-o", "ProxyCommand=python3 /home/hatch/workspace/tools/ts_proxy.py %h %p",
    "-o", "ConnectTimeout=15",
]
REMOTE_BASE = "local-llm-worker"


def scp_to(local: Path, remote: str) -> bool:
    r = subprocess.run(
        ["scp", *SSH_OPTS, str(local), f"{PC}:{remote}"],
        capture_output=True, text=True, timeout=120)
    return r.returncode == 0


def scp_from(remote: str, local: Path) -> bool:
    r = subprocess.run(
        ["scp", *SSH_OPTS, f"{PC}:{remote}", str(local)],
        capture_output=True, text=True, timeout=120)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?", help="プロンプト文字列")
    ap.add_argument("--file", help="プロンプトを読み込むファイル")
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--wait", action="store_true", help="結果が返るまで待つ")
    ap.add_argument("--timeout", type=int, default=900, help="--wait の上限秒")
    args = ap.parse_args()

    if args.file:
        prompt = Path(args.file).read_text(encoding="utf-8")
    elif args.prompt:
        prompt = args.prompt
    else:
        ap.error("プロンプトか --file が必要です")

    job_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    job = {"id": job_id, "prompt": prompt, "model": args.model}
    tmp = Path(f"/tmp/llmjob-{job_id}.json")
    tmp.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")

    if not scp_to(tmp, f"{REMOTE_BASE}/queue/{job_id}.json"):
        print("送信に失敗しました (PC が起きているか確認してください)")
        sys.exit(1)
    print(f"投入しました: job {job_id} (model={args.model})")

    if not args.wait:
        return

    result_local = Path(f"/tmp/llmjob-{job_id}.result.json")
    deadline = time.time() + args.timeout
    while time.time() < deadline:
        time.sleep(10)
        if scp_from(f"{REMOTE_BASE}/done/{job_id}.result.json", result_local):
            data = json.loads(result_local.read_text(encoding="utf-8"))
            print(f"--- 結果 ({data.get('seconds')}秒, {data.get('model')}) ---")
            print(data.get("response", ""))
            return
    print(f"{args.timeout}秒待っても結果が返りませんでした。job {job_id} はキューに残っています。")
    sys.exit(2)


if __name__ == "__main__":
    main()
