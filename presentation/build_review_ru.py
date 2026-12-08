"""
Build a full Russian HD video review of Reason 14 Dub Techno Controller:
- Live 1080p screencast footage of the real web console driving Reason 14 Free
- Studio-styled 1080p graphic chapters (Intro, Architecture, Live MCP Telemetry, Outro)
- Russian neural voiceover via edge-tts (ru-RU-DmitryNeural)
- Synthesized 122 BPM Berlin/Detroit dub techno soundtrack (909 kick/hat/rim, sub bass,
  resonant minor-9th chord stabs + stereo ping-pong tape dub delay) with automatic
  sidechain ducking under the voiceover
- Clean Russian subtitles burned into a translucent lower-third bar + standalone .srt
"""

from __future__ import annotations

import array
import asyncio
import json
import math
import random
import subprocess
import wave
from pathlib import Path
from typing import List, Tuple

import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
WORK_DIR = OUT_DIR / "_build_review"
WORK_DIR.mkdir(parents=True, exist_ok=True)

LIVE_SCREENCAST = OUT_DIR / "_build" / "live_console.mp4"
FINAL_MP4 = OUT_DIR / "reason_dub_controller_review_ru.mp4"
FINAL_SRT = OUT_DIR / "reason_dub_controller_review_ru.srt"

