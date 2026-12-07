"""
Generate a complete 160-bar (~5:15 at 122 BPM) Detroit / Berlin Dub Techno arrangement
tailored for Reason 14 Free (`DubTechno_Reason14_Master.reasonfree`).

Pure MIDI notes + musical velocity + 16th-note swing (no blind CC overrides,
so your sculpted native patches in `patches/` stay 100% clean and warm).

Track layout (matches Bus A / Mixer channels 1-6):
  Track 1 (Ch 1): Kong       - 909 Drums & Percussion
  Track 2 (Ch 2): Monotone   - Deep Mono Sub Bass
  Track 3 (Ch 3): Europa #1  - Dub Chord Stabs (Cm7 / Abmaj7 / Fm7 / G7sus4)
  Track 4 (Ch 4): Europa #2  - Warm Analog Dub Pad
  Track 5 (Ch 7): Europa #3  - Polyrhythmic Detroit Arp / Pluck
  Track 6 (Ch 8): Europa #4  - Atmospheric Texture & Transition Swells
"""

from __future__ import annotations

import os
import random
from pathlib import Path
from typing import Dict, List, Tuple

import mido

BPM = 122.0
SWING = 0.18
TPB = 480
STEP_TICKS = TPB // 4  # 120 ticks per 16th note
TOTAL_BARS = 160

# Kong pad map (C1..F1)
KICK = 36
RIM = 37
CLAP = 38
CHAT = 39
OHAT = 40
PERC = 41

# Harmonic progression over 8-bar cycles (C minor)
# Each entry: (bass_root_C2, chord_notes_C3_area, pad_notes_C4_area)
CHORD_PROG = [
    # Bars 0-1: Cm7
    (36, [48, 51, 55, 58], [60, 67, 70]),
    # Bars 2-3: Cm7 (1st inversion)
    (36, [51, 55, 58, 60], [60, 63, 70]),
    # Bars 4-5: Fm7 (warm subdominant shift)
    (41, [53, 56, 60, 63], [60, 65, 68]),
    # Bars 6-7: Abmaj7 -> G7sus4 tension return
    (44, [51, 55, 56, 60], [58, 63, 67]),
]


def section_for_bar(bar: int) -> str:
    if bar < 16:
        return "intro"
    if bar < 48:
        return "groove_a"
    if bar < 64:
        return "breakdown_1"
    if bar < 104:
        return "peak_main"
    if bar < 120:
        return "breakdown_2"
    if bar < 144:
        return "peak_final"
    return "outro"


