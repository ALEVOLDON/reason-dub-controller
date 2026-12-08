"""
Build an English 1080p HD video review of Reason 14 Dub Techno Controller:
- Live 1080p screencast footage of the real web console driving Reason 14 Free
- Studio-styled 1080p English graphic chapters (Intro, Architecture, Live MCP Telemetry, Outro)
- Lifelike studio English voiceover generated via Google's latest Gemini 3.8 Flash TTS
  (gemini-3.8-flash-tts, voice "Charon", expressive speech_metadata style control)
- Keeps the project's 122 BPM Berlin/Detroit dub techno track mixed LOUDER than the narrator
  (music-forward club/studio balance, narrator sitting cleanly in the midrange pocket)
- Crisp English subtitles burned into a translucent lower-third bar + standalone .srt
"""

from __future__ import annotations

import base64
import json
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parent
WORK_DIR = OUT_DIR / "_build_review_en"
WORK_DIR.mkdir(parents=True, exist_ok=True)

LIVE_SCREENCAST = OUT_DIR / "_build" / "live_console.mp4"
EXISTING_DUB_BED = OUT_DIR / "_build_review" / "dub_bed_122bpm.wav"
FINAL_MP4 = OUT_DIR / "reason_dub_controller_review_en.mp4"
FINAL_SRT = OUT_DIR / "reason_dub_controller_review_en.srt"

W, H = 1920, 1080
TTS_MODEL = "gemini-3.8-flash-tts"
TTS_VOICE = "Charon"
TTS_STYLE = (
    "warm, relaxed, charismatic electronic music producer hosting a late-night "
    "Berlin studio walkthrough, natural pacing, subtle enthusiasm"
)

# Studio color palette (Reason 14 / Dub Techno aesthetic)
BG = (11, 14, 18)
PANEL = (21, 26, 33)
PANEL_ALT = (28, 34, 43)
BORDER = (50, 61, 76)
ACCENT = (240, 138, 36)     # Reason orange
TEAL = (44, 197, 163)       # Studio LED teal
RED = (224, 82, 82)
TEXT = (238, 243, 249)
MUTED = (146, 160, 178)


def load_gemini_api_key() -> str:
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "GEMINI_API_KEY":
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("GEMINI_API_KEY not found in .env")


