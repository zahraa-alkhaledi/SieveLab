"""
Visual components for the sieve demonstrations.

The Sieve of Eratosthenes player is a self-contained HTML/JavaScript widget.
All sieve logic runs in Python (:func:`algorithms.standard_sieve.eratosthenes_steps`);
the browser only *replays* the precomputed snapshots, so the animation works
offline and the explanations always match the Python implementation.
"""

from __future__ import annotations

import json

import streamlit.components.v1 as components

from algorithms.standard_sieve import eratosthenes_steps

STATE_COLORS = {
    "unprocessed": ("#FFFFFF", "#334155", "#D7DEE8"),
    "one": ("#EDE9FE", "#5B4EC2", "#C4B5FD"),
    "current": ("#F59E0B", "#FFFFFF", "#D97706"),
    "new_eliminated": ("#FDE2E1", "#B42318", "#F4A9A4"),
    "eliminated": ("#D9DEE6", "#7B8794", "#C3CAD5"),
    "prime": ("#0E9F8E", "#FFFFFF", "#0B8577"),
}

LEGEND = [
    ("unprocessed", "Unprocessed"),
    ("current", "Current prime"),
    ("new_eliminated", "Eliminated in this step"),
    ("eliminated", "Eliminated composite"),
    ("prime", "Confirmed prime"),
    ("one", "The number 1"),
]