def build_arrangement(output_path: Path) -> Path:
    rng = random.Random(1408)
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)

    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("track_name", name="Deep Detroit Signals (122 BPM)", time=0))
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0))
    meta.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    mid.tracks.append(meta)

    # Map logical track index -> (track_name, midi_channel_0based)
    tracks_spec = [
        ("Ch1_Kong_Drums", 0),
        ("Ch2_Monotone_SubBass", 1),
        ("Ch3_Europa_DubChords", 2),
        ("Ch4_Europa_DubPad", 3),
        ("Ch7_Europa_DetroitArp", 6),
        ("Ch8_Europa_AtmoFX", 7),
    ]
    events: Dict[int, List[Tuple[int, int, mido.Message]]] = {i: [] for i in range(len(tracks_spec))}

    def add_note(track_idx: int, abs_step: int, note: int, vel: int, dur_steps: float, apply_swing: bool = True) -> None:
        ch = tracks_spec[track_idx][1]
        step_in_bar = abs_step % 16
        swing_t = int(STEP_TICKS * SWING) if (apply_swing and step_in_bar % 2 == 1) else 0
        on_t = abs_step * STEP_TICKS + swing_t
        off_t = on_t + max(24, int(dur_steps * STEP_TICKS))
        v = max(1, min(127, int(vel)))
        events[track_idx].append((on_t, 1, mido.Message("note_on", channel=ch, note=note, velocity=v)))
        events[track_idx].append((off_t, 0, mido.Message("note_off", channel=ch, note=note, velocity=0)))

    arp_scale = [0, 3, 7, 10, 12, 15]

    for bar in range(TOTAL_BARS):
        sec = section_for_bar(bar)
        prog_idx = (bar % 8) // 2
        bass_root, chord_notes, pad_notes = CHORD_PROG[prog_idx]

        # Section phrase helpers
        is_pre_drop_fill = bar in (15, 31, 47, 63, 83, 103, 119, 143)
        is_mini_drop = bar in (84, 85)

        for step in range(16):
            abs_step = bar * 16 + step

            # ================= 1. DRUMS (Kong, Ch 1) =================
            # Kick
            kick_active = sec in ("groove_a", "peak_main", "peak_final") or (sec == "outro" and bar < 152)
            if is_mini_drop:
                kick_active = False
            if is_pre_drop_fill and step >= 12:
                kick_active = False

            if kick_active and step in (0, 4, 8, 12):
                vel = 118 if step == 0 else 110
                if sec == "outro":
                    vel = int(vel * max(0.55, 1.0 - (bar - 144) * 0.05))
                add_note(0, abs_step, KICK, vel, 0.8, apply_swing=False)

            # Ghost kick on end of 4-bar phrases in peak
            if sec in ("peak_main", "peak_final") and not is_mini_drop and (bar % 4 == 3) and step == 14:
                add_note(0, abs_step, KICK, 80, 0.5)

            # Closed 16th hat groove
            hat_active = (
                (sec == "intro" and bar >= 8)
                or sec in ("groove_a", "peak_main", "peak_final")
                or (sec == "breakdown_1" and bar >= 60)
                or (sec == "outro" and bar < 156)
            )
            if hat_active:
                hat_pattern = [40, 56, 34, 68, 38, 60, 34, 72, 42, 58, 34, 74, 38, 54, 36, 66]
                hv = hat_pattern[step] + rng.randint(-4, 4)
                if sec in ("intro", "breakdown_1"):
                    hv = int(hv * 0.62)
                elif sec == "outro":
                    hv = int(hv * max(0.35, 1.0 - (bar - 144) * 0.04))
                add_note(0, abs_step, CHAT, hv, 0.35)

            # Offbeat Open Hat
            if sec in ("groove_a", "peak_main", "peak_final") and not is_mini_drop and step in (2, 6, 10, 14):
                if sec != "groove_a" or bar >= 24:
                    ov = 84 if step in (2, 10) else 74
                    add_note(0, abs_step, OHAT, ov, 0.9)

            # Clap (2 & 4 in peaks, plus fills)
            if sec in ("peak_main", "peak_final") and not is_mini_drop and step in (4, 12):
                add_note(0, abs_step, CLAP, 78 + rng.randint(-4, 4), 0.6)

            # Dub Rimshot (syncopated + phrase fills)
            if sec in ("groove_a", "peak_main", "peak_final", "breakdown_2"):
                if (bar % 2 == 0 and step == 11) or (bar % 2 == 1 and step == 6):
                    add_note(0, abs_step, RIM, 84, 0.5)
            if is_pre_drop_fill and step in (10, 12, 14):
                add_note(0, abs_step, RIM, 74 + (step - 10) * 6, 0.4)

            # Shaker / Perc
            if sec in ("peak_main", "peak_final") and step in (3, 7, 11, 15):
                add_note(0, abs_step, PERC, 56 + (step % 4) * 6, 0.35)

            # ================= 2. SUB BASS (Monotone, Ch 2) =================
            if sec in ("groove_a", "peak_main", "peak_final") or (sec == "outro" and bar < 150):
                b_mod = bar % 2
                if b_mod == 0:
                    b_map = {
                        0: (bass_root, 104, 1.8),
                        3: (bass_root, 88, 1.4),
                        6: (bass_root + 3, 84, 1.5),
                        10: (bass_root, 96, 2.0),
                        14: (bass_root - 2, 80, 1.4),
                    }
                else:
                    b_map = {
                        0: (bass_root, 106, 1.8),
                        3: (bass_root, 86, 1.4),
                        6: (bass_root + 5, 86, 1.5),
                        10: (bass_root + 3, 92, 1.8),
                        13: (bass_root, 82, 1.2),
                    }
                if step in b_map and not (is_pre_drop_fill and step >= 12):
                    bn, bv, bd = b_map[step]
                    if sec == "outro":
                        bv = int(bv * 0.72)
                    add_note(1, abs_step, bn, bv, bd)
            elif sec == "breakdown_2" and step == 0 and (bar % 2 == 0):
                # Deep single sub pulse on downbeat in 2nd breakdown
                add_note(1, abs_step, bass_root, 90, 6.0)

            # ================= 3. DUB CHORD STABS (Europa #1, Ch 3) =================
            bar4 = bar % 4
            stab_patterns = {
                0: {3: (96, 1.1), 11: (78, 0.8)},
                1: {6: (92, 1.0), 14: (74, 0.8)},
                2: {3: (98, 1.2), 10: (84, 0.9)},
                3: {5: (90, 1.1), 13: (76, 0.8)},
            }
            if sec == "intro":
                if bar >= 4 and step == 3 and (bar % 2 == 0):
                    for n in chord_notes:
                        add_note(2, abs_step, n, 72 + (bar - 4), 1.4)
            elif sec in ("breakdown_1", "breakdown_2"):
                hit = stab_patterns[bar4].get(step)
                if hit:
                    cv, cd = hit
                    for n in chord_notes:
                        add_note(2, abs_step, n, int(cv * 0.88), cd * 1.9)
            elif sec == "outro":
                if bar < 158 and step == 3 and (bar % 2 == 0):
                    fade = max(45, int(86 - (bar - 144) * 3))
                    for n in chord_notes:
                        add_note(2, abs_step, n, fade, 1.6)
            else:
                hit = stab_patterns[bar4].get(step)
                if hit:
                    cv, cd = hit
                    cv = max(55, min(118, cv + rng.randint(-6, 6)))
                    for n in chord_notes:
                        add_note(2, abs_step, n, cv, cd)

            # ================= 4. WARM ANALOG PAD (Europa #2, Ch 4) =================
            if step == 0 and (bar % 4 == 0) and bar < 156:
                pv = 66 if sec in ("intro", "breakdown_1", "breakdown_2", "outro") else 52
                for n in pad_notes:
                    add_note(3, abs_step, n, pv, 60.0, apply_swing=False)

            # ================= 5. POLYRHYTHMIC DETROIT ARP (Europa #3, Ch 7) =================
            arp_root = 60  # C4
            if sec == "groove_a" and bar >= 32:
                if abs_step % 5 == 0 and step not in (0, 8):
                    deg = arp_scale[(abs_step // 5) % len(arp_scale)]
                    add_note(4, abs_step, arp_root + deg, 60 + rng.randint(-4, 6), 0.75)
            elif sec == "breakdown_1":
                if abs_step % 6 == 2:
                    deg = arp_scale[(abs_step // 6) % len(arp_scale)]
                    add_note(4, abs_step, arp_root + deg, 68, 1.3)
            elif sec in ("peak_main", "peak_final") and not is_mini_drop:
                if abs_step % 3 == 0:
                    deg = arp_scale[(abs_step // 3) % len(arp_scale)]
                    av = 70 + ((abs_step // 3) % 4) * 7
                    add_note(4, abs_step, arp_root + deg, av, 0.65)
            elif sec == "breakdown_2" and bar >= 112:
                if abs_step % 4 == 2:
                    deg = arp_scale[(abs_step // 4) % 4]
                    add_note(4, abs_step, arp_root + deg, 62, 1.1)

            # ================= 6. ATMO FX & TRANSITIONS (Europa #4, Ch 8) =================
            if step == 0 and (bar % 8 == 0) and bar < 152:
                add_note(5, abs_step, 72, 42, 118.0, apply_swing=False)  # C5 airy bed
            if is_pre_drop_fill and step == 4:
                add_note(5, abs_step, 67, 64, 11.0, apply_swing=False)   # G4 transition swell

    for idx, (name, _) in enumerate(tracks_spec):
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=name, time=0))
        evs = sorted(events[idx], key=lambda item: (item[0], item[1]))
        last_t = 0
        for abs_t, _, msg in evs:
            delta = max(0, abs_t - last_t)
            tr.append(msg.copy(time=delta))
            last_t = abs_t
        tr.append(mido.MetaMessage("end_of_track", time=0))
        mid.tracks.append(tr)

    os.makedirs(output_path.parent, exist_ok=True)
    mid.save(str(output_path))
    return output_path


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "Deep_Detroit_Signals_122bpm.mid"
    saved = build_arrangement(out)
    mf = mido.MidiFile(str(saved))
    print(f"Generated: {saved}")
    print(f"Duration:  {mf.length:.1f}s ({mf.length / 60:.2f} min) | Tracks: {len(mf.tracks)}")
    for t in mf.tracks:
        note_ons = sum(1 for m in t if m.type == "note_on" and m.velocity > 0)
        print(f"  - {t.name:28s}: {note_ons:4d} notes")