def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        candidates = [
            "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
            "C:/Windows/Fonts/lucon.ttf",
        ]
    else:
        candidates = [
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_TITLE = load_font(74, bold=True)
F_H1 = load_font(54, bold=True)
F_H2 = load_font(33, bold=True)
F_BODY = load_font(27, bold=False)
F_SMALL = load_font(22, bold=False)
F_MONO = load_font(23, bold=False, mono=True)
F_MONO_B = load_font(25, bold=True, mono=True)
F_SUB = load_font(32, bold=False)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def base_canvas(chapter_num: int, total: int, kicker: str) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    for x in range(0, W, 80):
        draw.line([(x, 0), (x, H)], fill=(18, 22, 28), width=1)
    for y in range(0, H, 80):
        draw.line([(0, y), (W, y)], fill=(18, 22, 28), width=1)

    draw.rectangle([0, 0, W, 6], fill=ACCENT)

    kw = int(draw.textlength(kicker, font=F_MONO_B))
    draw.rounded_rectangle([88, 48, 88 + kw + 36, 94], radius=8, fill=PANEL, outline=ACCENT, width=2)
    draw.text((106, 57), kicker, font=F_MONO_B, fill=ACCENT)

    counter = f"{chapter_num:02d} / {total:02d}"
    cw = int(draw.textlength(counter, font=F_MONO_B))
    draw.text((W - 88 - cw, 57), counter, font=F_MONO_B, fill=MUTED)
    for i in range(10):
        col = TEAL if i < 7 else ACCENT
        x0 = W - 260 - i * 16
        draw.rectangle([x0, 64, x0 + 10, 78], fill=col)

    return img, draw


def add_subtitle_bar(img: Image.Image, text: str) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    lines = wrap_text(od, text, F_SUB, W - 240)
    line_h = 44
    box_h = len(lines) * line_h + 30
    y0 = H - box_h - 28
    od.rounded_rectangle([88, y0, W - 88, H - 28], radius=14, fill=(8, 10, 14, 228), outline=(66, 78, 96, 255), width=2)
    y = y0 + 15
    for line in lines:
        lw = od.textlength(line, font=F_SUB)
        od.text(((W - lw) / 2, y), line, font=F_SUB, fill=(246, 249, 252, 255))
        y += line_h
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def make_screencast_overlay(chapter_num: int, total: int, kicker: str, caption: str, sub_text: str) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.rectangle([0, 0, W, 6], fill=ACCENT + (255,))
    d.rectangle([0, 6, W, 76], fill=(10, 13, 18, 228))
    d.line([(0, 76), (W, 76)], fill=BORDER + (255,), width=2)

    d.ellipse([36, 30, 52, 46], fill=RED + (255,))
    d.text((64, 24), kicker, font=F_MONO_B, fill=ACCENT + (255,))
    kw = int(d.textlength(kicker, font=F_MONO_B))
    d.text((92 + kw, 25), f"•  {caption}", font=F_BODY, fill=TEXT + (255,))

    counter = f"{chapter_num:02d} / {total:02d}"
    cw = int(d.textlength(counter, font=F_MONO_B))
    d.text((W - 44 - cw, 24), counter, font=F_MONO_B, fill=MUTED + (255,))

    lines = wrap_text(d, sub_text, F_SUB, W - 240)
    line_h = 44
    box_h = len(lines) * line_h + 28
    y0 = H - box_h - 24
    d.rounded_rectangle([88, y0, W - 88, H - 24], radius=14, fill=(8, 10, 14, 232), outline=(66, 78, 96, 255), width=2)
    y = y0 + 14
    for line in lines:
        lw = d.textlength(line, font=F_SUB)
        d.text(((W - lw) / 2, y), line, font=F_SUB, fill=(246, 249, 252, 255))
        y += line_h
    return ov


def draw_slide_intro(sub: str) -> Image.Image:
    img, d = base_canvas(1, 6, "LIVE WALKTHROUGH // REASON 14.1.0 FREE")
    d.text((88, 175), "REASON 14", font=F_TITLE, fill=ACCENT)
    d.text((88, 260), "DUB TECHNO CONTROLLER", font=F_TITLE, fill=TEXT)
    d.text((88, 368), "Live 8-Channel MIDI Sequencer, Web Console & Bidirectional MCP", font=F_H2, fill=MUTED)

    cards = [
        ("8-CH BUS A", "Kong 909, Monotone Sub, 4x Europa, The Echo & RV7000 in real time", TEAL),
        ("WEB CONSOLE + API", "Live scenes, Sound Designer presets, filter sweeps & instant DUB THROW!", ACCENT),
        ("REASON MCP LIVE", "Bidirectional telemetry: 220 rack knobs & 505 SSL mixer parameters", TEAL),
    ]
    x = 88
    for title, desc, col in cards:
        d.rounded_rectangle([x, 475, x + 550, 685], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.rectangle([x, 475, x + 10, 685], fill=col)
        d.text((x + 34, 502), title, font=F_H2, fill=col)
        for idx, line in enumerate(wrap_text(d, desc, F_BODY, 488)):
            d.text((x + 34, 560 + idx * 36), line, font=F_BODY, fill=TEXT)
        x += 595

    heights = [22, 40, 74, 46, 92, 60, 32, 84, 98, 54, 38, 72, 90, 50, 28, 66, 86, 42, 26, 70, 96, 58, 34, 78, 48, 24]
    for i, bh in enumerate(heights):
        bx = 88 + i * 67
        col = ACCENT if i % 4 == 0 else TEAL
        d.rounded_rectangle([bx, 835 - bh, bx + 42, 835], radius=6, fill=col)

    add_subtitle_bar(img, sub)
    return img


def draw_slide_arch(sub: str) -> Image.Image:
    img, d = base_canvas(2, 6, "ARCHITECTURE // 8-CH ADVANCED MIDI BUS A")
    d.text((88, 130), "How the Python Engine Drives Reason 14 Live", font=F_H1, fill=TEXT)

    boxes = [
        (88, 225, 490, 360, "Web Console (server.py)", "Browser http://127.0.0.1:8765\nScenes, sliders, presets & API", TEAL),
        (560, 225, 980, 360, "Engine (dub_engine.py)", "8-channel sequencer @ 122 BPM\nAUTO PERFORM + MIDI CC", ACCENT),
        (1050, 225, 1410, 360, "loopMIDI Bridge", "Virtual MIDI port\nReasonBridge (Bus A)", TEAL),
        (1480, 225, 1832, 360, "Reason 14.1.0 Free", "DubTechno_Reason14\nMaster + SSL Mixer", ACCENT),
    ]
    for x0, y0, x1, y1, title, desc, col in boxes:
        d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=PANEL, outline=col, width=2)
        d.text((x0 + 22, y0 + 20), title, font=F_H2, fill=col)
        d.text((x0 + 22, y0 + 68), desc, font=F_SMALL, fill=TEXT)
    for ax in (490, 980, 1410):
        d.line([(ax + 8, 292), (ax + 62, 292)], fill=ACCENT, width=4)
        d.polygon([(ax + 64, 292), (ax + 48, 282), (ax + 48, 302)], fill=ACCENT)

    channels = [
        ("CH 1", "Kong Drum Designer", "Dub_909_Kit.kong — 909 kick, hats & rimshots"),
        ("CH 2", "Monotone Bass", "Dub_Sub_Bass.repatch — deep analog mono sub"),
        ("CH 3", "Europa #1 (Chords)", "Dub_Chord_Stab.repatch — Ladder 24dB dub stabs"),
        ("CH 4", "Europa #2 (Pad)", "Dub_Deep_Pad.repatch — warm analog dub pad"),
        ("CH 5", "Send FX: The Echo", "Tape dub delay & instant DUB THROW! trigger"),
        ("CH 6", "Send FX: RV7000 MkII", "Hall & Plate space for chords and percussion"),
        ("CH 7", "Europa #3 (Arp)", "Detroit_Arp_Pluck.repatch — polyrhythmic pluck"),
        ("CH 8", "Europa #4 (Atmo)", "Dub_Atmo_FX.repatch — atmospheric sweeps"),
    ]
    for i, (ch, dev, role) in enumerate(channels):
        col_i = i % 2
        row_i = i // 2
        cx = 88 + col_i * 890
        cy = 405 + row_i * 108
        d.rounded_rectangle([cx, cy, cx + 850, cy + 92], radius=10, fill=PANEL_ALT, outline=BORDER, width=1)
        badge_col = ACCENT if ch in ("CH 5", "CH 6") else TEAL
        d.rounded_rectangle([cx + 16, cy + 20, cx + 106, cy + 72], radius=8, fill=PANEL, outline=badge_col, width=2)
        d.text((cx + 30, cy + 32), ch, font=F_MONO_B, fill=badge_col)
        d.text((cx + 128, cy + 16), dev, font=F_H2, fill=TEXT)
        d.text((cx + 128, cy + 56), role, font=F_SMALL, fill=MUTED)

    add_subtitle_bar(img, sub)
    return img


def draw_slide_mcp(sub: str) -> Image.Image:
    img, d = base_canvas(5, 6, "REASON-MCP // BIDIRECTIONAL TELEMETRY")
    d.text((88, 130), "Live Connection to Our Open Reason 14 Session", font=F_H1, fill=TEXT)

    d.rounded_rectangle([88, 225, 1000, 825], radius=14, fill=(14, 18, 24), outline=TEAL, width=2)
    d.text((120, 248), "LIVE TELEMETRY // reason_status()", font=F_MONO_B, fill=TEAL)
    d.line([(120, 288), (968, 288)], fill=BORDER, width=1)

    lines = [
        ("Reason Version", '"14.1.0"'),
        ("Document Name", '"DubTechno_Reason14_Master"'),
        ("Tempo BPM", "122.0"),
        ("Main Codec", "CONNECTED  (220 items reported)"),
        ("Mixer Codec", "CONNECTED  (505 items reported)"),
        ("Device Scope", '"se.propellerheads.Europa"'),
        ("Target Track", '"Atmo FX"'),
        ("Master Section", "LOCKED & READY (SSL 9000k)"),
    ]
    ly = 316
    for k, v in lines:
        d.text((124, ly), f"{k:<16} :", font=F_MONO, fill=MUTED)
        col = ACCENT if "CONNECTED" in v or "14.1.0" in v else TEXT
        d.text((400, ly), v, font=F_MONO_B, fill=col)
        ly += 60

    d.rounded_rectangle([1040, 225, 1832, 825], radius=14, fill=PANEL, outline=BORDER, width=2)
    d.text((1076, 252), "Controller + MCP Superpowers", font=F_H2, fill=ACCENT)

    items = [
        ("Real-Time SSL Mixing", "Exact channel levels in dB, pan, HPF/LPF filters, and bus compression."),
        ("Deep Synth Sculpting", "Direct parameter access on Europa, Monotone, Kong, and send effects."),
        ("Transport & Track Control", "Start, stop, loop, tempo, and track selection directly via MCP."),
        ("Instant MIDI Export", "Ready-to-arrange 128-bar and 160-bar multitrack MIDI files."),
    ]
    iy = 326
    for title, desc in items:
        d.ellipse([1076, iy + 10, 1092, iy + 26], fill=TEAL)
        d.text((1112, iy), title, font=F_H2, fill=TEXT)
        for j, line in enumerate(wrap_text(d, desc, F_SMALL, 680)):
            d.text((1112, iy + 42 + j * 30), line, font=F_SMALL, fill=MUTED)
        iy += 120

    add_subtitle_bar(img, sub)
    return img


def draw_slide_outro(sub: str) -> Image.Image:
    img, d = base_canvas(6, 6, "OPEN SOURCE // MIT LICENSE")
    d.text((88, 160), "Up and Running in 3 Steps on Windows", font=F_H1, fill=TEXT)

    steps = [
        ("01", "Create a ReasonBridge port in loopMIDI", "Assign it to External Control Bus A inside Reason 14"),
        ("02", "Open DubTechno_Reason14_Master.reasonfree", "All 8 channels, 6 custom patches, and SSL routing are ready"),
        ("03", "Run start_controller.bat", "Open http://127.0.0.1:8765, pick ReasonBridge, and hit PLAY!"),
    ]
    sy = 265
    for num, title, desc in steps:
        d.rounded_rectangle([88, sy, 1832, sy + 120], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.rounded_rectangle([112, sy + 24, 194, sy + 96], radius=10, fill=ACCENT)
        d.text((130, sy + 38), num, font=F_H2, fill=(14, 16, 20))
        d.text((226, sy + 22), title, font=F_H2, fill=TEXT)
        d.text((226, sy + 68), desc, font=F_BODY, fill=MUTED)
        sy += 142

    d.rounded_rectangle([88, 705, 1832, 815], radius=12, fill=(14, 18, 24), outline=TEAL, width=2)
    d.text((124, 742), "github.com/alevoldon/reason-dub-controller   •   Python + loopMIDI + Reason 14 Free", font=F_MONO_B, fill=TEAL)

    add_subtitle_bar(img, sub)
    return img


CHAPTERS = [
    (
        "slide",
        draw_slide_intro,
        "Hey everyone — welcome to Reason 14 Dub Techno Controller, an open-source eight-channel live MIDI sequencer and browser console built for Reason 14 Free.",
        "",
        "",
    ),
    (
        "slide",
        draw_slide_arch,
        "A lightweight Python engine streams real-time notes and CC automation through loopMIDI straight into Bus A: Kong 909 drums, Monotone sub bass, four Europa synths, The Echo tape delay, and RV7000 reverb.",
        "",
        "",
    ),
    (
        "screencast",
        (8.2, 22.8),
        "Let's see it live. Pick ReasonBridge, hit Play, and Reason 14 locks straight into the groove. Jump into Deep Groove and switch Sound Designer presets on the fly — Deep Sub, Basic Channel Stab, and Classic Tape Dub.",
        "LIVE SCREENCAST // REASONBRIDGE 1",
        "Live playback, scene switching & Sound Designer presets",
    ),
    (
        "screencast",
        (22.8, 41.2),
        "Sweep the chord cutoff and delay send smoothly, slam DUB THROW for that signature tape echo wash, mute the drums in Dub Breakdown, drop into Peak, and export a full 128-bar MIDI arrangement in one click.",
        "LIVE SCREENCAST // REAL-TIME FX & EXPORT",
        "Filter sweeps, DUB THROW!, live mutes & 128-bar .MID export",
    ),
    (
        "slide",
        draw_slide_mcp,
        "Pair it with reason-MCP for full bidirectional control on Reason 14.1 — right now we're linked live to 220 rack parameters and 505 SSL mixer controls, dialed in by exact Hertz and decibels.",
        "",
        "",
    ),
    (
        "slide",
        draw_slide_outro,
        "Everything is open source under MIT — the Reason 14 master template, six custom dub patches, web console, and MIDI arrangements. Launch start_controller.bat and start jamming.",
        "",
        "",
    ),
]


def fmt_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        text=True,
    )
    return float(json.loads(out)["format"]["duration"])


def synth_gemini_tts(api_key: str, text: str, out_wav: Path) -> None:
    body = {
        "model": TTS_MODEL,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{
                    "type": "speech_metadata",
                    "style": TTS_STYLE,
                }],
            }],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [
                {"voice": TTS_VOICE},
            ],
        },
    }
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=json.dumps(body).encode("utf-8"),
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    chunks = [
        c["data"]
        for s in res.get("steps", [])
        if s.get("type") == "model_output"
        for c in s.get("content", [])
        if c.get("type") == "audio"
    ]
    if not chunks:
        raise RuntimeError(f"No audio returned by {TTS_MODEL}: {str(res)[:300]}")
    out_wav.write_bytes(base64.b64decode(chunks[-1]))


