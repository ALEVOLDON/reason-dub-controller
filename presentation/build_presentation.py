"""
Generate a GitHub-ready 1080p HD promo video presentation for Reason 14 Dub Techno Controller.
- Crisp 1920x1080 slides rendered with Pillow in Reason 14 / Dub Techno studio aesthetic
- Natural English neural voiceover via edge-tts
- Clean Russian subtitles baked into a translucent lower-third bar + standalone .srt file
- Encoded with ffmpeg (H.264 yuv420p + AAC, < 10 MB for GitHub README/Issue embedding)
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
from typing import List, Tuple

import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
WORK_DIR = OUT_DIR / "_build"
WORK_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
VOICE = "en-US-GuyNeural"

# Studio color palette
BG = (13, 16, 20)
PANEL = (24, 29, 36)
PANEL_ALT = (30, 36, 45)
BORDER = (52, 62, 76)
ACCENT = (240, 138, 36)     # Reason orange
TEAL = (44, 197, 163)       # Studio LED teal
TEXT = (236, 241, 247)
MUTED = (146, 160, 178)


def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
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


F_TITLE = load_font(76, bold=True)
F_H1 = load_font(56, bold=True)
F_H2 = load_font(34, bold=True)
F_BODY = load_font(28, bold=False)
F_SMALL = load_font(22, bold=False)
F_MONO = load_font(24, bold=False, mono=True)
F_MONO_B = load_font(26, bold=True, mono=True)
F_SUB = load_font(34, bold=False)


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


def base_canvas(slide_num: int, total: int, kicker: str) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Subtle studio grid
    for x in range(0, W, 80):
        draw.line([(x, 0), (x, H)], fill=(20, 24, 30), width=1)
    for y in range(0, H, 80):
        draw.line([(0, y), (W, y)], fill=(20, 24, 30), width=1)

    # Top accent bar
    draw.rectangle([0, 0, W, 6], fill=ACCENT)

    # Top kicker badge & slide counter
    draw.rounded_rectangle([88, 52, 88 + int(draw.textlength(kicker, font=F_MONO_B)) + 36, 98], radius=8, fill=PANEL, outline=ACCENT, width=2)
    draw.text((106, 61), kicker, font=F_MONO_B, fill=ACCENT)

    counter = f"{slide_num:02d} / {total:02d}"
    cw = int(draw.textlength(counter, font=F_MONO_B))
    draw.text((W - 88 - cw, 61), counter, font=F_MONO_B, fill=MUTED)

    # Decorative VU-meter dots top-right
    for i in range(10):
        col = TEAL if i < 7 else ACCENT
        x0 = W - 260 - i * 16
        draw.rectangle([x0, 68, x0 + 10, 82], fill=col)

    return img, draw


def add_russian_subtitle(img: Image.Image, ru_text: str) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    lines = wrap_text(od, ru_text, F_SUB, W - 220)
    line_h = 46
    box_h = len(lines) * line_h + 34
    y0 = H - box_h - 34
    od.rounded_rectangle([88, y0, W - 88, H - 34], radius=14, fill=(8, 10, 14, 225), outline=(60, 72, 88, 255), width=2)
    y = y0 + 17
    for line in lines:
        lw = od.textlength(line, font=F_SUB)
        od.text(((W - lw) / 2, y), line, font=F_SUB, fill=(245, 248, 252, 255))
        y += line_h
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def draw_slide_1(ru_sub: str) -> Image.Image:
    img, d = base_canvas(1, 6, "OPEN-SOURCE // REASON 14 FREE")
    d.text((88, 185), "REASON 14", font=F_TITLE, fill=ACCENT)
    d.text((88, 272), "DUB TECHNO CONTROLLER", font=F_TITLE, fill=TEXT)
    d.text((88, 385), "Live 8-Channel MIDI Sequencer, Web Console & Custom Sound Bank", font=F_H2, fill=MUTED)

    # 3 feature pills
    pills = [
        ("8-CH BUS A", "Kong, Monotone, 4x Europa, The Echo, RV7000", TEAL),
        ("AUTO PERFORM", "128-Bar Live Scenes, Presets & Dub Throws", ACCENT),
        ("MCP READY", "Bidirectional SSL Mixing & Synth Sculpting", TEAL),
    ]
    x = 88
    for title, desc, col in pills:
        d.rounded_rectangle([x, 495, x + 550, 680], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.rectangle([x, 495, x + 10, 680], fill=col)
        d.text((x + 34, 522), title, font=F_H2, fill=col)
        for idx, line in enumerate(wrap_text(d, desc, F_BODY, 490)):
            d.text((x + 34, 578 + idx * 38), line, font=F_BODY, fill=TEXT)
        x += 595

    # Waveform visual bar
    heights = [18, 34, 62, 40, 82, 54, 28, 74, 92, 48, 32, 66, 86, 44, 24, 58, 76, 36, 22, 64, 88, 52, 30, 70, 44, 20]
    for i, bh in enumerate(heights):
        bx = 88 + i * 67
        col = ACCENT if i % 4 == 0 else TEAL
        d.rounded_rectangle([bx, 820 - bh, bx + 42, 820], radius=6, fill=col)

    add_russian_subtitle(img, ru_sub)
    return img


def draw_slide_2(ru_sub: str) -> Image.Image:
    img, d = base_canvas(2, 6, "ARCHITECTURE // LOW-LATENCY MIDI BRIDGE")
    d.text((88, 130), "8-Channel Advanced MIDI Bus A Architecture", font=F_H1, fill=TEXT)

    # Flow boxes
    flow = [
        ("WEB CONSOLE", "http://127.0.0.1:8765\nPython + JSON API", ACCENT),
        ("loopMIDI", "Virtual Port:\nReasonBridge", TEAL),
        ("REASON 14 FREE", "Hardware Interface\nBus A (Ch 1-8)", ACCENT),
    ]
    fx = 88
    for idx, (t, sub, col) in enumerate(flow):
        d.rounded_rectangle([fx, 235, fx + 510, 380], radius=14, fill=PANEL, outline=col, width=3)
        d.text((fx + 28, 256), t, font=F_H2, fill=col)
        d.text((fx + 28, 304), sub, font=F_MONO, fill=TEXT)
        if idx < 2:
            ax = fx + 528
            d.line([(ax, 308), (ax + 72, 308)], fill=MUTED, width=4)
            d.polygon([(ax + 78, 308), (ax + 60, 296), (ax + 60, 320)], fill=MUTED)
        fx += 615

    # 8-channel grid
    channels = [
        ("Ch 1", "Kong Drum Designer", "909 Drums & Perc"),
        ("Ch 2", "Monotone Bass", "Mono Deep Sub Bass"),
        ("Ch 3", "Europa #1", "Dub Chord Stabs"),
        ("Ch 4", "Europa #2", "Warm Analog Pad"),
        ("Ch 5", "The Echo (Send FX)", "Tape Dub Delay"),
        ("Ch 6", "RV7000 MkII (Send FX)", "Deep Dub Reverb"),
        ("Ch 7", "Europa #3", "Detroit Arp / Pluck"),
        ("Ch 8", "Europa #4", "Atmo FX & Sweeps"),
    ]
    for i, (ch, dev, role) in enumerate(channels):
        col_i = i % 4
        row_i = i // 4
        cx = 88 + col_i * 442
        cy = 435 + row_i * 190
        is_fx = ch in ("Ch 5", "Ch 6")
        d.rounded_rectangle([cx, cy, cx + 418, cy + 166], radius=12, fill=PANEL_ALT, outline=ACCENT if is_fx else BORDER, width=2)
        d.text((cx + 22, cy + 18), ch, font=F_MONO_B, fill=ACCENT if is_fx else TEAL)
        d.text((cx + 22, cy + 60), dev, font=F_BODY, fill=TEXT)
        d.text((cx + 22, cy + 106), role, font=F_SMALL, fill=MUTED)

    add_russian_subtitle(img, ru_sub)
    return img


def draw_slide_3(ru_sub: str) -> Image.Image:
    img, d = base_canvas(3, 6, "LIVE CONSOLE // PERFORMANCE CONTROLS")
    d.text((88, 130), "Real-Time Performance & Automation", font=F_H1, fill=TEXT)

    cards = [
        ("AUTO PERFORM (128-BAR ARC)", "Automatically progresses through Intro, Deep Groove, Dub Breakdown, Peak & Outro — switching presets and triggering dub throws on phrase boundaries.", ACCENT),
        ("DUB THROW! & LIVE SCENES", "Instant feedback and filter surges into The Echo. Mute/unmute any of the 6 musical channels on the fly with adjustable BPM and 16th-note swing.", TEAL),
        ("KNOB FX (CC) BYPASS", "Flip KNOB FX to OFF (Notes Only) to send pure MIDI notes while keeping your custom Reason 14 patches 100% untouched.", ACCENT),
        ("128-BAR .MID EXPORT", "Export the entire 8-channel arrangement with dynamics and swing into exports/dub_techno_reason14.mid for instant sequencer import.", TEAL),
    ]
    for i, (title, body, col) in enumerate(cards):
        cx = 88 + (i % 2) * 890
        cy = 240 + (i // 2) * 290
        d.rounded_rectangle([cx, cy, cx + 850, cy + 255], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.rectangle([cx, cy, cx + 850, cy + 8], fill=col)
        d.text((cx + 30, cy + 30), title, font=F_H2, fill=col)
        for idx, line in enumerate(wrap_text(d, body, F_BODY, 790)):
            d.text((cx + 30, cy + 92 + idx * 38), line, font=F_BODY, fill=TEXT)

    add_russian_subtitle(img, ru_sub)
    return img


def draw_slide_4(ru_sub: str) -> Image.Image:
    img, d = base_canvas(4, 6, "SOUND BANK // NATIVE REASON 14 PATCHES")
    d.text((88, 130), "6 Hand-Sculpted Dub Techno Patches", font=F_H1, fill=TEXT)

    patches = [
        ("Dub_909_Kit.kong", "Kong Drum Designer", "Centered punchy kick, tamed closed hats, stereo-panned rimshot & open hat."),
        ("Dub_Sub_Bass.repatch", "Monotone Bass", "Pure mono sine sub (190 Hz LP), zero chorus/noise, 18% octave harmonic."),
        ("Dub_Chord_Stab.repatch", "Europa #1", "Analog Ladder LP 24dB (460 Hz), 36% drive, tight 550 ms decay into Echo."),
        ("Dub_Deep_Pad.repatch", "Europa #2", "Clean unison Ladder LP 24dB (380 Hz), 830 ms swell, 7 s tail, zero ringing."),
        ("Detroit_Arp_Pluck.repatch", "Europa #3", "Crisp 0 ms attack analog pluck (620 Hz), polyrhythmic 5-step / 3-step groove."),
        ("Dub_Atmo_FX.repatch", "Europa #4", "Dark underwater texture (360 Hz) routed into Raum reverb + SSL channel Gate."),
    ]
    for i, (fname, dev, desc) in enumerate(patches):
        cx = 88 + (i % 3) * 595
        cy = 245 + (i // 3) * 285
        d.rounded_rectangle([cx, cy, cx + 555, cy + 250], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.text((cx + 24, cy + 22), fname, font=F_MONO_B, fill=ACCENT)
        d.text((cx + 24, cy + 62), dev, font=F_SMALL, fill=TEAL)
        for idx, line in enumerate(wrap_text(d, desc, F_BODY, 505)):
            d.text((cx + 24, cy + 106 + idx * 36), line, font=F_BODY, fill=TEXT)

    add_russian_subtitle(img, ru_sub)
    return img


def draw_slide_5(ru_sub: str) -> Image.Image:
    img, d = base_canvas(5, 6, "MCP INTEGRATION // REASON 14.1.0 FREE")
    d.text((88, 130), "Bidirectional AI Mixing with reason-MCP", font=F_H1, fill=TEXT)

    # Left diagram card
    d.rounded_rectangle([88, 240, 930, 820], radius=14, fill=PANEL, outline=TEAL, width=2)
    d.text((124, 272), "LIVE TWO-WAY CONTROL LOOP", font=F_H2, fill=TEAL)
    steps = [
        ("1. AI Agent", "Reads live state, levels & parameter names"),
        ("2. igBerroteran/reason-MCP", "Official Reason Remote Lua Codec (SysEx)"),
        ("3. Reason 14.1.0 SSL Mixer", "Exact dB faders, HPF/LPF, EQ, Gate, Bus Comp"),
        ("4. Rack Synths", "Sets exact Hz, ms & % on Kong, Monotone, Europa"),
    ]
    sy = 350
    for head, sub in steps:
        d.rounded_rectangle([124, sy, 894, sy + 96], radius=10, fill=PANEL_ALT, outline=BORDER, width=1)
        d.text((148, sy + 14), head, font=F_MONO_B, fill=ACCENT)
        d.text((148, sy + 52), sub, font=F_SMALL, fill=TEXT)
        sy += 112

    # Right live JSON snippet card
    d.rounded_rectangle([975, 240, 1832, 820], radius=14, fill=PANEL, outline=BORDER, width=2)
    d.text((1010, 272), "VERIFIED ON REASON 14.1.0 FREE", font=F_H2, fill=ACCENT)
    code_lines = [
        '{',
        '  "Reason Version": "14.1.0",',
        '  "Document": "DubTechno_Reason14_Master",',
        '  "Tempo BPM": "122",',
        '  "SSL Mixer": {',
        '    "Ch1 Drums":   "-3.1 dB | Comp ON",',
        '    "Ch2 SubBass": "-4.7 dB | Mono | LPF",',
        '    "Ch3 Chords":  "-6.4 dB | Echo+Raum",',
        '    "Ch4 Pad":     "-9.0 dB | Ladder LP",',
        '    "Ch5 Arp":     "-8.0 dB | Pan -24",',
        '    "Ch6 AtmoFX": "-10.4 dB | SSL Gate",',
        '    "Master Bus":  "SSL Compressor ON"',
        '  }',
        '}',
    ]
    cy = 342
    for cl in code_lines:
        d.text((1010, cy), cl, font=F_MONO, fill=TEAL if '"' in cl else TEXT)
        cy += 32

    add_russian_subtitle(img, ru_sub)
    return img


def draw_slide_6(ru_sub: str) -> Image.Image:
    img, d = base_canvas(6, 6, "GET STARTED // MIT LICENSE")
    d.text((88, 160), "Clone, Connect & Jam in Minutes", font=F_TITLE, fill=TEXT)

    # GitHub URL banner
    d.rounded_rectangle([88, 285, 1832, 400], radius=14, fill=PANEL, outline=ACCENT, width=3)
    url = "github.com/ALEVOLDON/reason-dub-controller"
    uw = d.textlength(url, font=F_H1)
    d.text(((W - uw) / 2, 312), url, font=F_H1, fill=ACCENT)

    # Quickstart terminal card
    d.rounded_rectangle([88, 445, 1832, 790], radius=14, fill=(16, 20, 26), outline=BORDER, width=2)
    d.text((124, 474), "QUICK START (WINDOWS + REASON 14 FREE)", font=F_MONO_B, fill=TEAL)
    cmds = [
        "$ git clone https://github.com/ALEVOLDON/reason-dub-controller.git",
        "$ cd reason-dub-controller",
        "$ python -m venv .venv && .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt",
        "$ start_controller.bat   # opens http://127.0.0.1:8765 -> ReasonBridge",
    ]
    cy = 540
    for c in cmds:
        d.text((124, cy), c, font=F_MONO_B, fill=TEXT)
        cy += 54

    add_russian_subtitle(img, ru_sub)
    return img


SLIDES = [
    (
        draw_slide_1,
        "Meet Reason 14 Dub Techno Controller — an open-source, eight-channel live MIDI sequencer and performance console built for Reason 14 Free.",
        "Знакомьтесь: Reason 14 Dub Techno Controller — 8-канальный живой MIDI-секвенсор и веб-пульт для Reason 14 Free.",
    ),
    (
        draw_slide_2,
        "A lightweight Python engine streams real-time MIDI over loopMIDI directly into Reason's Advanced MIDI Bus A — driving Kong drums, Monotone sub bass, four Europa synths, The Echo, and RV7000 simultaneously.",
        "Лёгкий Python-движок шлёт MIDI в реальном времени через loopMIDI на 8 каналов Bus A: Kong, Monotone, четыре Europa, The Echo и RV7000.",
    ),
    (
        draw_slide_3,
        "Control scenes, swing, and filter sweeps live from your browser. Trigger instant dub throws into The Echo, turn on Auto Perform for a full 128-bar arrangement, or disable Knob FX to send pure MIDI notes.",
        "Управляйте сценами и свингом из браузера. Делайте даб-выстрелы в The Echo, включайте Auto Perform на 128 тактов или режим чистых нот Knob FX Off.",
    ),
    (
        draw_slide_4,
        "Included in the repository is a custom six-patch dub techno sound bank — warm Ladder 24dB chord stabs, mono sub bass, polyrhythmic Detroit plucks, and deep analog pads, all pre-mixed on Reason's SSL console.",
        "В комплекте — 6 фирменных патчей: тёплые аккорды через Ladder 24dB, моно суб-бас, детройт-арпеджио и глубокие пэды, сведённые на SSL-микшере.",
    ),
    (
        draw_slide_5,
        "Pair it with reason-MCP for full bidirectional control on Reason 14.1.0 Free — adjust SSL channel levels, HPF and LPF filters, bus compression, gates, and internal synth knobs by exact Hertz and decibels.",
        "В связке с reason-MCP доступно двустороннее управление Reason 14.1.0: SSL-микшер, фильтры, компрессия, гейт и любые ручки синтов в Гц и дБ.",
    ),
    (
        draw_slide_6,
        "Everything is open source under the MIT license — including the Python engine, native patches, MIDI export, and the master Reason 14 template. Clone it on GitHub and start jamming.",
        "Проект открыт под лицензией MIT — движок, патчи, MIDI и шаблон Reason 14. Клонируйте с GitHub и запускайте свой даб-техно сет!",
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
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ],
        text=True,
    )
    return float(json.loads(out)["format"]["duration"])


async def synth_all_audio() -> List[Path]:
    paths: List[Path] = []
    for idx, (_, en_text, _) in enumerate(SLIDES, start=1):
        mp3_path = WORK_DIR / f"slide_{idx:02d}.mp3"
        comm = edge_tts.Communicate(en_text, voice=VOICE, rate="-2%")
        await comm.save(str(mp3_path))
        paths.append(mp3_path)
    return paths


def main() -> None:
    print("1/4 Generating studio English voiceover via edge-tts...")
    audio_paths = asyncio.run(synth_all_audio())

    print("2/4 Rendering 1920x1080 slides and Russian .srt subtitles...")
    segment_paths: List[Path] = []
    srt_entries: List[str] = []
    cursor = 0.0
    pad_sec = 0.55

    for idx, ((draw_fn, _, ru_sub), mp3_path) in enumerate(zip(SLIDES, audio_paths), start=1):
        png_path = WORK_DIR / f"slide_{idx:02d}.png"
        seg_path = WORK_DIR / f"seg_{idx:02d}.mp4"
        img = draw_fn(ru_sub)
        img.save(png_path)

        dur = probe_duration(mp3_path)
        seg_dur = dur + pad_sec

        srt_entries.append(
            f"{idx}\n{fmt_srt_time(cursor)} --> {fmt_srt_time(cursor + dur)}\n{ru_sub}\n"
        )
        cursor += seg_dur

        # Render individual slide segment with subtle fade in/out
        fade_out_start = max(0.1, seg_dur - 0.35)
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", str(png_path),
            "-i", str(mp3_path),
            "-t", f"{seg_dur:.3f}",
            "-vf", f"fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out_start:.3f}:d=0.35,format=yuv420p",
            "-af", f"apad=pad_dur={pad_sec}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-r", "30",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(seg_path),
        ]
        subprocess.run(cmd, check=True)
        segment_paths.append(seg_path)
        print(f"   Slide {idx}: {seg_dur:.2f}s")

    srt_path = OUT_DIR / "reason_dub_controller_promo.ru.srt"
    srt_path.write_text("\n".join(srt_entries), encoding="utf-8")

    print("3/4 Concatenating final GitHub-ready MP4...")
    concat_file = WORK_DIR / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in segment_paths),
        encoding="utf-8",
    )
    final_mp4 = OUT_DIR / "reason_dub_controller_promo.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-c", "copy", "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
    )

    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    total_dur = probe_duration(final_mp4)
    print(f"4/4 Done! {final_mp4} ({total_dur:.1f}s, {size_mb:.2f} MB)")
    print(f"    Subtitles: {srt_path}")


if __name__ == "__main__":
    main()
