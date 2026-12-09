# Reason 14 Dub Techno Controller

[Русская версия](README.ru.md)

A live 8-channel MIDI sequencer, local web console, and dub techno arrangement generator for **Reason 14 Free** (Windows + `loopMIDI`).

![Reason 14 Dub Techno Controller](docs/assets/console-preview.png)

### Showcase Website & Video Presentation
- **Interactive Showcase Site (Nano Banana 3 artwork, GSAP 3 animations, RU/EN, HD video & subtitles):** https://alevoldon.github.io/reason-dub-controller/
- **Direct MP4 / Subtitles:** [presentation/reason_dub_controller_promo.mp4](presentation/reason_dub_controller_promo.mp4) · [Russian `.srt` subtitles](presentation/reason_dub_controller_promo.ru.srt)

### What's Included
- **Live Dub Techno Engine (`dub_engine.py`)** — 6 musical parts + 2 FX automation channels, 5 arrangement scenes (`intro`, `deep_groove`, `dub_breakdown`, `peak`, `outro`), **`AUTO PERFORM`** mode (128-bar automated choreography of scenes, presets, and `DUB THROW!` transitions), **`KNOB FX (CC)`** bypass toggle (send pure MIDI notes without touching your patches), and multi-track `.mid` export.
- **Local Web Console & HTTP JSON API (`server.py`)** — browser performance UI (`http://127.0.0.1:8765`) plus JSON API for external/AI control.
- **Custom Dub Techno Sound Bank (`patches/`)** — 6 hand-sculpted native Reason 14 patches for `Kong`, `Monotone`, and `Europa`.
- **Ready-to-play Template** — `DubTechno_Reason14_Master.reasonfree`.
- **Optional Bidirectional MCP Mixing** — works great alongside [igBerroteran/reason-MCP](https://github.com/igBerroteran/reason-MCP) for live SSL mixer, EQ/LPF/HPF, and synth parameter control (see [REASON_MCP_SETUP.md](REASON_MCP_SETUP.md)).

---

## Quick Start

### 1. Virtual MIDI Port
Install [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) and create a virtual MIDI port named **`ReasonBridge`**.

### 2. Python Environment
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Reason 14 Free Setup (one-time)
1. `Edit → Settings → Other Controls` → set **External Control Bus A** to `ReasonBridge`.
2. `Edit → Settings → MIDI` → untick `ReasonBridge` under **Easy MIDI Inputs**.
3. `Edit → Settings → Sync` → set `Sync Output Port` to `None`.
4. Open **`DubTechno_Reason14_Master.reasonfree`** (or wire your own rack using the Bus A layout below).

### 4. 8-Channel Bus A Layout (`Hardware Interface → ADV. MIDI DEVICE`)
| Bus A Channel | Device | Patch (`patches/`) | Role |
|---|---|---|---|
| **Ch 1** | Kong Drum Designer | `Dub_909_Kit.kong` | 909 drums & percussion |
| **Ch 2** | Monotone Bass Synthesizer | `Dub_Sub_Bass.repatch` | Deep mono sub bass |
| **Ch 3** | Europa #1 | `Dub_Chord_Stab.repatch` | Analog dub chord stabs (`Ladder LP 24dB`) |
| **Ch 4** | Europa #2 | `Dub_Deep_Pad.repatch` | Warm analog pad |
| **Ch 5** | Send FX → The Echo | `Warm Echo` | Tape dub delay (`DUB THROW!`) |
| **Ch 6** | Send FX → RV7000 MkII | `Hall` / `Plate` | Dub reverb |
| **Ch 7** | Europa #3 | `Detroit_Arp_Pluck.repatch` | Polyrhythmic Detroit arp/pluck |
| **Ch 8** | Europa #4 | `Dub_Atmo_FX.repatch` | Atmospheric texture & transition swells |

### 5. Launch the Console
Run **`start_controller.bat`** (or `.\.venv\Scripts\python.exe server.py`) and open **http://127.0.0.1:8765**.
- Select **`ReasonBridge`** and click **PLAY**.
- Enable **`AUTO PERFORM`** for a fully automated 128-bar dub techno set, or switch **`KNOB FX (CC)`** to **OFF** to send pure MIDI notes while keeping your synth patches completely untouched.

---

## Repository Structure
- `start_controller.bat` — one-click launcher (Windows)
- `server.py` — local web console (`http://127.0.0.1:8765`) & HTTP JSON API
- `dub_engine.py` — 8-channel dub techno sequencer, scenes, `AUTO PERFORM`, and `.mid` export
- `sound_presets.py` — MIDI CC Sound Designer presets for `Monotone`, `Europa`, and `The Echo`
- `patches/` — native Reason 14 patches (`.kong`, `.repatch`)
- `tracks/Deep_Detroit_Signals_122bpm.mid` — full 160-bar (~5:08) 6-track dub techno arrangement (`tracks/generate_full_arrangement.py`)
- `exports/dub_techno_reason14.mid` — pre-exported 128-bar multi-track MIDI arrangement
- `DubTechno_Reason14_Master.reasonfree` — pre-mixed Reason 14 Free template
- `docs/` — GitHub Pages showcase website with Nano Banana 3 studio artwork, GSAP 3 + ScrollTrigger animations, and bilingual RU/EN video presentation
- `REASON_MCP_SETUP.md` — setup guide for bidirectional MCP control via `reason-mcp`

## License
MIT — see [LICENSE](LICENSE).