def main() -> None:
    if not LIVE_SCREENCAST.exists():
        raise FileNotFoundError(f"Live screencast not found: {LIVE_SCREENCAST}")
    if not EXISTING_DUB_BED.exists():
        raise FileNotFoundError(f"Existing dub techno track not found: {EXISTING_DUB_BED}")

    api_key = load_gemini_api_key()

    print(f"1/5 Generating lifelike English voiceover via {TTS_MODEL} (voice={TTS_VOICE})...")
    voice_paths: List[Path] = []
    for idx, (_, _, en_text, _, _) in enumerate(CHAPTERS, start=1):
        wav_path = WORK_DIR / f"voice_{idx:02d}.wav"
        if not (wav_path.exists() and wav_path.stat().st_size > 10_000):
            synth_gemini_tts(api_key, en_text, wav_path)
            time.sleep(0.4)
        dur = probe_duration(wav_path)
        print(f"   Voice {idx}: {dur:.2f}s ({wav_path.stat().st_size // 1024} KB)")
        voice_paths.append(wav_path)

    print("2/5 Building 1080p English video chapters (slides + live screencast)...")
    video_segments: List[Path] = []
    voice_segments: List[Path] = []
    srt_entries: List[str] = []
    cursor = 0.0
    pad_pre = 0.45
    pad_post = 0.90  # let the dub techno groove breathe between chapters

    for idx, ((kind, payload, en_text, kicker, caption), vpath) in enumerate(zip(CHAPTERS, voice_paths), start=1):
        vdur = probe_duration(vpath)
        seg_dur = pad_pre + vdur + pad_post

        srt_entries.append(
            f"{idx}\n{fmt_srt_time(cursor + pad_pre)} --> {fmt_srt_time(cursor + pad_pre + vdur)}\n{en_text}\n"
        )
        cursor += seg_dur

        v_wav = WORK_DIR / f"voice_seg_{idx:02d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(vpath),
                "-af", f"adelay={int(pad_pre * 1000)}|{int(pad_pre * 1000)},apad=whole_dur={seg_dur:.3f}",
                "-ar", "44100", "-ac", "2",
                str(v_wav),
            ],
            check=True,
        )
        voice_segments.append(v_wav)

        seg_mp4 = WORK_DIR / f"vid_seg_{idx:02d}.mp4"
        fade_out_st = max(0.1, seg_dur - 0.35)

        if kind == "slide":
            png_path = WORK_DIR / f"slide_{idx:02d}.png"
            img = payload(en_text)
            img.save(png_path)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-loop", "1", "-i", str(png_path),
                    "-t", f"{seg_dur:.3f}",
                    "-vf", f"fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out_st:.3f}:d=0.35,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30",
                    "-an",
                    str(seg_mp4),
                ],
                check=True,
            )
        else:
            t_start, t_end = payload
            clip_len = t_end - t_start
            pts_factor = seg_dur / clip_len
            ov_path = WORK_DIR / f"overlay_{idx:02d}.png"
            make_screencast_overlay(idx, len(CHAPTERS), kicker, caption, en_text).save(ov_path)

            fc = (
                f"[0:v]trim=start={t_start:.2f}:end={t_end:.2f},setpts=(PTS-STARTPTS)*{pts_factor:.4f},"
                f"fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,"
                f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#121417[base];"
                f"[base][1:v]overlay=0:0,fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out_st:.3f}:d=0.35,format=yuv420p[out]"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-i", str(LIVE_SCREENCAST),
                    "-i", str(ov_path),
                    "-filter_complex", fc,
                    "-map", "[out]",
                    "-t", f"{seg_dur:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30",
                    "-an",
                    str(seg_mp4),
                ],
                check=True,
            )

        video_segments.append(seg_mp4)
        print(f"   Chapter {idx} ({kind}): {seg_dur:.2f}s")

    FINAL_SRT.write_text("\n".join(srt_entries), encoding="utf-8")

    print("3/5 Concatenating video & voice tracks...")
    v_concat = WORK_DIR / "vid_concat.txt"
    v_concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in video_segments), encoding="utf-8")
    merged_video = WORK_DIR / "merged_video.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(v_concat), "-c", "copy", str(merged_video)],
        check=True,
    )

    a_concat = WORK_DIR / "aud_concat.txt"
    a_concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in voice_segments), encoding="utf-8")
    merged_voice = WORK_DIR / "merged_voice.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(a_concat), "-c", "copy", str(merged_voice)],
        check=True,
    )

    total_dur = probe_duration(merged_video)
    print(f"4/5 Preparing user's 122 BPM dub techno track ({total_dur:.1f}s, music-forward balance)...")
    # Loop/trim our existing dub techno track cleanly to total_dur with smooth fade-out
    music_ready = WORK_DIR / "music_ready.wav"
    fade_out_st = max(0.5, total_dur - 2.5)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-stream_loop", "-1", "-i", str(EXISTING_DUB_BED),
            "-t", f"{total_dur:.3f}",
            "-af", f"afade=t=out:st={fade_out_st:.3f}:d=2.5",
            "-ar", "44100", "-ac", "2",
            str(music_ready),
        ],
        check=True,
    )

    print("5/5 Mastering audio (music LOUDER than narrator!) & muxing final English MP4...")
    # Music is deliberately louder and fuller than the narrator (~ +4 to +5 dB louder),
    # while narrator gets gentle presence EQ (2.8 kHz) so every word stays crisp and readable.
    af = (
        "[1:a]highpass=f=120,equalizer=f=2800:width_type=q:w=1.4:g=3.0,"
        "acompressor=threshold=-18dB:ratio=2.5:attack=6:release=80,volume=1.40[v_mix];"
        "[2:a]volume=1.18[m_loud];"
        "[v_mix][m_loud]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
        "alimiter=limit=0.95[aout]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(merged_video),
            "-i", str(merged_voice),
            "-i", str(music_ready),
            "-filter_complex", af,
            "-map", "0:v",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(FINAL_MP4),
        ],
        check=True,
    )

    size_mb = FINAL_MP4.stat().st_size / (1024 * 1024)
    final_dur = probe_duration(FINAL_MP4)
    print(f"DONE! {FINAL_MP4} ({final_dur:.1f}s, {size_mb:.2f} MB)")
    print(f"Subtitles: {FINAL_SRT}")


if __name__ == "__main__":
    main()
