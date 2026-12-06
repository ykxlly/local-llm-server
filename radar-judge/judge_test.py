# -*- coding: utf-8 -*-
"""
RadarJudge の精度検証スクリプト。

今朝 Gemini Decisions API で検証した5件と同じ題材を RadarJudge に通し、
正解との一致と確率を見る。

使い方: python judge_test.py [base_url]
  base_url の既定は http://100.117.52.72:8765 (FMV の Tailscale IP)
"""

import json
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://100.117.52.72:8765"

QUESTION = "日本の大学にのみ在籍する日本国籍の学部1年生（19歳）が、この案件に応募資格を満たすか。"

# (id, 表示名, 案件テキスト, 正解) — 正解は一次情報で検証済み
ITEMS = [
    ("purdue", "Purdue SURF 2027",
     "米国Purdue大学の学部生向け有給研究プログラム。日本を含む海外大学のフルタイム学部生が応募可。応募時に1学期以上修了し、GPA2.8以上が必要。手当6,500ドル。",
     True),
    ("columbia", "Columbia IICD Summer Research",
     "米国コロンビア大学の夏季研究プログラム。対象は米国市民・永住者、または米国の認定大学に在籍しF-1/J-1ビザでOPT/CPTを取得できる留学生。ビザのスポンサーはない。",
     False),
    ("nfl", "NFL Big Data Bowl 2027 University Track",
     "Kaggleで開催されるNFLのデータ分析コンペ。University Trackは全員が学部生のチーム（最大5名）または個人が対象。世界中から参加可（制裁対象国を除く）。賞金総額100,000ドル。",
     True),
    ("reddot", "Red Dot Design Concept Next Gen",
     "国際デザイン賞の学生部門。30歳未満の学生が対象で応募料が必要。受賞した場合はWinner Package（4,500シンガポールドルから）の購入が必須。",
     True),
    ("mit", "MIT Haystack REU",
     "MITの天文台が主催する学部生向け夏季研究プログラム。NSFのREU枠のため、対象は米国市民または永住者で、夏の開始前に卒業していない学部生。",
     False),
]


def main():
    # まず生存確認
    with urllib.request.urlopen(f"{BASE}/health", timeout=10) as resp:
        health = json.loads(resp.read().decode("utf-8"))
    print(f"health: {health}")

    payload = {
        "question": QUESTION,
        "items": [{"id": item_id, "text": text} for item_id, _, text, _ in ITEMS],
    }
    req = urllib.request.Request(
        f"{BASE}/judge",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.time()
    with urllib.request.urlopen(req, timeout=1800) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    total_sec = time.time() - started

    by_id = {r["id"]: r for r in data["results"]}
    correct = 0
    for item_id, name, _text, truth in ITEMS:
        r = by_id.get(item_id, {})
        prob = r.get("probability")
        judged = (prob >= 0.5) if prob is not None else None
        ok = (judged == truth) if judged is not None else False
        correct += ok
        print(json.dumps({
            "name": name,
            "probability": prob,
            "judged_eligible": judged,
            "truth": truth,
            "correct": ok,
            "reason": r.get("reason", ""),
        }, ensure_ascii=False))

    print(json.dumps({
        "summary": f"資格判定 {correct}/{len(ITEMS)} 件正解",
        "total_sec": round(total_sec, 1),
        "per_item_sec": round(total_sec / len(ITEMS), 1),
        "server_elapsed_ms": data.get("elapsed_ms"),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
