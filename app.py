#!/usr/bin/env python3
"""
TikTok Downloader — Railway App
"""

import os
import re
import uuid
import time
import threading
import subprocess
import logging
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template_string, after_this_request

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = Flask(__name__)

DOWNLOAD_DIR = Path("/tmp/tiktok_downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

# Jobs: {job_id: {status, progress, files, error}}
jobs = {}
jobs_lock = threading.Lock()


def clean_old_files():
    """Remove arquivos mais velhos que 30 minutos."""
    while True:
        time.sleep(300)
        now = time.time()
        for f in DOWNLOAD_DIR.glob("*"):
            try:
                if now - f.stat().st_mtime > 1800:
                    f.unlink()
            except Exception:
                pass


threading.Thread(target=clean_old_files, daemon=True).start()


def download_job(job_id: str, urls: list, quality: str):
    with jobs_lock:
        jobs[job_id] = {"status": "running", "total": len(urls), "done": 0, "files": [], "errors": []}

    for url in urls:
        out_template = str(DOWNLOAD_DIR / f"{job_id}_%(id)s.%(ext)s")

        if quality == "audio":
            fmt_args = ["-x", "--audio-format", "mp3"]
        elif quality == "low":
            fmt_args = ["-f", "worstvideo[ext=mp4]+worstaudio/worst[ext=mp4]/worst"]
        else:  # high (default)
            fmt_args = ["-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"]

        cmd = [
            "yt-dlp",
            *fmt_args,
            "--extractor-args", "tiktok:api_hostname=api22-normal-c-useast2a.tiktokv.com",
            "--no-overwrites",
            "--no-warnings",
            "-o", out_template,
            "--print", "after_move:filepath",
            url,
        ]

        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0:
                filepath = r.stdout.strip().split("\n")[-1]
                with jobs_lock:
                    jobs[job_id]["files"].append(filepath)
            else:
                with jobs_lock:
                    jobs[job_id]["errors"].append(url)
        except Exception as e:
            with jobs_lock:
                jobs[job_id]["errors"].append(url)

        with jobs_lock:
            jobs[job_id]["done"] += 1

    with jobs_lock:
        jobs[job_id]["status"] = "done"


HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>TikTok DL</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #0d0d0d;
      --card: #141414;
      --border: #222;
      --accent: #fe2c55;
      --accent2: #25f4ee;
      --text: #f5f5f5;
      --muted: #666;
    }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'DM Sans', sans-serif;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 60px 20px;
    }

    /* bg texture */
    body::before {
      content: '';
      position: fixed;
      inset: 0;
      background:
        radial-gradient(ellipse 70% 50% at 50% 0%, rgba(254,44,85,0.08) 0%, transparent 60%),
        radial-gradient(ellipse 50% 40% at 80% 100%, rgba(37,244,238,0.05) 0%, transparent 60%);
      pointer-events: none;
    }

    .wrap {
      position: relative;
      width: 100%;
      max-width: 680px;
    }

    /* Header */
    .header {
      text-align: center;
      margin-bottom: 48px;
      animation: fadeUp 0.6s ease both;
    }

    .logo-text {
      font-family: 'Bebas Neue', sans-serif;
      font-size: clamp(52px, 10vw, 80px);
      letter-spacing: 2px;
      line-height: 1;
      background: linear-gradient(135deg, #fff 0%, #fe2c55 60%, #25f4ee 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      background-clip: text;
    }

    .tagline {
      font-size: 14px;
      color: var(--muted);
      margin-top: 8px;
      letter-spacing: 0.5px;
    }

    /* Card */
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 32px;
      animation: fadeUp 0.6s 0.1s ease both;
    }

    /* Textarea */
    .url-input {
      width: 100%;
      background: #0d0d0d;
      border: 1px solid var(--border);
      border-radius: 12px;
      color: var(--text);
      font-family: 'DM Sans', sans-serif;
      font-size: 14px;
      padding: 14px 16px;
      resize: none;
      height: 120px;
      outline: none;
      transition: border-color 0.2s;
      line-height: 1.6;
    }
    .url-input:focus { border-color: rgba(254,44,85,0.5); }
    .url-input::placeholder { color: #333; }

    /* Quality selector */
    .quality-row {
      display: flex;
      gap: 8px;
      margin: 14px 0;
    }

    .q-btn {
      flex: 1;
      padding: 10px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: #0d0d0d;
      color: var(--muted);
      font-family: 'DM Sans', sans-serif;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.2s;
      text-align: center;
    }

    .q-btn:hover { border-color: #444; color: var(--text); }
    .q-btn.active {
      border-color: var(--accent);
      color: var(--accent);
      background: rgba(254,44,85,0.08);
    }

    /* Download button */
    .dl-btn {
      width: 100%;
      padding: 14px;
      border: none;
      border-radius: 12px;
      background: linear-gradient(135deg, var(--accent), #ff6b35);
      color: #fff;
      font-family: 'DM Sans', sans-serif;
      font-size: 15px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.2s;
      letter-spacing: 0.3px;
    }
    .dl-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 28px rgba(254,44,85,0.35); }
    .dl-btn:active { transform: translateY(0); }
    .dl-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; box-shadow: none; }

    /* Progress */
    .progress-wrap {
      margin-top: 24px;
      display: none;
    }

    .progress-wrap.show { display: block; }

    .progress-label {
      font-size: 13px;
      color: var(--muted);
      margin-bottom: 8px;
      display: flex;
      justify-content: space-between;
    }

    .progress-bar {
      height: 3px;
      background: #222;
      border-radius: 3px;
      overflow: hidden;
    }

    .progress-fill {
      height: 100%;
      background: linear-gradient(90deg, var(--accent), var(--accent2));
      border-radius: 3px;
      transition: width 0.4s ease;
      width: 0%;
    }

    /* Results */
    .results {
      margin-top: 20px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    .result-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: #0d0d0d;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 16px;
      animation: fadeUp 0.3s ease both;
    }

    .result-name {
      font-size: 13px;
      color: var(--text);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      flex: 1;
      margin-right: 12px;
    }

    .result-dl {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(254,44,85,0.1);
      border: 1px solid rgba(254,44,85,0.3);
      color: var(--accent);
      padding: 6px 14px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 500;
      text-decoration: none;
      transition: all 0.2s;
      white-space: nowrap;
      cursor: pointer;
      flex-shrink: 0;
    }
    .result-dl:hover { background: rgba(254,44,85,0.2); }

    .result-error {
      font-size: 13px;
      color: #ff4444;
    }

    /* hint */
    .hint {
      font-size: 12px;
      color: #333;
      margin-top: 10px;
      text-align: center;
    }

    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(16px); }
      to { opacity: 1; transform: translateY(0); }
    }

    @media (max-width: 480px) {
      .card { padding: 20px; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <div class="logo-text">TIKTOK DL</div>
      <div class="tagline">sem marca d'água · alta qualidade · uso pessoal</div>
    </div>

    <div class="card">
      <textarea
        class="url-input"
        id="urlInput"
        placeholder="Cole aqui os links do TikTok&#10;Um por linha&#10;&#10;https://vt.tiktok.com/..."
      ></textarea>

      <div class="quality-row">
        <button class="q-btn active" data-q="high" onclick="setQuality(this)">⭐ Alta qualidade</button>
        <button class="q-btn" data-q="low" onclick="setQuality(this)">📱 Baixa qualidade</button>
        <button class="q-btn" data-q="audio" onclick="setQuality(this)">🎵 Só áudio (MP3)</button>
      </div>

      <button class="dl-btn" id="dlBtn" onclick="startDownload()">
        ⬇️ Baixar vídeos
      </button>

      <div class="progress-wrap" id="progressWrap">
        <div class="progress-label">
          <span id="progressText">Processando...</span>
          <span id="progressCount"></span>
        </div>
        <div class="progress-bar">
          <div class="progress-fill" id="progressFill"></div>
        </div>
      </div>

      <div class="results" id="results"></div>

      <div class="hint">Os arquivos ficam disponíveis por 30 minutos após o download</div>
    </div>
  </div>

  <script>
    let quality = 'high';
    let polling = null;

    function setQuality(el) {
      document.querySelectorAll('.q-btn').forEach(b => b.classList.remove('active'));
      el.classList.add('active');
      quality = el.dataset.q;
    }

    async function startDownload() {
      const raw = document.getElementById('urlInput').value.trim();
      if (!raw) return;

      const urls = raw.split('\n').map(u => u.trim()).filter(u => u.length > 5);
      if (!urls.length) return;

      const btn = document.getElementById('dlBtn');
      btn.disabled = true;
      btn.textContent = '⏳ Iniciando...';

      document.getElementById('results').innerHTML = '';
      document.getElementById('progressWrap').classList.add('show');
      document.getElementById('progressFill').style.width = '0%';
      document.getElementById('progressText').textContent = 'Iniciando download...';
      document.getElementById('progressCount').textContent = '';

      try {
        const r = await fetch('/download', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ urls, quality }),
        });
        const data = await r.json();
        pollJob(data.job_id, urls.length);
      } catch (e) {
        btn.disabled = false;
        btn.textContent = '⬇️ Baixar vídeos';
        alert('Erro ao conectar com o servidor!');
      }
    }

    function pollJob(jobId, total) {
      polling = setInterval(async () => {
        try {
          const r = await fetch(`/status/${jobId}`);
          const data = await r.json();

          const pct = total > 0 ? Math.round((data.done / total) * 100) : 0;
          document.getElementById('progressFill').style.width = pct + '%';
          document.getElementById('progressCount').textContent = `${data.done}/${total}`;
          document.getElementById('progressText').textContent =
            data.status === 'done' ? 'Concluído!' : `Baixando ${data.done + 1} de ${total}...`;

          if (data.status === 'done') {
            clearInterval(polling);
            showResults(jobId, data);

            const btn = document.getElementById('dlBtn');
            btn.disabled = false;
            btn.textContent = '⬇️ Baixar vídeos';
          }
        } catch (e) {
          clearInterval(polling);
        }
      }, 1500);
    }

    function showResults(jobId, data) {
      const el = document.getElementById('results');
      let html = '';

      data.files.forEach((filepath, i) => {
        const filename = filepath.split('/').pop() || filepath.split('\\').pop();
        const short = filename.length > 50 ? filename.substring(0, 50) + '...' : filename;
        html += `
          <div class="result-item" style="animation-delay:${i * 0.05}s">
            <div class="result-name" title="${filename}">✅ ${short}</div>
            <a class="result-dl" href="/download-file/${jobId}/${encodeURIComponent(filename)}">
              ⬇ Salvar
            </a>
          </div>`;
      });

      data.errors.forEach((url, i) => {
        html += `
          <div class="result-item" style="animation-delay:${(data.files.length + i) * 0.05}s">
            <div class="result-error">❌ Falhou: ${url}</div>
          </div>`;
      });

      el.innerHTML = html;
    }
  </script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/download", methods=["POST"])
def start_download():
    data = request.json
    urls = data.get("urls", [])
    quality = data.get("quality", "high")

    if not urls:
        return jsonify({"error": "no urls"}), 400

    job_id = str(uuid.uuid4())[:8]
    t = threading.Thread(target=download_job, args=(job_id, urls, quality), daemon=True)
    t.start()

    return jsonify({"job_id": job_id})


@app.route("/status/<job_id>")
def job_status(job_id):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "not found"}), 404
    return jsonify(job)


@app.route("/download-file/<job_id>/<filename>")
def download_file(job_id, filename):
    # Security: only allow files that start with job_id
    safe_name = Path(filename).name
    if not safe_name.startswith(job_id):
        return "Forbidden", 403

    filepath = DOWNLOAD_DIR / safe_name
    if not filepath.exists():
        return "File not found", 404

    return send_file(str(filepath), as_attachment=True, download_name=safe_name)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5555))
    app.run(host="0.0.0.0", port=port)
