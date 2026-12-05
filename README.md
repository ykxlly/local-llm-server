# ローカルLLM常駐サーバー (hiroto-1)

2026-12-05 構築・検証完了。

## 構成

- PC: HIROTO (hiroto-1)、Core i5-1335U / RAM 16GB / Intel Iris Xe (内蔵のみ、CPU推論)
- Tailscale IP: 100.117.52.72
- Ollama 0.40.21、`ollama serve` が `0.0.0.0:11434` で待受け
- エンドポイント: `http://100.117.52.72:11434` (Tailscale 経由でのみ到達可能)

## セキュリティ

- Windows Firewall ルール「Ollama Tailscale Only」: TCP 11434 をリモート 100.64.0.0/10 (Tailscale 帯域) からのみ許可
- 家の LAN やインターネットには開いていない

## 自動起動と電源

- スケジュールタスク `OllamaServer`: ログオン時に `ollama serve` を起動、失敗時は1分間隔で3回まで再起動、バッテリー駆動でも止めない
- トレイアプリ版 Ollama の自動起動 (Startup の Ollama.lnk) は競合防止のため `.disabled` に変更
- 電源: AC 時スリープなし・休止なし・蓋を閉じても何もしない (モニターは10分で消灯)
- 環境変数 (ユーザー): `OLLAMA_HOST=0.0.0.0:11434`、`OLLAMA_KEEP_ALIVE=30m`

## モデル (2026-12-05 時点)

| モデル | サイズ | 用途の目安 |
|---|---|---|
| qwen2.5:7b | 4.7GB | 本命。要約・ラベル付け・一般推論 |
| llama3.2:3b | 2.0GB | 軽い下働き、速さ優先 |
| qwen3:1.7b | 1.4GB | 最軽量の試行用 |
| gemma4:12b | 7.6GB | 品質優先だが遅い |
| gemma4:26b | 17GB | RAM 16GB を超えるため実用は厳しい |

## 実測 (2026-12-05 22:08〜22:11 JST、AC 給電中)

- 自動起動の実証: ollama プロセスを全停止 → タスク `OllamaServer` から起動 → Listen と API 応答を確認
- VM から Tailscale 越し `/api/tags`: 正常 (モデル一覧取得)
- VM から `/api/generate` (qwen2.5:7b): 「2+3は5です。」、初回はモデル読み込み込みで約56秒
- llama3.2:3b: 読み込み約14秒、生成 5.0 tok/s (CPU 推論としては想定内)

## 叩き方

- PC 本体: `http://127.0.0.1:11434/api/generate`
- iPhone など Tailscale 端末: `http://100.117.52.72:11434/api/generate`
- この VM からは直経路がないため、3130 プロキシへの CONNECT トンネル経由 (`curl --proxytunnel`) か、SSH 経由で叩く

## ラベル付けワーカー (2026-12-05 追加)

- PC 側: `C:\Users\krin6\local-llm-worker\` の `worker.py` が常駐し、`queue` フォルダを5秒ごとに監視
- 自動起動: スケジュールタスク `LocalLLMWorker` (ログオン時、OllamaServer と同じ設定)
- 仕事の形式: `.json` ({"prompt": ..., "model": ...}) か `.txt` (中身がプロンプト)
- 結果: `done\<名前>.result.json` (応答・モデル・所要秒・トークン数)。失敗3回で `failed` へ。Ollama 停止中は仕事を消さず再試行
- VM から投げる: `python3 ~/workspace/local-llm/submit_job.py "プロンプト" --wait` (オプション `--model`, `--file`)
- 実測 (2026-12-05): llama3.2:3b は 3.5秒だが感情分類を「中立」と誤判定、qwen2.5:7b は 50.8秒 (モデル切替込み) で正しく「ネガティブ」。ラベル付けの本番は 7b、速さ優先の下書きは 3b が目安

## 関連ファイル

- `setup_server.ps1` — 常駐化セットアップ (環境変数・ファイアウォール・電源・タスク)
- `verify_task.ps1` — タスク自動起動の検証
- `inspect.ps1` — 現状確認
- `colab_ollama_gpu.ipynb` — 重い処理を Colab T4 で回す場合のノートブック

## メモ

- Codex (codex exec) はサンドボックスでソケット作成が禁止されファイルも読み取り専用のため、SSH やネットワーク検証は Codex に委譲できない (2026-12-05 実証)。この種の作業はメインが直接行う。
