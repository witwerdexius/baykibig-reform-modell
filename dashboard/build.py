"""Baut aus der Dashboard-Seite eine eigenständige HTML-Datei: Daten, d3 und ein kleiner Ersatz für die Dashboard-Schnittstelle werden eingebettet."""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "daten")

page = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
page = re.sub(r'<meta name="dash-[^"]+"[^>]*>\n?', "", page)
raw = {
    "fv": json.load(open(os.path.join(DATA, "raster.json"), encoding="utf-8")),
    "komp": json.load(open(os.path.join(DATA, "komponenten.json"), encoding="utf-8")),
    "parameter": json.load(open(os.path.join(DATA, "parameter.json"), encoding="utf-8")),
}
for v in raw.values():
    v.pop("meta", None)
d3js = open(os.path.join(HERE, "node_modules", "d3", "dist", "d3.min.js"), encoding="utf-8").read()

shim = r"""
<script>
window.dash = (() => {
  const RAW = __RAW__;
  const loaders = {}, calcs = {}, draws = [], ons = [], base = {};
  let cache = {}, params = { personal: 'typisch', jahr: 2028 };
  const dark = window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches;
  const colors = dark ? ['#6c9be0', '#e3a95a', '#8fc066', '#b18ad6'] : ['#3b6fb6', '#d08a2e', '#6a9e3f', '#8a5bb0'];
  function src(id) {
    if (base[id]) return base[id];
    let r = RAW[id];
    if (loaders[id]) r = loaders[id].fn({ answer: r }).data; else if (r && r.rows) r = r.rows;
    return (base[id] = r);
  }
  function data(id) {
    if (cache[id]) return cache[id];
    if (calcs[id]) { const c = calcs[id]; return (cache[id] = { status: 'ok', data: c.fn(...c.inputs.map((i) => data(i).data)) }); }
    return (cache[id] = { status: 'ok', data: src(id) });
  }
  function render() {
    ons.forEach((f) => f());
    for (const [name, fn] of draws) document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => fn(el));
  }
  let t;
  window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(render, 150); });
  document.addEventListener('DOMContentLoaded', render);
  return {
    colors,
    loader: (id, o) => { loaders[id] = o; },
    calc: (id, o) => { calcs[id] = o; },
    draw: (name, fn) => { if (fn) draws.push([name, fn]); else for (const [n, f] of draws) if (n === name) document.querySelectorAll(`[data-draw="${n}"]`).forEach((el) => f(el)); },
    onData: (fn) => { ons.push(fn); },
    data,
    params: () => ({ ...params }),
    setParams: (p) => { params = { ...params, ...p }; for (const k in params) if (params[k] == null) delete params[k]; cache = {}; render(); },
  };
})();
</script>
"""
shim = shim.replace("__RAW__", json.dumps(raw, ensure_ascii=False, separators=(",", ":")))

css = """
<style>
:root { --color-fg:#1f1e1c; --color-fg-muted:#6b6862; --color-bg:#faf9f6; --color-panel:#ffffff; --color-border-line:#e4e1da; --color-ok:#2f7d4f; --color-bad:#b3452f;
  --font-anthropic-sans: system-ui, -apple-system, "Segoe UI", sans-serif; --font-anthropic-serif: Georgia, "Times New Roman", serif;
  --cds-font-size-caption:12.5px; --cds-font-size-body:16px; --cds-font-size-heading:17px; --cds-font-size-title:28px; --cds-font-weight-medium:600;
  --cds-gap-xs:4px; --cds-gap-sm:8px; --cds-gap-md:14px; --cds-gap-lg:20px; --cds-gap-xl:32px; --cds-pad-sm:8px; --cds-pad-md:12px; --cds-pad-lg:16px; --cds-radius:10px;
  --cds-chart-muted:#b9b5ac; --cds-chart-axis:#d6d2c9; --cds-chart-reference:#a8a49b; --cds-text-secondary:#6b6862;
  --cds-surface-popover:#ffffff; --cds-border:#e4e1da; --cds-shadow-popover:0 4px 14px rgba(0,0,0,.15); }
@media (prefers-color-scheme: dark) { :root { --color-fg:#ecebe8; --color-fg-muted:#a39f97; --color-bg:#1b1a18; --color-panel:#252420; --color-border-line:#3a3833;
  --color-ok:#5fb47f; --color-bad:#e07a62; --cds-chart-muted:#6d6a63; --cds-chart-axis:#45423c; --cds-chart-reference:#6d6a63; --cds-text-secondary:#a39f97;
  --cds-surface-popover:#252420; --cds-border:#3a3833; } }
body { margin:0; background:var(--color-bg); color:var(--color-fg); }
#dash-root { max-width:1000px; margin:0 auto; padding:24px 16px 48px; }
.dash-select { font:inherit; font-size:14px; color:var(--color-fg); background-color:var(--color-panel); border:1px solid var(--color-border-line); border-radius:8px; padding:6px 10px; }
.fv-foot { font-size:12px; color:var(--color-fg-muted); border-top:1px solid var(--color-border-line); padding-top:12px; margin-top:32px; }
@media print { .controls { display:none !important; } .tablewrap { max-height:none !important; overflow:visible !important; } }
</style>
"""
foot = """<p class="fv-foot">Modellrechnung, Stand 26.11.2026. Basiswert ab 2027, Qualitätsbonus 2027–2029 und Teamkräftepauschale sind vorläufige Werte des StMAS. Quellen: StMAS, Handreichung zur BayKiBiG-Reform; BayMBl. 2025 Nr. 557; StMAS, Ausfüllhinweise zur Vergleichsberechnung; Tarifeinigung TVöD 2025.</p>"""
html = f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BayKiBiG-Reform: Förderung alt vs. neu 2025–2029</title>{css}
<script>{d3js}</script>{shim}</head>
<body><div id="dash-root">
{page}
{foot}
</div></body></html>"""
open(os.path.join(HERE, "BayKiBiG-Foerdervergleich.html"), "w", encoding="utf-8").write(html)
print(len(html.encode()))