def eratosthenes_player(n_max: int, columns: int = 10) -> None:
    """Render the interactive Sieve of Eratosthenes player for 1..n_max."""
    steps = eratosthenes_steps(n_max)
    rows = -(-n_max // columns)
    height = 250 + rows * 44
    payload = json.dumps({"steps": steps, "colors": STATE_COLORS, "columns": columns})
    legend_html = "".join(
        f'<span><i style="background:{STATE_COLORS[k][0]};border-color:{STATE_COLORS[k][2]}"></i>{label}</span>'
        for k, label in LEGEND
    )
    html = f"""
<div id="sv">
  <div class="bar">
    <button id="start" class="primary">Start</button>
    <button id="prev">&#9664; Previous step</button>
    <button id="next">Next step &#9654;</button>
    <button id="play">&#9658; Play</button>
    <button id="pause">&#10073;&#10073; Pause</button>
    <button id="reset">Reset</button>
    <label class="speed">Speed <input id="speed" type="range" min="200" max="3000" step="100" value="1200"><span id="speedv">1.2 s</span></label>
  </div>
  <div class="status"><b id="title"></b> <span id="counter"></span></div>
  <div class="explain" id="explain"></div>
  <div class="grid" id="grid"></div>
  <div class="legend">{legend_html}</div>
</div>
<style>
  #sv {{ font-family: "Segoe UI", Inter, system-ui, sans-serif; color:#1E293B; }}
  .bar {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px; }}
  button {{ border:1px solid #D7DEE8; background:#fff; color:#0B2545; border-radius:9px; padding:7px 13px;
           font-weight:600; font-size:13px; cursor:pointer; }}
  button:hover {{ background:#F1F5F9; }}
  button.primary {{ background:#0B2545; color:#fff; border-color:#0B2545; }}
  button:disabled {{ opacity:.45; cursor:default; }}
  .speed {{ font-size:13px; color:#64748B; display:flex; align-items:center; gap:6px; margin-left:auto; }}
  .status {{ font-size:14px; margin:4px 0; color:#0B2545; }}
  #counter {{ color:#64748B; font-weight:400; }}
  .explain {{ background:#E6F7F5; border:1px solid #B8EAE4; border-radius:10px; padding:10px 12px; font-size:14px;
             min-height:42px; margin-bottom:12px; line-height:1.45; }}
  .grid {{ display:grid; grid-template-columns:repeat({columns}, minmax(0,1fr)); gap:5px; }}
  .cell {{ border:1px solid; border-radius:8px; text-align:center; padding:8px 0; font-weight:650; font-size:14px;
          font-variant-numeric: tabular-nums; transition: background .25s, color .25s; }}
  .legend {{ display:flex; flex-wrap:wrap; gap:14px; font-size:12.5px; color:#64748B; margin-top:12px; }}
  .legend i {{ display:inline-block; width:13px; height:13px; border-radius:4px; border:1px solid; margin-right:6px; vertical-align:-2px; }}
</style>
<script>
const data = {payload};
const steps = data.steps, colors = data.colors;
let idx = 0, timer = null, started = false;
const grid = document.getElementById('grid');
const cells = steps[0].states.map((_, i) => {{
  const d = document.createElement('div'); d.className = 'cell'; d.textContent = i + 1; grid.appendChild(d); return d;
}});
function render() {{
  const s = steps[idx];
  s.states.forEach((st, i) => {{
    const c = colors[st]; cells[i].style.background = c[0]; cells[i].style.color = c[1]; cells[i].style.borderColor = c[2]; cells[i].style.textDecoration = (st === 'eliminated' || st === 'new_eliminated') ? 'line-through' : 'none';
  }});
  document.getElementById('title').textContent = s.title;
  document.getElementById('counter').textContent = ' — step ' + (idx + 1) + ' of ' + steps.length;
  document.getElementById('explain').textContent = s.explanation;
  document.getElementById('prev').disabled = idx === 0;
  document.getElementById('next').disabled = idx === steps.length - 1;
}}
function stop() {{ if (timer) {{ clearInterval(timer); timer = null; }} }}
function delay() {{ return +document.getElementById('speed').value; }}
function play() {{
  stop(); if (idx === steps.length - 1) idx = 0; render();
  timer = setInterval(() => {{ if (idx < steps.length - 1) {{ idx++; render(); }} else stop(); }}, delay());
}}
document.getElementById('start').onclick = () => {{ stop(); idx = Math.min(1, steps.length - 1); started = true; render(); }};
document.getElementById('next').onclick = () => {{ stop(); if (idx < steps.length - 1) idx++; render(); }};
document.getElementById('prev').onclick = () => {{ stop(); if (idx > 0) idx--; render(); }};
document.getElementById('play').onclick = play;
document.getElementById('pause').onclick = stop;
document.getElementById('reset').onclick = () => {{ stop(); idx = 0; render(); }};
document.getElementById('speed').oninput = (e) => {{
  document.getElementById('speedv').textContent = (e.target.value / 1000).toFixed(1) + ' s';
  if (timer) play();
}};
render();
</script>
"""
    components.html(html, height=height, scrolling=False)


def mini_sieve_grid_html(n_max: int = 96) -> str:
    """Static colour-coded grid of 1..n_max for the home page (primes vs composites by spf)."""
    spf = list(range(n_max + 1))
    for p in range(2, int(n_max**0.5) + 1):
        if spf[p] == p:
            for m in range(p * p, n_max + 1, p):
                if spf[m] == m:
                    spf[m] = p
    shades = {2: "#E8EEF8", 3: "#EFEAFB", 5: "#E6F7F5", 7: "#FDF2E1"}
    cells = []
    for k in range(1, n_max + 1):
        if k == 1:
            style = "background:#E2E8F0;color:#64748B"
            title = "1 — neither prime nor composite"
        elif spf[k] == k:
            style = "background:#0B2545;color:#fff"
            title = f"{k} — prime"
        else:
            style = f"background:{shades.get(spf[k], '#F1F5F9')};color:#334155"
            title = f"{k} — composite, smallest prime factor {spf[k]}"
        cells.append(f'<div style="{style}" title="{title}">{k}</div>')
    legend = (
        '<div class="legend"><span style="--c:#0B2545">Prime</span><span style="--c:#E8EEF8">spf = 2</span>'
        '<span style="--c:#EFEAFB">spf = 3</span><span style="--c:#E6F7F5">spf = 5</span>'
        '<span style="--c:#FDF2E1">spf = 7</span><span style="--c:#E2E8F0">1</span></div>'
    )
    return f'<div class="mini-grid">{"".join(cells)}</div>{legend}'
