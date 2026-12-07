"""
Local Web Console & JSON API for Reason 14 Dub Techno Controller.
Run: .venv\\Scripts\\python.exe server.py
Open: http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from dub_engine import ReasonDubController

BASE_DIR = Path(__file__).resolve().parent
EXPORT_DIR = BASE_DIR / "exports"
controller = ReasonDubController()

HTML_PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Reason 14 Dub Techno Controller</title>
<style>
  :root {
    --bg: #121417;
    --panel: #1b1f24;
    --border: #2c333c;
    --accent: #f08a24;
    --accent2: #2cc5a3;
    --danger: #e05252;
    --text: #e6ebf0;
    --muted: #8b96a5;
  }
  * { box-sizing: border-box; font-family: "Segoe UI", system-ui, sans-serif; }
  body { margin: 0; padding: 20px; background: var(--bg); color: var(--text); }
  .wrap { max-width: 920px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; }
  h1 { margin: 0; font-size: 20px; letter-spacing: .5px; }
  .badge { font-size: 12px; color: var(--accent); border: 1px solid var(--accent); padding: 3px 8px; border-radius: 4px; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 16px; margin-bottom: 14px; }
  .row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
  select, button { background: #252b33; color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 8px 14px; font-size: 14px; cursor: pointer; }
  button:hover { border-color: var(--accent); }
  button.primary { background: var(--accent); color: #111; font-weight: 700; border-color: var(--accent); }
  button.stop { background: var(--danger); color: #fff; border-color: var(--danger); font-weight: 700; }
  button.active { background: var(--accent2); color: #0c1412; border-color: var(--accent2); font-weight: 700; }
  button.muted { background: #3b2022; border-color: var(--danger); color: #ff9c9c; }
  button.throw { background: linear-gradient(135deg, #f08a24, #d9534f); color: #fff; font-weight: 800; border: none; padding: 10px 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
  .ctrl label { display: flex; justify-content: space-between; font-size: 13px; color: var(--muted); margin-bottom: 4px; }
  .ctrl label span { color: var(--text); font-weight: 600; font-variant-numeric: tabular-nums; }
  input[type=range] { width: 100%; accent-color: var(--accent); }
  .status { font-family: Consolas, monospace; font-size: 13px; color: var(--accent2); }
  .msg { font-size: 13px; color: var(--muted); margin-top: 8px; min-height: 18px; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>REASON 14 // DUB TECHNO CONTROLLER</h1>
      <div class="status" id="statusLine">STOPPED | BAR 0 | STEP 0</div>
    </div>
    <span class="badge">8-CH ADVANCED MIDI BUS A</span>
  </header>

  <div class="card">
    <div class="row">
      <select id="portSelect" style="min-width:260px;"></select>
      <button id="refreshPorts">Refresh Ports</button>
      <button class="primary" id="playBtn">PLAY</button>
      <button class="stop" id="stopBtn">STOP</button>
      <button id="autoPerformBtn">AUTO PERFORM: OFF</button>
      <button id="sendCcBtn">KNOB FX (CC): ON</button>
      <button class="throw" id="throwBtn">DUB THROW!</button>
      <button id="exportBtn">Export 128-bar .MID</button>
    </div>
    <div class="msg" id="msg"></div>
  </div>

  <div class="card">
    <div class="row" style="justify-content:space-between; margin-bottom:10px;">
      <strong>SCENES</strong>
      <label style="font-size:13px; cursor:pointer;">
        <input type="checkbox" id="autoArrange" /> Auto-Arrange (128-bar track)
      </label>
    </div>
    <div class="row" id="scenesRow"></div>
  </div>

  <div class="card">
    <strong style="display:block; margin-bottom:10px;">CHANNEL MUTES (Bus A Ch 1-4, 7-8)</strong>
    <div class="row" id="mutesRow"></div>
  </div>

  <div class="card">
    <strong style="display:block; margin-bottom:10px;">SOUND DESIGNER (Reason 14 MIDI CC Presets)</strong>
    <div id="presetsBox" style="display:flex; flex-direction:column; gap:10px;"></div>
  </div>

  <div class="card">
    <div class="grid">
      <div class="ctrl">
        <label>BPM <span id="v_bpm">122</span></label>
        <input type="range" id="bpm" min="108" max="136" step="0.5" value="122" />
      </div>
      <div class="ctrl">
        <label>Swing <span id="v_swing">0.18</span></label>
        <input type="range" id="swing" min="0" max="0.35" step="0.01" value="0.18" />
      </div>
      <div class="ctrl">
        <label>Chords Cutoff (CC74) <span id="v_chord_cutoff">62</span></label>
        <input type="range" id="chord_cutoff" min="16" max="120" step="1" value="62" />
      </div>
      <div class="ctrl">
        <label>Chords Reso (CC71) <span id="v_chord_res">44</span></label>
        <input type="range" id="chord_res" min="0" max="110" step="1" value="44" />
      </div>
      <div class="ctrl">
        <label>Echo Feedback / Delay (Ch5) <span id="v_dub_delay_send">58</span></label>
        <input type="range" id="dub_delay_send" min="0" max="127" step="1" value="58" />
      </div>
      <div class="ctrl">
        <label>RV7000 Decay / Reverb (Ch6) <span id="v_dub_reverb_send">52</span></label>
        <input type="range" id="dub_reverb_send" min="0" max="127" step="1" value="52" />
      </div>
      <div class="ctrl">
        <label>Filter LFO Depth <span id="v_filter_lfo_depth">24</span></label>
        <input type="range" id="filter_lfo_depth" min="0" max="50" step="1" value="24" />
      </div>
    </div>
  </div>
</div>

<script>
const $ = (id) => document.getElementById(id);
let lastState = null;

async function api(path, body = null) {
  const opts = body !== null
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : { method: "GET" };
  const res = await fetch(path, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "API error");
  return data;
}

function render(s) {
  lastState = s;
  $("statusLine").textContent =
    `${s.playing ? "PLAYING" : "STOPPED"} | SCENE: ${s.scene.toUpperCase()} | BAR ${s.current_bar + 1} | STEP ${s.current_step + 1}`;

  const sel = $("portSelect");
  const curPorts = Array.from(sel.options).map(o => o.value).join("|");
  const newPorts = (s.ports || []).join("|");
  if (curPorts !== newPorts) {
    sel.innerHTML = "";
    (s.ports || []).forEach(p => {
      const opt = document.createElement("option");
      opt.value = p; opt.textContent = p;
      sel.appendChild(opt);
    });
  }
  if (s.port_name) sel.value = s.port_name;

  $("autoArrange").checked = !!s.auto_arrange;
  const apb = $("autoPerformBtn");
  apb.textContent = s.auto_perform ? "AUTO PERFORM: ON" : "AUTO PERFORM: OFF";
  apb.className = s.auto_perform ? "active" : "";
  const ccb = $("sendCcBtn");
  ccb.textContent = s.send_cc ? "KNOB FX (CC): ON" : "KNOB FX (CC): OFF (NOTES ONLY)";
  ccb.className = s.send_cc ? "active" : "muted";

  // Scenes
  const sr = $("scenesRow");
  sr.innerHTML = "";
  (s.scenes || []).forEach(sc => {
    const b = document.createElement("button");
    b.textContent = sc.replace("_", " ").toUpperCase();
    if (s.scene === sc) b.className = "active";
    b.onclick = () => api("/api/state", { scene: sc, auto_arrange: false }).then(render);
    sr.appendChild(b);
  });

  // Mutes
  const mr = $("mutesRow");
  mr.innerHTML = "";
  [
    ["drums","Ch1 Drums"],
    ["bass","Ch2 Sub Bass"],
    ["chords","Ch3 Dub Chords"],
    ["pad","Ch4 Pad"],
    ["arp","Ch7 Detroit Arp"],
    ["fx","Ch8 Atmo FX"],
  ].forEach(([k, label]) => {
    const b = document.createElement("button");
    const muted = !!(s.mutes && s.mutes[k]);
    b.textContent = muted ? `${label} [MUTED]` : label;
    if (muted) b.className = "muted";
    b.onclick = () => api("/api/state", { mutes: { [k]: !muted } }).then(render);
    mr.appendChild(b);
  });

  // Sound Designer Presets
  const pb = $("presetsBox");
  pb.innerHTML = "";
  const cat = s.presets_catalog || {};
  const act = s.active_presets || {};
  const instList = [
    ["monotone","Ch2 Monotone"],
    ["europa_chords","Ch3 Europa Chords"],
    ["europa_pad","Ch4 Europa Pad"],
    ["the_echo","Ch5 The Echo"],
  ];
  instList.forEach(([inst, title]) => {
    const row = document.createElement("div");
    row.className = "row";
    const lbl = document.createElement("span");
    lbl.style.minWidth = "130px";
    lbl.style.fontSize = "13px";
    lbl.style.color = "var(--muted)";
    lbl.textContent = title;
    row.appendChild(lbl);
    (cat[inst] || []).forEach(([pid, plabel]) => {
      const b = document.createElement("button");
      b.textContent = plabel;
      if (act[inst] === pid) b.className = "active";
      b.onclick = () => api("/api/preset", { instrument: inst, preset: pid })
        .then(ns => { $("msg").textContent = `Applied ${title}: ${plabel}`; render(ns); })
        .catch(e => $("msg").textContent = e.message);
      row.appendChild(b);
    });
    pb.appendChild(row);
  });

  ["bpm","swing","chord_cutoff","chord_res","dub_delay_send","dub_reverb_send","filter_lfo_depth"].forEach(k => {
    if (document.activeElement !== $(k)) $(k).value = s[k];
    $("v_" + k).textContent = s[k];
  });
}

["bpm","swing","chord_cutoff","chord_res","dub_delay_send","dub_reverb_send","filter_lfo_depth"].forEach(k => {
  $(k).addEventListener("input", () => {
    const val = Number($(k).value);
    $("v_" + k).textContent = val;
    api("/api/state", { [k]: val }).then(render).catch(e => $("msg").textContent = e.message);
  });
});

$("portSelect").onchange = () => {
  api("/api/state", { port_name: $("portSelect").value }).then(render).catch(e => $("msg").textContent = e.message);
};
$("refreshPorts").onclick = () => api("/api/state").then(render);
$("autoArrange").onchange = () => api("/api/state", { auto_arrange: $("autoArrange").checked }).then(render);
$("autoPerformBtn").onclick = () => {
  const next = !(lastState && lastState.auto_perform);
  api("/api/state", { auto_perform: next, ...(next ? { send_cc: true } : {}) }).then(s => {
    $("msg").textContent = next ? "AUTO PERFORM ON: scenes, presets & dub throws automated!" : "AUTO PERFORM OFF";
    render(s);
  }).catch(e => $("msg").textContent = e.message);
};
$("sendCcBtn").onclick = () => {
  const next = !(lastState && lastState.send_cc);
  api("/api/state", { send_cc: next }).then(s => {
    $("msg").textContent = next ? "KNOB FX (CC) ON: controller automates synth & FX knobs" : "KNOB FX (CC) OFF: sending pure MIDI notes only (your patches stay untouched)";
    render(s);
  }).catch(e => $("msg").textContent = e.message);
};
$("playBtn").onclick = () => api("/api/play", { port_name: $("portSelect").value }).then(s => { $("msg").textContent = "Playing on " + s.port_name; render(s); }).catch(e => $("msg").textContent = e.message);
$("stopBtn").onclick = () => api("/api/stop", {}).then(s => { $("msg").textContent = "Stopped"; render(s); });
$("throwBtn").onclick = () => api("/api/dub_throw", { duration_steps: 8 }).then(() => $("msg").textContent = "DUB THROW triggered!");
$("exportBtn").onclick = () => api("/api/export", {}).then(r => $("msg").textContent = "Saved MIDI: " + r.path).catch(e => $("msg").textContent = e.message);

api("/api/state").then(render);
setInterval(() => api("/api/state").then(render).catch(() => {}), 500);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return  # keep console clean

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/state":
            self._send_json(controller.get_state_dict())
        else:
            self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        try:
            data = self._read_json()
            if self.path == "/api/state":
                self._send_json(controller.update_state(data))
            elif self.path == "/api/play":
                controller.start(data.get("port_name") or None)
                self._send_json(controller.get_state_dict())
            elif self.path == "/api/stop":
                controller.stop()
                self._send_json(controller.get_state_dict())
            elif self.path == "/api/dub_throw":
                controller.trigger_dub_throw(int(data.get("duration_steps", 8)))
                self._send_json(controller.get_state_dict())
            elif self.path == "/api/preset":
                self._send_json(
                    controller.apply_preset(data.get("instrument", ""), data.get("preset", ""))
                )
            elif self.path == "/api/cc":
                controller.send_cc(
                    int(data.get("channel", 0)),
                    int(data.get("cc", 74)),
                    int(data.get("value", 64)),
                )
                self._send_json({"ok": True})
            elif self.path == "/api/export":
                filename = data.get("filename") or "dub_techno_reason14.mid"
                out_path = str(EXPORT_DIR / filename)
                saved = controller.export_full_track_midi(out_path, bars=int(data.get("bars", 128)))
                self._send_json({"path": saved, "state": controller.get_state_dict()})
            else:
                self._send_json({"error": "Not found"}, status=404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=400)


def main() -> None:
    host = "127.0.0.1"
    port = int(os.environ.get("DUB_PORT", "8765"))
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"Reason 14 Dub Techno Controller running at http://{host}:{port}")
    print("Available MIDI ports:", controller.list_ports())
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        controller.stop()
        srv.server_close()


if __name__ == "__main__":
    main()
