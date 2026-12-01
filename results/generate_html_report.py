#!/usr/bin/env python3
"""
Generates an interactive, self-contained HTML visual report for the Ray Serve Model Serving Benchmark.
Updated to ingest the verified Ray 2.60.0 rerun datasets:
- Phase 2 CPU Tabular: results/phase2-rerun-2026-11-18/raw_trials.json (31 trials, AWS EKS 1.34)
- Phase 3 GPU Embeddings: results/phase3-gpu-rerun-2026-11-19/phase3-raw.json (60 trials, NVIDIA L4)

Architecture & Features:
- Clean Vanilla CSS with automatic Dark/Light mode
- Summary KPI Cards (Ray 2.60 reruns)
- Interactive Plotly.js charts (Phase 2 CPU percentiles & transit, Phase 3 GPU throughput & latency curves)
- Client-side sortable data tables for all 31 CPU trials and 60 GPU trials
- Zero external data dependencies: strictly reads local verified rerun files.
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PHASE2_DATA_PATH = REPO_ROOT / "results" / "phase2-rerun-2026-11-18" / "raw_trials.json"
PHASE3_DATA_PATH = REPO_ROOT / "results" / "phase3-gpu-rerun-2026-11-19" / "phase3-raw.json"
REPORT_OUTPUT_PATH = REPO_ROOT / "results" / "report.html"
DOCS_OUTPUT_PATH = REPO_ROOT / "docs" / "report.html"

def median(lst):
    vals = sorted(lst)
    n = len(vals)
    return vals[n // 2] if n % 2 == 1 else (vals[n // 2 - 1] + vals[n // 2]) / 2.0

def load_data():
    with open(PHASE2_DATA_PATH, "r", encoding="utf-8") as f:
        p2_data = json.load(f)
    with open(PHASE3_DATA_PATH, "r", encoding="utf-8") as f:
        p3_data = json.load(f)
    return p2_data, p3_data

def build_html_report():
    p2_data, p3_data = load_data()
    p2_trials = p2_data["trials"]
    p3_trials = p3_data["trials"]

    # Phase 2 Arm Aggregates (Block 1 comparisons + Block 2 Python proxy)
    direct_b1 = [t for t in p2_trials if t["target_key"] == "direct" and t.get("block") == "block1"]
    ray_direct_b1 = [t for t in p2_trials if t["target_key"] == "ray_direct" and t.get("block") == "block1"]
    ray_ha_b1 = [t for t in p2_trials if t["target_key"] == "ray_haproxy" and t.get("block") == "block1"]
    ray_py_b2 = [t for t in p2_trials if t["target_key"] == "ray_python" and t.get("block") == "block2"]

    p2_stats = {
        "direct": {
            "p50": median([t["p50_ms"] for t in direct_b1]),
            "p90": median([t["p90_ms"] for t in direct_b1]),
            "p95": median([t["p95_ms"] for t in direct_b1]),
            "p99": median([t["p99_ms"] for t in direct_b1]),
            "booster": median([t["pure_booster_predict_p50_ms"] for t in direct_b1]),
            "server_total": median([t["server_total_p50_ms"] for t in direct_b1]),
            "transit": median([t["network_transit_p50_ms"] for t in direct_b1]),
        },
        "ray_direct": {
            "p50": median([t["p50_ms"] for t in ray_direct_b1]),
            "p90": median([t["p90_ms"] for t in ray_direct_b1]),
            "p95": median([t["p95_ms"] for t in ray_direct_b1]),
            "p99": median([t["p99_ms"] for t in ray_direct_b1]),
            "booster": median([t["pure_booster_predict_p50_ms"] for t in ray_direct_b1]),
            "server_total": median([t["server_total_p50_ms"] for t in ray_direct_b1]),
            "transit": median([t["network_transit_p50_ms"] for t in ray_direct_b1]),
        },
        "ray_haproxy": {
            "p50": median([t["p50_ms"] for t in ray_ha_b1]),
            "p90": median([t["p90_ms"] for t in ray_ha_b1]),
            "p95": median([t["p95_ms"] for t in ray_ha_b1]),
            "p99": median([t["p99_ms"] for t in ray_ha_b1]),
            "booster": median([t["pure_booster_predict_p50_ms"] for t in ray_ha_b1]),
            "server_total": median([t["server_total_p50_ms"] for t in ray_ha_b1]),
            "transit": median([t["network_transit_p50_ms"] for t in ray_ha_b1]),
        },
        "ray_python": {
            "p50": median([t["p50_ms"] for t in ray_py_b2]),
            "p90": median([t["p90_ms"] for t in ray_py_b2]),
            "p95": median([t["p95_ms"] for t in ray_py_b2]),
            "p99": median([t["p99_ms"] for t in ray_py_b2]),
            "booster": median([t["pure_booster_predict_p50_ms"] for t in ray_py_b2]),
            "server_total": median([t["server_total_p50_ms"] for t in ray_py_b2]),
            "transit": median([t["network_transit_p50_ms"] for t in ray_py_b2]),
        }
    }

    # Phase 3 GPU Aggregates across Concurrencies C in [1, 4, 8, 16, 32, 64]
    concurrencies = [1, 4, 8, 16, 32, 64]
    p3_direct_by_c = {}
    p3_ray_by_c = {}

    for c in concurrencies:
        d_trials = [t for t in p3_trials if t["target_key"] == "direct" and t["concurrency"] == c]
        r_trials = [t for t in p3_trials if t["target_key"] == "ray_ha" and t["concurrency"] == c]

        p3_direct_by_c[c] = {
            "tps_mean": sum(t["throughput_rps"] for t in d_trials) / len(d_trials),
            "p50": median([t["p50_ms"] for t in d_trials]),
            "p95": median([t["p95_ms"] for t in d_trials]),
            "p99": median([t["p99_ms"] for t in d_trials]),
        }
        p3_ray_by_c[c] = {
            "tps_mean": sum(t["throughput_rps"] for t in r_trials) / len(r_trials),
            "p50": median([t["p50_ms"] for t in r_trials]),
            "p95": median([t["p95_ms"] for t in r_trials]),
            "p99": median([t["p99_ms"] for t in r_trials]),
        }

    p3_direct_tps = [round(p3_direct_by_c[c]["tps_mean"], 2) for c in concurrencies]
    p3_ray_tps = [round(p3_ray_by_c[c]["tps_mean"], 2) for c in concurrencies]

    p3_direct_p50 = [round(p3_direct_by_c[c]["p50"], 3) for c in concurrencies]
    p3_ray_p50 = [round(p3_ray_by_c[c]["p50"], 3) for c in concurrencies]

    p3_direct_p95 = [round(p3_direct_by_c[c]["p95"], 3) for c in concurrencies]
    p3_ray_p95 = [round(p3_ray_by_c[c]["p95"], 3) for c in concurrencies]

    p3_direct_p99 = [round(p3_direct_by_c[c]["p99"], 3) for c in concurrencies]
    p3_ray_p99 = [round(p3_ray_by_c[c]["p99"], 3) for c in concurrencies]

    html_content = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Ray Serve Model Serving Benchmark Report (Ray 2.60.0)</title>
  <style>
    :root {{
      --bg: #ffffff;
      --fg: #1c2530;
      --mut: #66727f;
      --line: #e3e8ee;
      --card: #f6f8fa;
      --acc: #2f6fb3;
      --pass: #0e8a16;
      --fail: #d73a4a;
      --warn: #e36209;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #14181d;
        --fg: #e6ebf0;
        --mut: #98a4b0;
        --line: #2a323b;
        --card: #1b2127;
        --acc: #6fa8e0;
        --pass: #34d058;
        --fail: #f85149;
        --warn: #f0883e;
      }}
    }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--fg);
      font: 15px/1.5 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    header {{
      padding: 32px 32px 12px;
      border-bottom: 1px solid var(--line);
    }}
    header h1 {{
      margin: 0 0 6px;
      font-size: 26px;
      font-weight: 700;
    }}
    .subtitle {{
      color: var(--mut);
      font-size: 15px;
      margin: 0;
    }}
    nav {{
      position: sticky;
      top: 0;
      background: var(--bg);
      border-bottom: 1px solid var(--line);
      padding: 10px 32px;
      z-index: 50;
      display: flex;
      flex-wrap: wrap;
      gap: 8px 24px;
    }}
    nav a {{
      color: var(--acc);
      text-decoration: none;
      font-size: 14px;
      font-weight: 500;
    }}
    nav a:hover {{
      text-decoration: underline;
    }}
    main {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 0 32px 80px;
    }}
    section {{
      padding-top: 36px;
    }}
    h2 {{
      border-bottom: 1px solid var(--line);
      padding-bottom: 8px;
      font-size: 20px;
      margin-bottom: 16px;
    }}
    h3 {{
      margin: 24px 0 10px;
      font-size: 16px;
    }}
    .intro, .muted {{
      color: var(--mut);
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px 16px;
    }}
    .ct {{
      font-size: 12px;
      color: var(--mut);
      text-transform: uppercase;
      letter-spacing: 0.5px;
      font-weight: 600;
    }}
    .cv {{
      font-size: 22px;
      font-weight: 700;
      margin: 4px 0;
      color: var(--fg);
    }}
    .cs {{
      font-size: 12px;
      color: var(--mut);
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 12px;
      font-size: 11px;
      font-weight: 600;
    }}
    .badge-pass {{ background: rgba(14, 138, 22, 0.15); color: var(--pass); }}
    .badge-fail {{ background: rgba(215, 58, 74, 0.15); color: var(--fail); }}
    .badge-neutral {{ background: var(--card); color: var(--mut); border: 1px solid var(--line); }}
    .note {{
      background: rgba(227, 98, 9, 0.08);
      color: var(--fg);
      border-left: 4px solid var(--warn);
      border-radius: 0 6px 6px 0;
      padding: 12px 16px;
      margin: 16px 0;
      font-size: 14px;
    }}
    .note-info {{
      background: rgba(47, 111, 179, 0.08);
      border-left-color: var(--acc);
    }}
    .tw {{
      overflow-x: auto;
      margin: 14px 0;
      border: 1px solid var(--line);
      border-radius: 8px;
      max-height: 480px;
    }}
    table {{
      border-collapse: collapse;
      font-size: 13px;
      width: 100%;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 8px 12px;
      text-align: left;
      white-space: nowrap;
    }}
    th {{
      position: sticky;
      top: 0;
      background: var(--card);
      font-weight: 600;
      color: var(--mut);
      z-index: 2;
    }}
    tr:last-child td {{
      border-bottom: none;
    }}
    .sortable th {{
      cursor: pointer;
      user-select: none;
    }}
    .sortable th:hover {{
      color: var(--acc);
    }}
    .fig {{
      margin: 20px 0;
      min-height: 420px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--card);
      padding: 8px;
    }}
    @media (max-width: 640px) {{
      main, header, nav {{
        padding-left: 16px;
        padding-right: 16px;
      }}
    }}
  </style>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
</head>
<body>

<header>
  <h1>Ray Serve Model Serving Benchmark (Ray 2.60.0)</h1>
  <p class="subtitle">Empirical evaluation of proxy routing overhead and GPU dynamic micro-batching on AWS EKS (Kubernetes 1.34)</p>
</header>

<nav>
  <a href="#overview">Overview &amp; KPIs</a>
  <a href="#phase2-cpu">Phase 2: CPU Tabular</a>
  <a href="#phase3-gpu">Phase 3: GPU Batching</a>
  <a href="#trials-table">CPU Trials (31)</a>
  <a href="#concurrency-table">GPU Trials (60)</a>
  <a href="#environment">Environment Parity</a>
  <a href="https://github.com/michael-loewenstein/ray-serve-model-serving-benchmark" target="_blank">GitHub Repo &rarr;</a>
</nav>

<main>

  <section id="overview">
    <h2>Executive Summary &amp; KPI Cards (Ray 2.60.0 Reruns)</h2>
    <div class="cards">
      <div class="card">
        <div class="ct">Direct Ingress (:30000)</div>
        <div class="cv">+0.138 ms</div>
        <div class="cs">p50 overhead vs Direct (<span class="badge badge-pass">&le;10% GATE PASS at p90-99</span>)</div>
      </div>
      <div class="card">
        <div class="ct">HAProxy Ingress (:8000)</div>
        <div class="cv">+0.314 ms</div>
        <div class="cs">p50 overhead vs Direct (<span class="badge badge-pass">&le;3.0 ms GATE PASS</span>)</div>
      </div>
      <div class="card">
        <div class="ct">GPU C=64 Tail Reduction</div>
        <div class="cv">-62.8 ms</div>
        <div class="cs">Ray Serve p99 is 70.1 ms vs Direct 132.8 ms</div>
      </div>
      <div class="card">
        <div class="ct">GPU Low-Load Parity</div>
        <div class="cv">&lt; 1.0 ms</div>
        <div class="cs">Δp95 is +0.34 ms (C=1) / +0.87 ms (C=4)</div>
      </div>
      <div class="card">
        <div class="ct">Peak GPU Goodput (C=32)</div>
        <div class="cv">2,162.5 emb/s</div>
        <div class="cs">Direct Serving peak vs Ray's 1,430.8 emb/s</div>
      </div>
      <div class="card">
        <div class="ct">Total Reconciled Reqs</div>
        <div class="cv">1,730,441</div>
        <div class="cs">46,519 CPU + 1.68M GPU (0.00% failures)</div>
      </div>
    </div>

    <div class="note note-info">
      <strong>Core Architectural Takeaway (Ray 2.60.0):</strong> Direct Ingress (:30000) adds just <strong>0.14 ms at p50</strong> and passes the strict &le; 10% relative overhead gate at p90, p95, and p99 (+7.3% to +9.3%). Ray's managed HAProxy ingress adds <strong>0.31 ms at p50</strong>. On GPU embeddings, while Direct Serving delivers higher peak throughput at C=32, Ray Serve prevents tail collapse under saturation (C=64), cutting p99 tail latency nearly in half (70.1 ms vs 132.8 ms).
    </div>
  </section>

  <section id="phase2-cpu">
    <h2>Phase 2: CPU Tabular Inference (31 Trials, Ray 2.60.0)</h2>
    <p class="intro">
      Evaluates an open-source XGBoost Binary Classifier (50 numeric features, 100 trees, depth 6) across 31 randomized trials at 50 req/s on AWS c6i.2xlarge in a single Availability Zone (us-west-2a).
    </p>

    <div class="fig" id="fig-cpu-percentiles"></div>
    <div class="fig" id="fig-cpu-transit"></div>

    <div class="note">
      <strong>Key Finding:</strong> Direct Ingress (:30000) minimizes routing overhead, adding only 0.14 ms at p50 and staying within +7.3% to +9.3% across p90, p95, and p99. HAProxy on :8000 adds 0.31 ms at p50. The default Python proxy adds +3.52 ms p50 and fails the absolute gate.
    </div>
  </section>

  <section id="phase3-gpu">
    <h2>Phase 3: GPU Dynamic Micro-Batching (60 Trials, NVIDIA L4)</h2>
    <p class="intro">
      Evaluates dynamic micro-batching on an NVIDIA L4 24GB Tensor Core GPU (AWS g6.xlarge, Ray 2.60.0) using Hugging Face <code>sentence-transformers/all-MiniLM-L6-v2</code> (FP16) across closed-loop client concurrencies from C=1 to C=64 (5 trials per level, 1,683,922 requests).
    </p>

    <div class="fig" id="fig-gpu-throughput"></div>
    <div class="fig" id="fig-gpu-latency"></div>

    <div class="note">
      <strong>A Nuanced Tail Latency Picture:</strong> Direct Serving wins at moderate concurrencies (C=8 and C=16), delivering ~10% higher goodput and lower tail latency. But under heavy saturation (C=32 and C=64), Direct Serving's event loop queue degrades (p99 = 106.0 ms and 132.8 ms), while Ray Serve's queue management cuts p99 tail latency nearly in half to 43.1 ms and 70.1 ms.
    </div>
  </section>

  <section id="trials-table">
    <h2>Phase 2: Individual CPU Trial Measurements (31 Trials)</h2>
    <p class="intro">Click any column header to sort dynamically.</p>
    <div class="tw">
      <table class="sortable">
        <thead>
          <tr>
            <th>Block</th>
            <th>Architecture</th>
            <th>Trial #</th>
            <th>Total Reqs</th>
            <th>Goodput (req/s)</th>
            <th>p50 (ms)</th>
            <th>p90 (ms)</th>
            <th>p95 (ms)</th>
            <th>p99 (ms)</th>
            <th>Max (ms)</th>
            <th>Transit p50 (ms)</th>
          </tr>
        </thead>
        <tbody>
"""

    for t in p2_trials:
        html_content += f"""          <tr>
            <td><code>{t.get('block', '—')}</code></td>
            <td><strong>{t['architecture']}</strong></td>
            <td>{t['trial_number']}</td>
            <td>{t['total_requests']:,}</td>
            <td>{t['goodput_rps']:.2f}</td>
            <td>{t['p50_ms']:.3f}</td>
            <td>{t['p90_ms']:.3f}</td>
            <td>{t['p95_ms']:.3f}</td>
            <td>{t['p99_ms']:.3f}</td>
            <td>{t['max_ms']:.2f}</td>
            <td>{t['network_transit_p50_ms']:.3f}</td>
          </tr>
"""

    html_content += """        </tbody>
      </table>
    </div>
  </section>

  <section id="concurrency-table">
    <h2>Phase 3: GPU Concurrency Sweep Measurements (60 Trials)</h2>
    <p class="intro">All 60 individual trials on NVIDIA L4 across C=1, 4, 8, 16, 32, 64.</p>
    <div class="tw">
      <table class="sortable">
        <thead>
          <tr>
            <th>Concurrency</th>
            <th>Architecture</th>
            <th>Trial #</th>
            <th>Throughput (req/s)</th>
            <th>p50 (ms)</th>
            <th>p90 (ms)</th>
            <th>p95 (ms)</th>
            <th>p99 (ms)</th>
            <th>Server Model p50</th>
            <th>Transit p50</th>
          </tr>
        </thead>
        <tbody>
"""

    for t in p3_trials:
        html_content += f"""          <tr>
            <td><strong>C = {t['concurrency']}</strong></td>
            <td>{t['architecture']}</td>
            <td>{t['trial_number']}</td>
            <td>{t['throughput_rps']:.2f}</td>
            <td>{t['p50_ms']:.3f}</td>
            <td>{t['p90_ms']:.3f}</td>
            <td>{t['p95_ms']:.3f}</td>
            <td>{t['p99_ms']:.3f}</td>
            <td>{t['server_model_p50_ms']:.3f} ms</td>
            <td>{t['network_transit_p50_ms']:.3f} ms</td>
          </tr>
"""

    html_content += f"""        </tbody>
      </table>
    </div>
  </section>

  <section id="environment">
    <h2>Environment &amp; Hardware Parity Standards (Ray 2.60.0 Reruns)</h2>
    <div class="tw">
      <table>
        <thead>
          <tr>
            <th>Parameter</th>
            <th>CPU Tabular Benchmark (Phase 2 Rerun)</th>
            <th>GPU Embeddings Benchmark (Phase 3 Rerun)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Cloud &amp; Orchestrator</strong></td>
            <td>AWS EKS (Kubernetes 1.34)</td>
            <td>AWS EKS (Kubernetes 1.34)</td>
          </tr>
          <tr>
            <td><strong>Availability Zone</strong></td>
            <td><code>us-west-2a</code> (Single-AZ co-location)</td>
            <td><code>us-west-2a</code> (Single-AZ co-location)</td>
          </tr>
          <tr>
            <td><strong>EC2 Instance Types</strong></td>
            <td>4x <code>c6i.2xlarge</code> (Intel Xeon 8375C @ 2.90GHz)</td>
            <td>1x <code>c6i.2xlarge</code> head + 2x <code>g6.xlarge</code> (NVIDIA L4)</td>
          </tr>
          <tr>
            <td><strong>Replica Sizing</strong></td>
            <td>1 vCPU, 2 GiB RAM, <code>OMP_NUM_THREADS=1</code></td>
            <td>1 GPU, 2 vCPUs, 8 GiB RAM (Limits: 4 vCPU, 12 GiB)</td>
          </tr>
          <tr>
            <td><strong>Framework Versions</strong></td>
            <td>Ray 2.60.0, KubeRay v1.7.2, XGBoost 2.1.1, k6 v0.54.0</td>
            <td>Ray 2.60.0, PyTorch 2.2.0-cuda12.1, Sentence-Transformers</td>
          </tr>
          <tr>
            <td><strong>Live Runtime Flags</strong></td>
            <td><code>RAY_SERVE_ENABLE_HA_PROXY=1</code>, <code>THROUGHPUT_OPTIMIZED=1</code></td>
            <td><code>RAY_SERVE_ENABLE_HA_PROXY=1</code>, <code>THROUGHPUT_OPTIMIZED=1</code></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

</main>

<script>
  // Table Sorting Logic
  document.querySelectorAll('table.sortable').forEach(table => {{
    table.querySelectorAll('th').forEach((th, idx) => {{
      th.onclick = () => {{
        const tbody = table.tBodies[0];
        const rows = Array.from(tbody.rows);
        const dir = th.dataset.dir === 'asc' ? 'desc' : 'asc';
        th.dataset.dir = dir;
        
        rows.sort((a, b) => {{
          const cellA = a.cells[idx].textContent.replace(/[, %ms]/g, '').trim();
          const cellB = b.cells[idx].textContent.replace(/[, %ms]/g, '').trim();
          const numA = parseFloat(cellA);
          const numB = parseFloat(cellB);
          if (!isNaN(numA) && !isNaN(numB)) {{
            return dir === 'asc' ? numA - numB : numB - numA;
          }}
          return dir === 'asc' ? cellA.localeCompare(cellB) : cellB.localeCompare(cellA);
        }});
        
        rows.forEach(r => tbody.appendChild(r));
      }};
    }});
  }});

  // Plotly Theme Detection
  const isDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  const fontColor = isDark ? '#e6ebf0' : '#1c2530';
  const gridColor = isDark ? '#2a323b' : '#e3e8ee';

  // Chart 1: CPU Percentiles across all 4 arms
  const traceDirect = {{
    x: ['p50', 'p90', 'p95', 'p99'],
    y: [{p2_stats['direct']['p50']}, {p2_stats['direct']['p90']}, {p2_stats['direct']['p95']}, {p2_stats['direct']['p99']}],
    name: 'Direct Serving (Baseline)',
    type: 'bar',
    marker: {{ color: '#2b8a3e' }}
  }};
  const traceDirectIngress = {{
    x: ['p50', 'p90', 'p95', 'p99'],
    y: [{p2_stats['ray_direct']['p50']}, {p2_stats['ray_direct']['p90']}, {p2_stats['ray_direct']['p95']}, {p2_stats['ray_direct']['p99']}],
    name: 'Ray Serve (Direct Ingress :30000)',
    type: 'bar',
    marker: {{ color: '#1098ad' }}
  }};
  const traceHAProxy = {{
    x: ['p50', 'p90', 'p95', 'p99'],
    y: [{p2_stats['ray_haproxy']['p50']}, {p2_stats['ray_haproxy']['p90']}, {p2_stats['ray_haproxy']['p95']}, {p2_stats['ray_haproxy']['p99']}],
    name: 'Ray Serve (HAProxy Ingress :8000)',
    type: 'bar',
    marker: {{ color: '#1971c2' }}
  }};
  const tracePython = {{
    x: ['p50', 'p90', 'p95', 'p99'],
    y: [{p2_stats['ray_python']['p50']}, {p2_stats['ray_python']['p90']}, {p2_stats['ray_python']['p95']}, {p2_stats['ray_python']['p99']}],
    name: 'Ray Serve (Default Python Proxy :8000)',
    type: 'bar',
    marker: {{ color: '#e03131' }}
  }};

  Plotly.newPlot('fig-cpu-percentiles', [traceDirect, traceDirectIngress, traceHAProxy, tracePython], {{
    title: {{ text: 'Phase 2: CPU Latency Percentiles (XGBoost @ 50 RPS, Ray 2.60.0)', font: {{ color: fontColor }} }},
    barmode: 'group',
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: {{ color: fontColor }},
    yaxis: {{ title: 'Latency (ms)', gridcolor: gridColor }},
    xaxis: {{ gridcolor: gridColor }},
    legend: {{ orientation: 'h', y: 1.15 }}
  }}, {{ responsive: true }});

  // Chart 2: Per-Hop Transit Breakdown
  const traceBooster = {{
    x: ['Direct Serving', 'Direct Ingress :30000', 'HAProxy :8000'],
    y: [{p2_stats['direct']['booster']}, {p2_stats['ray_direct']['booster']}, {p2_stats['ray_haproxy']['booster']}],
    name: 'Pure Booster Predict',
    type: 'bar',
    marker: {{ color: '#0ca678' }}
  }};
  const traceJSON = {{
    x: ['Direct Serving', 'Direct Ingress :30000', 'HAProxy :8000'],
    y: [
      {round(p2_stats['direct']['server_total'] - p2_stats['direct']['booster'], 3)},
      {round(p2_stats['ray_direct']['server_total'] - p2_stats['ray_direct']['booster'], 3)},
      {round(p2_stats['ray_haproxy']['server_total'] - p2_stats['ray_haproxy']['booster'], 3)}
    ],
    name: 'Server Body & JSON Parse',
    type: 'bar',
    marker: {{ color: '#f59f00' }}
  }};
  const traceTransit = {{
    x: ['Direct Serving', 'Direct Ingress :30000', 'HAProxy :8000'],
    y: [{p2_stats['direct']['transit']}, {p2_stats['ray_direct']['transit']}, {p2_stats['ray_haproxy']['transit']}],
    name: 'Network & Ingress Transit',
    type: 'bar',
    marker: {{ color: '#339af0' }}
  }};

  Plotly.newPlot('fig-cpu-transit', [traceBooster, traceJSON, traceTransit], {{
    title: {{ text: 'Phase 2: Hop-by-Hop Decomposition (Median ms, Block 1)', font: {{ color: fontColor }} }},
    barmode: 'stack',
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: {{ color: fontColor }},
    yaxis: {{ title: 'Duration (ms)', gridcolor: gridColor }},
    xaxis: {{ gridcolor: gridColor }},
    legend: {{ orientation: 'h', y: 1.15 }}
  }}, {{ responsive: true }});

  // Chart 3: GPU Throughput Scaling
  const traceGpuDirectTps = {{
    x: {concurrencies},
    y: {p3_direct_tps},
    name: 'Direct Serving (GPU)',
    mode: 'lines+markers',
    line: {{ color: '#2b8a3e', width: 3 }},
    marker: {{ size: 8 }}
  }};
  const traceGpuRayTps = {{
    x: {concurrencies},
    y: {p3_ray_tps},
    name: 'Ray Serve (HAProxy :8000)',
    mode: 'lines+markers',
    line: {{ color: '#1971c2', width: 3 }},
    marker: {{ size: 8 }}
  }};

  Plotly.newPlot('fig-gpu-throughput', [traceGpuDirectTps, traceGpuRayTps], {{
    title: {{ text: 'Phase 3: GPU Throughput Scaling vs. Concurrency (NVIDIA L4, Ray 2.60.0)', font: {{ color: fontColor }} }},
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: {{ color: fontColor }},
    xaxis: {{ title: 'Client Concurrency (C)', gridcolor: gridColor }},
    yaxis: {{ title: 'Mean Throughput (req/s)', gridcolor: gridColor }},
    legend: {{ orientation: 'h', y: 1.15 }}
  }}, {{ responsive: true }});

  // Chart 4: GPU Latency Curves
  const traceGpuDirectP95 = {{
    x: {concurrencies},
    y: {p3_direct_p95},
    name: 'Direct Serving (p95)',
    mode: 'lines+markers',
    line: {{ color: '#51cf66', width: 2, dash: 'dot' }}
  }};
  const traceGpuRayP95 = {{
    x: {concurrencies},
    y: {p3_ray_p95},
    name: 'Ray Serve (p95)',
    mode: 'lines+markers',
    line: {{ color: '#4dabf7', width: 2, dash: 'dot' }}
  }};
  const traceGpuDirectP99 = {{
    x: {concurrencies},
    y: {p3_direct_p99},
    name: 'Direct Serving (p99)',
    mode: 'lines+markers',
    line: {{ color: '#e03131', width: 2 }}
  }};
  const traceGpuRayP99 = {{
    x: {concurrencies},
    y: {p3_ray_p99},
    name: 'Ray Serve (p99)',
    mode: 'lines+markers',
    line: {{ color: '#1864ab', width: 2 }}
  }};

  Plotly.newPlot('fig-gpu-latency', [traceGpuDirectP95, traceGpuRayP95, traceGpuDirectP99, traceGpuRayP99], {{
    title: {{ text: 'Phase 3: GPU Latency Scaling (p95 & p99 Tail Latency, Ray 2.60.0)', font: {{ color: fontColor }} }},
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: {{ color: fontColor }},
    xaxis: {{ title: 'Client Concurrency (C)', gridcolor: gridColor }},
    yaxis: {{ title: 'Latency (ms)', gridcolor: gridColor }},
    legend: {{ orientation: 'h', y: 1.15 }}
  }}, {{ responsive: true }});
</script>

</body>
</html>
"""

    REPORT_OUTPUT_PATH.write_text(html_content, encoding="utf-8")
    DOCS_OUTPUT_PATH.write_text(html_content, encoding="utf-8")
    print(f"Generated visual report at: {REPORT_OUTPUT_PATH}")
    print(f"Copied visual report to: {DOCS_OUTPUT_PATH}")

if __name__ == "__main__":
    build_html_report()
