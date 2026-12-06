# -*- coding: utf-8 -*-
"""bench.py - PC上で直接 Ollama を叩くベンチマーク (トンネル誤差なし)
A: 1件ずつ (既定設定) / B: 1件ずつ (調整: 出力短く・ctx小さく・temp0) / C: 6件まとめて1リクエスト
"""
import json
import time
import urllib.request

URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5:7b"
ITEMS = [
    "今日のライブは最高だった",
    "電車が遅れて会議に遅刻した",
    "明日は9時に集合です",
    "このアプリ、通知が多すぎて困る",
    "新しい靴を買って嬉しい",
    "レポートの締切は金曜日です",
]
INSTR = "次の文を『ポジティブ』『ネガティブ』『中立』のどれか1つに分類し、ラベルだけを答えてください。文: "


def gen(prompt, options=None):
    body = {"model": MODEL, "prompt": prompt, "stream": False}
    if options:
        body["options"] = options
    t = time.time()
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.loads(r.read().decode("utf-8"))
    return d, time.time() - t


def summarize(tag, rows):
    wall = sum(w for _, w in rows)
    ev = sum(d["eval_count"] for d, _ in rows)
    ed = sum(d["eval_duration"] for d, _ in rows) / 1e9
    print(f"{tag}: wall={wall:.1f}s tokens={ev} gen_speed={ev/ed:.1f} tok/s", flush=True)


print("warmup...", flush=True)
gen(INSTR + ITEMS[0])
print("warmup done", flush=True)

rows_a = [gen(INSTR + it) for it in ITEMS]
summarize("A individual default", rows_a)

tuned = {"temperature": 0, "num_predict": 16, "num_ctx": 1024}
rows_b = [gen(INSTR + it, tuned) for it in ITEMS]
summarize("B individual tuned  ", rows_b)

batch_prompt = (
    "次の6つの文をそれぞれ『ポジティブ』『ネガティブ』『中立』に分類し、"
    "1行に1つ、番号とラベルだけを答えてください。\n"
    + "\n".join(f"{i+1}. {it}" for i, it in enumerate(ITEMS))
)
d, w = gen(batch_prompt, {"temperature": 0, "num_predict": 128, "num_ctx": 2048})
print(f"C batch x6 in 1 req : wall={w:.1f}s tokens={d['eval_count']} "
      f"gen_speed={d['eval_count']/(d['eval_duration']/1e9):.1f} tok/s", flush=True)
print("C response:", d["response"].replace("\n", " | "), flush=True)
print("A responses:", " | ".join(r[0]["response"].strip() for r in rows_a), flush=True)
print("B responses:", " | ".join(r[0]["response"].strip() for r in rows_b), flush=True)