W, H = 1920, 1080
VOICE = "ru-RU-DmitryNeural"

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

    # Subtle studio grid
    for x in range(0, W, 80):
        draw.line([(x, 0), (x, H)], fill=(18, 22, 28), width=1)
    for y in range(0, H, 80):
        draw.line([(0, y), (W, y)], fill=(18, 22, 28), width=1)

    # Top accent bar
    draw.rectangle([0, 0, W, 6], fill=ACCENT)

    # Kicker pill
    kw = int(draw.textlength(kicker, font=F_MONO_B))
    draw.rounded_rectangle([88, 48, 88 + kw + 36, 94], radius=8, fill=PANEL, outline=ACCENT, width=2)
    draw.text((106, 57), kicker, font=F_MONO_B, fill=ACCENT)

    # Chapter counter + VU LEDs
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
    """Transparent 1920x1080 RGBA overlay placed on top of live console screencast."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top sleek header bar
    d.rectangle([0, 0, W, 6], fill=ACCENT + (255,))
    d.rectangle([0, 6, W, 76], fill=(10, 13, 18, 228))
    d.line([(0, 76), (W, 76)], fill=BORDER + (255,), width=2)

    # Live REC indicator + kicker
    d.ellipse([36, 30, 52, 46], fill=RED + (255,))
    d.text((64, 24), kicker, font=F_MONO_B, fill=ACCENT + (255,))
    kw = int(d.textlength(kicker, font=F_MONO_B))
    d.text((92 + kw, 25), f"•  {caption}", font=F_BODY, fill=TEXT + (255,))

    counter = f"{chapter_num:02d} / {total:02d}"
    cw = int(d.textlength(counter, font=F_MONO_B))
    d.text((W - 44 - cw, 24), counter, font=F_MONO_B, fill=MUTED + (255,))

    # Bottom subtitle bar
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
    img, d = base_canvas(1, 6, "ЖИВОЙ ОБЗОР // REASON 14.1.0 FREE")
    d.text((88, 175), "REASON 14", font=F_TITLE, fill=ACCENT)
    d.text((88, 260), "DUB TECHNO CONTROLLER", font=F_TITLE, fill=TEXT)
    d.text((88, 368), "8-канальный живой MIDI-секвенсор, веб-пульт и управление через MCP", font=F_H2, fill=MUTED)

    cards = [
        ("8 КАНАЛОВ BUS A", "Kong 909, Monotone Sub, 4x Europa, The Echo и RV7000 в реальном времени", TEAL),
        ("ВЕБ-ПУЛЬТ + API", "Сцены, пресеты Sound Designer, свип фильтров и мгновенный DUB THROW!", ACCENT),
        ("REASON MCP LIVE", "Двусторонняя телеметрия: 220 ручек рэка и 505 параметров SSL-микшера", TEAL),
    ]
    x = 88
    for title, desc, col in cards:
        d.rounded_rectangle([x, 475, x + 550, 685], radius=14, fill=PANEL, outline=BORDER, width=2)
        d.rectangle([x, 475, x + 10, 685], fill=col)
        d.text((x + 34, 502), title, font=F_H2, fill=col)
        for idx, line in enumerate(wrap_text(d, desc, F_BODY, 488)):
            d.text((x + 34, 560 + idx * 36), line, font=F_BODY, fill=TEXT)
        x += 595

    # Decorative dub waveform bars
    heights = [22, 40, 74, 46, 92, 60, 32, 84, 98, 54, 38, 72, 90, 50, 28, 66, 86, 42, 26, 70, 96, 58, 34, 78, 48, 24]
    for i, bh in enumerate(heights):
        bx = 88 + i * 67
        col = ACCENT if i % 4 == 0 else TEAL
        d.rounded_rectangle([bx, 835 - bh, bx + 42, 835], radius=6, fill=col)

    add_subtitle_bar(img, sub)
    return img


def draw_slide_arch(sub: str) -> Image.Image:
    img, d = base_canvas(2, 6, "АРХИТЕКТУРА // 8-CH ADVANCED MIDI BUS A")
    d.text((88, 130), "Как Python-движок управляет Reason 14 вживую", font=F_H1, fill=TEXT)

    # Top flow boxes
    boxes = [
        (88, 225, 490, 360, "Веб-пульт (server.py)", "Браузер http://127.0.0.1:8765\nСцены, слайдеры, пресеты, API", TEAL),
        (560, 225, 980, 360, "Движок (dub_engine.py)", "8-канальный секвенсор 122 BPM\nAUTO PERFORM + MIDI CC", ACCENT),
        (1050, 225, 1410, 360, "loopMIDI Bridge", "Виртуальный порт\nReasonBridge (Bus A)", TEAL),
        (1480, 225, 1832, 360, "Reason 14.1.0 Free", "DubTechno_Reason14\nMaster + SSL Mixer", ACCENT),
    ]
    for x0, y0, x1, y1, title, desc, col in boxes:
        d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=PANEL, outline=col, width=2)
        d.text((x0 + 22, y0 + 20), title, font=F_H2, fill=col)
        d.text((x0 + 22, y0 + 68), desc, font=F_SMALL, fill=TEXT)
    for ax in (490, 980, 1410):
        d.line([(ax + 8, 292), (ax + 62, 292)], fill=ACCENT, width=4)
        d.polygon([(ax + 64, 292), (ax + 48, 282), (ax + 48, 302)], fill=ACCENT)

    # 8 channels grid
    channels = [
        ("CH 1", "Kong Drum Designer", "Dub_909_Kit.kong — 909 бочка, хэты, перкуссия"),
        ("CH 2", "Monotone Bass", "Dub_Sub_Bass.repatch — глубокий моно суб-бас"),
        ("CH 3", "Europa #1 (Chords)", "Dub_Chord_Stab.repatch — аккорды Ladder 24dB"),
        ("CH 4", "Europa #2 (Pad)", "Dub_Deep_Pad.repatch — тёплый аналоговый пэд"),
        ("CH 5", "Send FX: The Echo", "Ленточный даб-дилей и кнопка DUB THROW!"),
        ("CH 6", "Send FX: RV7000 MkII", "Hall / Plate пространство для аккордов и перкуссии"),
        ("CH 7", "Europa #3 (Arp)", "Detroit_Arp_Pluck.repatch — полиритмичный плак"),
        ("CH 8", "Europa #4 (Atmo)", "Dub_Atmo_FX.repatch — фоновые текстуры и свипы"),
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
    img, d = base_canvas(5, 6, "REASON-MCP // ДВУСТОРОННЯЯ ТЕЛЕМЕТРИЯ")
    d.text((88, 130), "Живое подключение к открытому проекту Reason 14", font=F_H1, fill=TEXT)

    # Left panel: real JSON telemetry captured from live Reason 14.1.0
    d.rounded_rectangle([88, 225, 1000, 825], radius=14, fill=(14, 18, 24), outline=TEAL, width=2)
    d.text((120, 248), "LIVE TELEMETRY // reason_status()", font=F_MONO_B, fill=TEAL)
    d.line([(120, 288), (968, 288)], fill=BORDER, width=1)

    lines = [
        ('Reason Version', '"14.1.0"'),
        ('Document Name', '"DubTechno_Reason14_Master"'),
        ('Tempo BPM', '122.0'),
        ('Main Codec', 'CONNECTED  (220 items reported)'),
        ('Mixer Codec', 'CONNECTED  (505 items reported)'),
        ('Device Scope', '"se.propellerheads.Europa"'),
        ('Target Track', '"Atmo FX"'),
        ('Master Section', 'LOCKED & READY (SSL 9000k)'),
    ]
    ly = 316
    for k, v in lines:
        d.text((124, ly), f"{k:<16} :", font=F_MONO, fill=MUTED)
        col = ACCENT if "CONNECTED" in v or "14.1.0" in v else TEXT
        d.text((400, ly), v, font=F_MONO_B, fill=col)
        ly += 60

    # Right panel: capabilities
    d.rounded_rectangle([1040, 225, 1832, 825], radius=14, fill=PANEL, outline=BORDER, width=2)
    d.text((1076, 252), "Что даёт связка Controller + MCP", font=F_H2, fill=ACCENT)

    items = [
        ("SSL-микшер в реальном времени", "Точные уровни каналов в дБ, панорама, HPF/LPF фильтры и компрессия шины."),
        ("Синтез и саунд-дизайн", "Доступ к параметрам Europa, Monotone, Kong и эффектов по имени параметра."),
        ("Управление транспортом", "Старт, стоп, петли, темп и переключение дорожек прямо из ИИ-ассистента."),
        ("Чистый MIDI-экспорт", "Готовые аранжировки на 128 и 160 тактов в exports/ и tracks/."),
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
    d.text((88, 160), "Запуск за 3 шага на Windows", font=F_H1, fill=TEXT)

    steps = [
        ("01", "Создай порт ReasonBridge в loopMIDI", "Подключи Bus A в Reason 14 → Other Controls"),
        ("02", "Открой DubTechno_Reason14_Master.reasonfree", "Все 8 каналов, 6 патчей и SSL-микшер уже настроены"),
        ("03", "Запусти start_controller.bat", "Открой http://127.0.0.1:8765, выбери ReasonBridge и жми PLAY!"),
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


# Chapters: (type, draw_or_trim, ru_sub_text, ru_tts_phonetic, kicker, caption)
CHAPTERS = [
    (
        "slide",
        draw_slide_intro,
        "Привет! Это живой обзор Reason 14 Dub Techno Controller — открытого 8-канального MIDI-секвенсора и веб-пульта для Reason 14 Free.",
        "Привет! Это живой обзор Ризон четырнадцать Даб Техно Контроллер — открытого восьмиканального миди-секвенсора и веб-пульта для Ризон четырнадцать Фри.",
        "",
        "",
    ),
    (
        "slide",
        draw_slide_arch,
        "Лёгкий Python-движок в реальном времени шлёт ноты и автоматизацию через loopMIDI на 8 каналов Bus A: Kong 909, Monotone Sub, 4x Europa, The Echo и RV7000.",
        "Лёгкий Пайтон-движок в реальном времени отправляет ноты и автоматизацию через виртуальный порт луп-миди на восемь каналов Бас Эй: ударные Конг девятьсот девять, моно суб-бас Монотон, четыре синтезатора Европа, ленточный дилей Зэ Эко и ревербератор Ар-Ви семь тысяч.",
        "",
        "",
    ),
    (
        "screencast",
        (8.2, 22.8),
        "Смотрим пульт в деле: выбираем порт ReasonBridge, жмём PLAY — Reason 14 сразу играет. Переключаемся на сцену Deep Groove и меняем пресеты Sound Designer.",
        "Смотрим пульт в деле: выбираем порт Ризон Бридж, жмём Плэй, и Ризон четырнадцать сразу начинает играть. Переключаемся на сцену Дип Грув и одним кликом меняем пресеты Саунд Дизайнера: Дип Саб, Бэйсик Чэннел Стэб и Классик Тэйп Даб.",
        "LIVE SCREENCAST // REASONBRIDGE 1",
        "Запуск секвенсора, сцены и пресеты Sound Designer",
    ),
    (
        "screencast",
        (22.8, 41.2),
        "Плавно открываем фильтр Cutoff и посыл на дилей, жмём DUB THROW!, мьютируем ударные в яме Dub Breakdown, выходим на Peak и экспортируем 128-тактовый .MID.",
        "Дальше плавно открываем фильтр аккордов Катофф и посыл на дилей, нажимаем Даб Троу для фирменного ленточного эха, мьютируем ударные в яме Даб Брейкдаун, выходим на Пик и в один клик экспортируем готовый стодвадцативосьмитактовый миди-файл.",
        "LIVE SCREENCAST // REAL-TIME FX & EXPORT",
        "Свип фильтров, DUB THROW!, мьюты каналов и экспорт .MID",
    ),
    (
        "slide",
        draw_slide_mcp,
        "В связке с reason-MCP доступна двусторонняя связь с Reason 14.1: сейчас подключено 220 параметров стойки и 505 параметров SSL-микшера.",
        "А в связке с Ризон Эм-Си-Пи контроллер получает двустороннюю связь с Ризон четырнадцать один: прямо сейчас подключено двести двадцать параметров стойки и пятьсот пять параметров Эс-Эс-Эль микшера — можно управлять громкостью, фильтрами и синтезом с точностью до герц и децибел.",
        "",
        "",
    ),
    (
        "slide",
        draw_slide_outro,
        "Проект открыт под лицензией MIT: шаблон Reason 14, 6 патчей, веб-пульт и MIDI-аранжировки. Запускай start_controller.bat и собирай свой даб-техно сет!",
        "Весь проект открыт под лицензией Эм-Ай-Ти: готовый шаблон Ризон четырнадцать, шесть настроенных патчей, веб-пульт и миди-аранжировки. Запускай старт контроллер и собирай свой даб-техно сет!",
        "",
        "",
    ),
]


def synthesize_dub_techno_bed(out_wav: Path, total_sec: float, bpm: float = 122.0, sr: int = 44100) -> None:
    """
    Generate a warm, deep, studio-grade 122 BPM Berlin/Detroit dub techno soundtrack
    (16-bar loop seamlessly tiled to total_sec) using pure Python stdlib math/array.
    """
    step_sec = 60.0 / bpm / 4.0  # 16th note (~0.12295s)
    loop_bars = 8
    loop_steps = loop_bars * 16
    loop_sec = loop_steps * step_sec
    n_loop = int(round(loop_sec * sr))

    left = [0.0] * n_loop
    right = [0.0] * n_loop

    # Delay buffers for stereo ping-pong tape dub delay (3/16 dotted = 3 steps)
    delay_l_samples = int(round(3.0 * step_sec * sr))
    delay_r_samples = int(round(6.0 * step_sec * sr))
    dub_send_l = [0.0] * n_loop
    dub_send_r = [0.0] * n_loop

    rng = random.Random(42)

    # 1. 909 Kick on every quarter note (steps 0, 4, 8, 12)
    kick_len = int(0.32 * sr)
    for s in range(0, loop_steps, 4):
        start = int(round(s * step_sec * sr))
        phase = 0.0
        for i in range(kick_len):
            t = i / sr
            freq = 45.0 + 115.0 * math.exp(-t * 34.0)
            phase += 2.0 * math.pi * freq / sr
            env = math.exp(-t * 9.5) * (1.0 - math.exp(-t * 900.0))
            val = math.tanh(math.sin(phase) * 1.55) * env * 0.52
            idx = (start + i) % n_loop
            left[idx] += val
            right[idx] += val

    # 2. Swinging 909 closed hi-hats + offbeat open hat
    for s in range(loop_steps):
        if s % 4 == 2:  # offbeat hat
            dur = 0.14 if (s % 8 == 6) else 0.055
            gain = 0.12 if (s % 8 == 6) else 0.085
            swing_off = int(0.014 * sr)
        elif s % 2 == 1:  # ghost 16th hat
            dur = 0.032
            gain = 0.042
            swing_off = int(0.018 * sr)
        else:
            continue
        start = int(round(s * step_sec * sr)) + swing_off
        hlen = int(dur * sr)
        hp_prev = 0.0
        pan = 0.44 if (s % 2 == 0) else 0.56
        for i in range(hlen):
            t = i / sr
            n = rng.uniform(-1.0, 1.0)
            hp = n - 0.85 * hp_prev
            hp_prev = n
            val = hp * math.exp(-t / (dur * 0.35)) * gain
            idx = (start + i) % n_loop
            left[idx] += val * (1.0 - pan) * 1.4
            right[idx] += val * pan * 1.4

    # 3. Deep mono sub-bass (C1=32.7Hz, G1=49Hz, Bb1=58.3Hz, Eb1=38.9Hz)
    sub_notes = [
        (0, 6, 32.70), (6, 4, 32.70), (10, 6, 49.00),
        (16, 6, 32.70), (22, 4, 38.89), (26, 6, 43.65),
    ]
    for bar_pair in range(loop_bars // 2):
        base_step = bar_pair * 32
        for st, dur_st, freq in sub_notes:
            start = int(round((base_step + st) * step_sec * sr))
            blen = int(round(dur_st * step_sec * sr))
            for i in range(blen):
                t = i / sr
                env = min(1.0, t / 0.018) * math.exp(-t * 2.2)
                # Duck slightly on kick
                val = (0.75 * math.sin(2.0 * math.pi * freq * t) + 0.25 * math.sin(4.0 * math.pi * freq * t)) * env * 0.28
                idx = (start + i) % n_loop
                left[idx] += val
                right[idx] += val

    # 4. Warm Cm9 dub chord stabs (C3, Eb3, G3, Bb3, D4) with resonant LP filter -> into dub delay send
    chord_freqs = [130.81, 155.56, 196.00, 233.08, 293.66]
    stab_steps = [2, 11, 18, 29, 34, 43, 50, 61, 66, 75, 82, 93, 98, 107, 114, 125]
    stab_len = int(0.42 * sr)
    for si, s in enumerate(stab_steps):
        start = int(round(s * step_sec * sr))
        # Slowly open and close filter across the 8-bar loop
        bar_pos = s / float(loop_steps)
        cutoff_base = 420.0 + 780.0 * (0.5 - 0.5 * math.cos(2.0 * math.pi * bar_pos))
        lp_l = 0.0
        lp_r = 0.0
        for i in range(stab_len):
            t = i / sr
            env = min(1.0, t / 0.008) * math.exp(-t * 7.2)
            fc = cutoff_base * (0.35 + 1.45 * math.exp(-t * 11.0))
            alpha = min(0.95, 2.0 * math.pi * fc / sr)
            sig_l = 0.0
            sig_r = 0.0
            for ci, f in enumerate(chord_freqs):
                # Slight analog detune between L and R
                dl = math.sin(2.0 * math.pi * f * (1.0 - 0.0025 * (ci - 2)) * t)
                dr = math.sin(2.0 * math.pi * f * (1.0 + 0.0025 * (ci - 2)) * t)
                # Saw-like warmth via 2nd & 3rd harmonics
                dl += 0.45 * math.sin(4.0 * math.pi * f * t) + 0.22 * math.sin(6.0 * math.pi * f * t)
                dr += 0.45 * math.sin(4.0 * math.pi * f * 1.003 * t) + 0.22 * math.sin(6.0 * math.pi * f * 0.997 * t)
                sig_l += dl
                sig_r += dr
            lp_l += alpha * (sig_l * 0.14 - lp_l)
            lp_r += alpha * (sig_r * 0.14 - lp_r)
            vl = lp_l * env * 0.30
            vr = lp_r * env * 0.30
            idx = (start + i) % n_loop
            left[idx] += vl
            right[idx] += vr
            dub_send_l[idx] += vl * 0.92
            dub_send_r[idx] += vr * 0.92

    # 5. Stereo ping-pong tape dub delay with warm low-pass feedback (2 passes for seamless wrap)
    dl_buf = [0.0] * n_loop
    dr_buf = [0.0] * n_loop
    fb = 0.54
    flt_l = 0.0
    flt_r = 0.0
    for _pass in range(2):
        for i in range(n_loop):
            src_l = dub_send_l[i] + dr_buf[(i - delay_l_samples) % n_loop] * fb
            src_r = dub_send_r[i] + dl_buf[(i - delay_r_samples) % n_loop] * fb
            # Warm tape damping LP
            flt_l += 0.26 * (src_l - flt_l)
            flt_r += 0.26 * (src_r - flt_r)
            dl_buf[i] = math.tanh(flt_l * 1.15)
            dr_buf[i] = math.tanh(flt_r * 1.15)

    for i in range(n_loop):
        left[i] = math.tanh((left[i] + dl_buf[i] * 0.55) * 1.05) * 0.78
        right[i] = math.tanh((right[i] + dr_buf[i] * 0.55) * 1.05) * 0.78

    # Tile loop to total_sec with smooth fade-in (1.2s) and fade-out (2.5s)
    total_samples = int(round(total_sec * sr))
    fade_in = int(1.2 * sr)
    fade_out = int(2.5 * sr)
    pcm = array.array("h")
    for i in range(total_samples):
        idx = i % n_loop
        g = 1.0
        if i < fade_in:
            g = i / float(fade_in)
        elif i > total_samples - fade_out:
            g = max(0.0, (total_samples - i) / float(fade_out))
        l_int = max(-32767, min(32767, int(left[idx] * g * 32767)))
        r_int = max(-32767, min(32767, int(right[idx] * g * 32767)))
        pcm.append(l_int)
        pcm.append(r_int)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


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


def synth_voice_sapi(text: str, out_wav: Path) -> None:
    """Offline Windows SAPI5 Russian speech synthesis (Microsoft Irina Desktop)."""
    txt_file = out_wav.with_suffix(".txt")
    txt_file.write_text(text, encoding="utf-8")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.SelectVoice('Microsoft Irina Desktop'); "
        "$s.Rate = 1; "
        f"$s.SetOutputToWaveFile('{out_wav.as_posix()}'); "
        f"$t = Get-Content -Raw -Encoding UTF8 '{txt_file.as_posix()}'; "
        "$s.Speak($t); "
        "$s.Dispose();"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


async def synth_voices() -> List[Path]:
    paths: List[Path] = []
    for idx, (_, _, _, tts_text, _, _) in enumerate(CHAPTERS, start=1):
        wav_path = WORK_DIR / f"voice_{idx:02d}.wav"
        synth_voice_sapi(tts_text, wav_path)
        paths.append(wav_path)
    return paths


def main() -> None:
    if not LIVE_SCREENCAST.exists():
        raise FileNotFoundError(f"Live screencast not found: {LIVE_SCREENCAST}")

    print("1/5 Generating Russian studio voiceover (offline SAPI5 + broadcast EQ)...")
    voice_paths = asyncio.run(synth_voices())

    print("2/5 Building 1080p video chapters (slides + live screencast)...")
    video_segments: List[Path] = []
    voice_segments: List[Path] = []
    srt_entries: List[str] = []
    cursor = 0.0
    pad_pre = 0.35
    pad_post = 0.65

    for idx, ((kind, payload, ru_sub, _, kicker, caption), vpath) in enumerate(zip(CHAPTERS, voice_paths), start=1):
        vdur = probe_duration(vpath)
        seg_dur = pad_pre + vdur + pad_post

        srt_entries.append(
            f"{idx}\n{fmt_srt_time(cursor + pad_pre)} --> {fmt_srt_time(cursor + pad_pre + vdur)}\n{ru_sub}\n"
        )
        cursor += seg_dur

        # Prepare padded voice wav for clean mixing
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
            img = payload(ru_sub)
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
            # Real live screencast segment with speed-match to voiceover + studio HUD overlay
            t_start, t_end = payload
            clip_len = t_end - t_start
            pts_factor = seg_dur / clip_len
            ov_path = WORK_DIR / f"overlay_{idx:02d}.png"
            make_screencast_overlay(idx, len(CHAPTERS), kicker, caption, ru_sub).save(ov_path)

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
    print(f"4/5 Synthesizing 122 BPM dub techno soundtrack ({total_dur:.1f}s)...")
    music_wav = WORK_DIR / "dub_bed_122bpm.wav"
    synthesize_dub_techno_bed(music_wav, total_dur + 0.5, bpm=122.0)

    print("5/5 Mastering audio (voice + sidechain-ducked dub techno) & muxing final MP4...")
    # Sidechain compress music bed when voice speaks, normalize voice clearly on top
    af = (
        "[1:a]volume=1.18,highpass=f=85,acompressor=threshold=-16dB:ratio=3:attack=5:release=60,asplit=2[v_mix][v_sc];"
        "[2:a]volume=0.34[m_in];"
        "[m_in][v_sc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=260:makeup=1[m_duck];"
        "[v_mix][m_duck]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
        "alimiter=limit=0.95[aout]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(merged_video),
            "-i", str(merged_voice),
            "-i", str(music_wav),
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
