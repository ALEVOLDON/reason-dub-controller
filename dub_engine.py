"""
Dub Techno MIDI Sequencer & Live Controller for Reason 14 Free.

Channel layout (Hardware Interface -> Advanced MIDI Bus A):
  Ch 1 (0): Kong       - 909 Drums (C1=Kick, C#1=Rim, D1=Clap, D#1=CHat, E1=OHat, F1=Shaker)
  Ch 2 (1): Monotone   - Deep Sub Bass
  Ch 3 (2): Europa #1  - Dub Techno Minor Chord Stabs
  Ch 4 (3): Europa #2  - Tape / Atmospheric Pad
  Ch 5 (4): The Echo   - Tape Dub Delay (Feedback, Filter, Drive, Wobble)
  Ch 6 (5): RV7000     - Dub Reverb (Decay, HF Damp)
  Ch 7 (6): Europa #3  - Polyrhythmic Detroit Arp / Pluck
  Ch 8 (7): Europa #4  - Tape Atmosphere / Transition Sweeps
"""

from __future__ import annotations

import math
import os
import random
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import mido

from sound_presets import SOUND_PRESETS, get_presets_catalog

# Reason 14 default MIDI Implementation Chart CCs
CC_MONOTONE_FILTER_FREQ = 74
CC_MONOTONE_FILTER_RES = 71

CC_EUROPA_FILTER_FREQ = 74
CC_EUROPA_FILTER_RES = 71
CC_EUROPA_AMP_RELEASE = 72

CC_PAD_FILTER_FREQ = 74

# Reason 14 The Echo (Ch 5) & RV7000 MkII (Ch 6) default CCs
CC_ECHO_FEEDBACK = 14
CC_ECHO_DRIVE = 19
CC_ECHO_FILTER_FREQ = 21
CC_RV7000_DECAY = 70
CC_RV7000_HF_DAMP = 71

# Kong pad note map (C1 = 36 .. F1 = 41)
DRUM_KICK = 36   # Ch 1
DRUM_RIM = 37    # Ch 2
DRUM_CLAP = 38   # Ch 3
DRUM_CHAT = 39   # Ch 4
DRUM_OHAT = 40   # Ch 5
DRUM_PERC = 41   # Ch 6

SCENES = ("intro", "deep_groove", "dub_breakdown", "peak", "outro")

# 128-bar full track arrangement plan (bar_start, scene_name)
ARRANGEMENT_PLAN: List[Tuple[int, str]] = [
    (0, "intro"),          # Bars 1-16
    (16, "deep_groove"),   # Bars 17-48
    (48, "dub_breakdown"), # Bars 49-64
    (64, "peak"),          # Bars 65-104
    (104, "deep_groove"),  # Bars 105-116
    (116, "outro"),        # Bars 117-128
]


@dataclass
class DubState:
    bpm: float = 122.0
    swing: float = 0.18          # 0.0 .. 0.35
    root_note: int = 48          # C3 (sub bass plays root_note - 12 = C2 = 36)
    scene: str = "deep_groove"
    auto_arrange: bool = False
    auto_perform: bool = False
    send_cc: bool = True         # When False, sends only MIDI notes (never touches synth/FX knobs)
    chord_cutoff: int = 46       # 0..127 warm dark base cutoff for Europa #1
    chord_res: int = 18          # 0..127 low resonance to avoid digital ringing
    dub_delay_send: int = 56     # 0..127 The Echo Feedback (Ch5)
    dub_reverb_send: int = 50    # 0..127 RV7000 Decay (Ch6)
    filter_lfo_depth: int = 16   # 0..50 gentle organic filter sweep
    mutes: Dict[str, bool] = field(
        default_factory=lambda: {
            "drums": False,
            "bass": False,
            "chords": False,
            "pad": False,
            "arp": False,
            "fx": False,
        }
    )
    playing: bool = False
    port_name: str = ""
    current_bar: int = 0
    current_step: int = 0
    dub_throw_until_step: int = -1
    active_presets: Dict[str, str] = field(
        default_factory=lambda: {
            "monotone": "",
            "europa_chords": "",
            "europa_pad": "",
            "the_echo": "",
        }
    )


def build_minor9_chord(root: int, inversion: int = 0) -> List[int]:
    """Warm, clean 4-note Detroit/Berlin dub techno minor 7th voicing."""
    # Root, minor 3rd, 5th, minor 7th (cleaner and less metallic than dense 5-note stacks)
    intervals = [0, 3, 7, 10]
    notes = [root + i for i in intervals]
    if inversion == 1:
        notes[0] += 12
    elif inversion == 2:
        notes = [root + 3, root + 7, root + 10, root + 14]  # soft m9 without root clutter
    return sorted(notes)


def get_scene_for_bar(bar: int) -> str:
    scene = "intro"
    for start_bar, name in ARRANGEMENT_PLAN:
        if bar >= start_bar:
            scene = name
    return scene


def generate_step_events(
    state: DubState,
    bar: int,
    step: int,
    rng: random.Random,
) -> Tuple[List[Tuple[int, int, int, float]], List[Tuple[int, int, int]]]:
    """
    Generate note events and CC events for a single 16th-note step.

    Returns:
      notes: list of (channel_0based, note, velocity, duration_in_steps)
      ccs:   list of (channel_0based, cc_number, value)
    """
    notes: List[Tuple[int, int, int, float]] = []
    ccs: List[Tuple[int, int, int]] = []

    scene = get_scene_for_bar(bar % 128) if state.auto_arrange else state.scene
    total_steps = bar * 16 + step

    # Organic slow LFO across 8 bars (128 steps)
    lfo = math.sin(2.0 * math.pi * (total_steps / 128.0))
    lfo_fast = math.sin(2.0 * math.pi * (total_steps / 32.0))

    # Scene multipliers
    scene_cutoff_offset = {
        "intro": -18,
        "deep_groove": 0,
        "dub_breakdown": 16,
        "peak": 12,
        "outro": -22,
    }.get(scene, 0)

    scene_delay_offset = {
        "intro": 18,
        "deep_groove": 0,
        "dub_breakdown": 36,
        "peak": 10,
        "outro": 28,
    }.get(scene, 0)

    scene_reverb_offset = {
        "intro": 20,
        "deep_groove": 0,
        "dub_breakdown": 30,
        "peak": 6,
        "outro": 34,
    }.get(scene, 0)

    # Check active dub throw
    throw_active = total_steps <= state.dub_throw_until_step
    throw_boost = 52 if throw_active else 0

    # --- 1. DRUMS (Ch 1 -> Kong) ---
    if not state.mutes.get("drums", False):
        has_kick = scene in ("deep_groove", "peak")
        has_hats = scene in ("intro", "deep_groove", "peak", "outro")
        has_perc = scene in ("deep_groove", "peak")

        if has_kick and step in (0, 4, 8, 12):
            vel = 118 if step == 0 else 110
            notes.append((0, DRUM_KICK, vel, 0.8))

        # Subtle ghost kick at end of 4-bar phrase in peak
        if scene == "peak" and (bar % 4 == 3) and step == 14:
            notes.append((0, DRUM_KICK, 78, 0.5))

        if has_hats:
            # Classic offbeat open hat
            if step in (2, 6, 10, 14) and scene in ("deep_groove", "peak"):
                vel = 86 if step in (2, 10) else 76
                notes.append((0, DRUM_OHAT, vel, 0.9))
            # 16th closed hat shuffle with dynamics
            hat_vel_map = {
                0: 42, 1: 58, 2: 36, 3: 68,
                4: 40, 5: 62, 6: 35, 7: 72,
                8: 44, 9: 60, 10: 36, 11: 74,
                12: 40, 13: 56, 14: 38, 15: 66,
            }
            vel = hat_vel_map[step]
            if scene in ("intro", "outro"):
                vel = int(vel * 0.65)
            notes.append((0, DRUM_CHAT, vel, 0.4))

        if has_perc:
            # Sparse dub rimshot (great with delay send)
            if (bar % 2 == 0 and step == 11) or (bar % 2 == 1 and step == 6):
                notes.append((0, DRUM_RIM, 88, 0.5))
            # Soft clap on 4 and 12 in peak
            if scene == "peak" and step in (4, 12):
                notes.append((0, DRUM_CLAP, 76, 0.6))
            # Shaker accents
            if step in (3, 7, 11, 15) and scene == "peak":
                notes.append((0, DRUM_PERC, 54 + (step % 3) * 8, 0.4))

    # --- 2. SUB BASS (Ch 2 -> Monotone) ---
    if not state.mutes.get("bass", False) and scene in ("deep_groove", "peak"):
        sub_root = state.root_note - 12  # C2 = 36
        # Deep dub rolling bass pattern (2-bar cycle)
        bar_mod = bar % 2
        if bar_mod == 0:
            bass_steps = {
                0: (sub_root, 104, 1.8),
                3: (sub_root, 88, 1.5),
                6: (sub_root + 3, 82, 1.5),   # minor 3rd
                10: (sub_root, 94, 2.0),
                14: (sub_root - 2, 78, 1.5),  # b7 lead-in
            }
        else:
            bass_steps = {
                0: (sub_root, 106, 1.8),
                3: (sub_root, 86, 1.5),
                6: (sub_root + 5, 84, 1.5),   # 4th
                10: (sub_root + 3, 90, 1.8),  # minor 3rd
                13: (sub_root, 80, 1.2),
            }
        if step in bass_steps:
            b_note, b_vel, b_dur = bass_steps[step]
            notes.append((1, b_note, b_vel, b_dur))

    # --- 3. DUB CHORD STABS (Ch 3 -> Europa #1) ---
    if not state.mutes.get("chords", False):
        # Classic syncopated dub techno chord rhythm (polyrhythmic feel across 4 bars)
        bar4 = bar % 4
        chord_hits = {
            0: {3: (0, 96, 1.2), 11: (0, 80, 0.9)},
            1: {6: (1, 92, 1.1), 14: (0, 74, 0.8)},
            2: {3: (0, 98, 1.3), 10: (2, 84, 1.0)},
            3: {5: (1, 90, 1.2), 13: (0, 76, 0.9)},
        }
        if scene in ("intro", "outro"):
            # Sparser hits in intro/outro
            hit = chord_hits[bar4].get(step)
            if hit and step < 8:
                inv, vel, dur = hit
                chord_root = state.root_note + (5 if bar4 == 2 else 0)
                for n in build_minor9_chord(chord_root, inv):
                    notes.append((2, n, int(vel * 0.8), dur * 1.4))
        elif scene == "dub_breakdown":
            # Longer, lusher chords in breakdown
            hit = chord_hits[bar4].get(step)
            if hit:
                inv, vel, dur = hit
                chord_root = state.root_note + (5 if bar4 == 2 else 0)
                for n in build_minor9_chord(chord_root, inv):
                    notes.append((2, n, vel, dur * 2.2))
        else:
            hit = chord_hits[bar4].get(step)
            if hit:
                inv, vel, dur = hit
                # Occasional subtle human velocity variation
                vel = max(50, min(120, vel + rng.randint(-6, 6)))
                chord_root = state.root_note + (5 if bar4 == 2 else 0)
                for n in build_minor9_chord(chord_root, inv):
                    notes.append((2, n, vel, dur))

    # --- 4. ATMOSPHERIC PAD (Ch 4 -> Europa #2) ---
    if not state.mutes.get("pad", False):
        if step == 0 and (bar % 4 == 0):
            pad_root = state.root_note + 12  # C4
            pad_notes = [pad_root, pad_root + 7, pad_root + 10]  # root, 5th, m7
            if scene == "dub_breakdown":
                pad_notes.append(pad_root + 14)  # add 9th
            pad_vel = 68 if scene in ("intro", "dub_breakdown", "outro") else 52
            for n in pad_notes:
                notes.append((3, n, pad_vel, 62.0))

    # --- 5. POLYRHYTHMIC DETROIT ARP / PLUCK (Ch 7 -> Europa #3, channel index 6) ---
    if not state.mutes.get("arp", False) and scene in ("deep_groove", "dub_breakdown", "peak"):
        arp_scale = [0, 3, 7, 10, 12]
        arp_root = state.root_note + 12  # C4
        if scene == "peak":
            if total_steps % 3 == 0:
                deg = arp_scale[(total_steps // 3) % len(arp_scale)]
                vel = 68 + ((total_steps // 3) % 4) * 8
                notes.append((6, arp_root + deg, vel, 0.7))
        elif scene == "dub_breakdown":
            if total_steps % 6 == 2:
                deg = arp_scale[(total_steps // 6) % len(arp_scale)]
                notes.append((6, arp_root + deg, 64, 1.4))
        elif scene == "deep_groove":
            if total_steps % 5 == 0 and step not in (0, 8):
                deg = arp_scale[(total_steps // 5) % len(arp_scale)]
                notes.append((6, arp_root + deg, 58, 0.8))

    # --- 6. ATMOSPHERE / TRANSITION TEXTURE (Ch 8 -> Europa #4, channel index 7) ---
    if not state.mutes.get("fx", False):
        if step == 0 and (bar % 8 == 0):
            fx_root = state.root_note + 24  # C5 airy overtone
            notes.append((7, fx_root, 42, 120.0))
        if (bar % 8 == 7) and step == 8:
            notes.append((7, state.root_note + 19, 62, 10.0))

    # --- 7. CC AUTOMATION (sent every 2 steps for smooth, low-jitter MIDI) ---
    if state.send_cc and step % 2 == 0:
        cutoff = int(
            state.chord_cutoff
            + scene_cutoff_offset
            + lfo * state.filter_lfo_depth
            + lfo_fast * 6
        )
        cutoff = max(16, min(120, cutoff))

        res = max(6, min(72, int(state.chord_res + lfo_fast * 4)))
        amp_rel = 82 if scene in ("dub_breakdown", "outro") else 42

        # Ch 3 (Europa #1): Filter Freq, Resonance, Release
        ccs.append((2, CC_EUROPA_FILTER_FREQ, cutoff))
        ccs.append((2, CC_EUROPA_FILTER_RES, res))
        ccs.append((2, CC_EUROPA_AMP_RELEASE, amp_rel))

        # Ch 2 (Monotone): warm sub filter movement
        sub_cutoff = max(20, min(54, int(34 + lfo * 8)))
        ccs.append((1, CC_MONOTONE_FILTER_FREQ, sub_cutoff))

        # Ch 4 (Europa #2): dark slow pad filter breathing
        pad_cutoff = max(18, min(78, int(42 + lfo * 14)))
        ccs.append((3, CC_PAD_FILTER_FREQ, pad_cutoff))

        # Ch 7 (Europa #3 Arp): filter movement across scenes
        arp_cutoff = max(24, min(92, int(48 + lfo_fast * 18 + (16 if scene == "peak" else 0))))
        ccs.append((6, CC_EUROPA_FILTER_FREQ, arp_cutoff))
        ccs.append((6, CC_EUROPA_FILTER_RES, 18))

        # Ch 8 (Europa #4 FX): slow atmospheric filter sweep
        fx_cutoff = max(18, min(88, int(38 + lfo * 24 + (20 if (bar % 8 == 7) else 0))))
        ccs.append((7, CC_EUROPA_FILTER_FREQ, fx_cutoff))

        # Ch 5 (The Echo) & Ch 6 (RV7000 MkII) Dub FX automation (warm dark tape tail)
        echo_fb = max(20, min(104, int(state.dub_delay_send + (scene_delay_offset // 2) + (36 if throw_active else 0))))
        echo_filter = max(20, min(78, int(44 + lfo * 12 + (18 if throw_active else 0))))
        echo_drive = 52 if throw_active else 28
        ccs.append((4, CC_ECHO_FEEDBACK, echo_fb))
        ccs.append((4, CC_ECHO_FILTER_FREQ, echo_filter))
        ccs.append((4, CC_ECHO_DRIVE, echo_drive))

        rv_decay = max(24, min(110, int(state.dub_reverb_send + (scene_reverb_offset // 2) + (18 if throw_active else 0))))
        rv_damp = 78 if scene in ("dub_breakdown", "peak") else 92
        ccs.append((5, CC_RV7000_DECAY, rv_decay))
        ccs.append((5, CC_RV7000_HF_DAMP, rv_damp))

    return notes, ccs


class ReasonDubController:
    """Real-time MIDI sequencer that drives Reason 14."""

    def __init__(self) -> None:
        self.state = DubState()
        self._lock = threading.RLock()
        self._port: Optional[mido.ports.BaseOutput] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._active_notes: List[Tuple[float, int, int]] = []  # (off_time, ch, note)

    @staticmethod
    def list_ports() -> List[str]:
        try:
            return list(mido.get_output_names())
        except Exception:
            return []

    def connect(self, port_name: Optional[str] = None) -> str:
        with self._lock:
            ports = self.list_ports()
            chosen = port_name
            if not chosen:
                # Prefer ReasonBridge or loopMIDI if available
                for p in ports:
                    if "reasonbridge" in p.lower() or "loopmidi" in p.lower():
                        chosen = p
                        break
                if not chosen and ports:
                    chosen = ports[0]
            if not chosen:
                raise RuntimeError("No MIDI output ports found.")
            if self._port is not None:
                try:
                    self._panic_unlocked()
                    self._port.close()
                except Exception:
                    pass
                self._port = None
            self._port = mido.open_output(chosen)
            self.state.port_name = chosen
            return chosen

    def _panic_unlocked(self) -> None:
        if self._port is None:
            return
        for _, ch, note in self._active_notes:
            try:
                self._port.send(mido.Message("note_off", channel=ch, note=note, velocity=0))
            except Exception:
                pass
        self._active_notes.clear()
        for ch in range(8):
            try:
                self._port.send(mido.Message("control_change", channel=ch, control=123, value=0))
                self._port.send(mido.Message("control_change", channel=ch, control=120, value=0))
            except Exception:
                pass

    def start(self, port_name: Optional[str] = None) -> None:
        with self._lock:
            if port_name or self._port is None:
                self.connect(port_name or self.state.port_name or None)
            if self.state.playing:
                return
            self._stop_event.clear()
            self.state.playing = True
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            self.state.playing = False
            self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        with self._lock:
            self._panic_unlocked()

    def trigger_dub_throw(self, duration_steps: int = 8) -> None:
        with self._lock:
            cur = self.state.current_bar * 16 + self.state.current_step
            self.state.dub_throw_until_step = cur + duration_steps

    def send_cc(self, channel: int, cc_num: int, value: int) -> None:
        """Send a single MIDI CC message directly to Reason 14 (channel is 0-based: 0..15)."""
        with self._lock:
            if self._port is None:
                self.connect(self.state.port_name or None)
            if self._port is None:
                raise RuntimeError("No MIDI output port connected.")
            ch = max(0, min(15, int(channel)))
            cc = max(0, min(127, int(cc_num)))
            val = max(0, min(127, int(value)))
            self._port.send(mido.Message("control_change", channel=ch, control=cc, value=val))

    def _apply_preset_unlocked(self, instrument: str, preset_name: str) -> None:
        inst = instrument.lower().strip()
        if inst not in SOUND_PRESETS or preset_name not in SOUND_PRESETS[inst]:
            raise ValueError(f"Unknown preset: {instrument}/{preset_name}")
        if self.state.active_presets.get(inst) == preset_name:
            return
        preset = SOUND_PRESETS[inst][preset_name]
        if self._port is None:
            self.connect(self.state.port_name or None)
        if self._port is None:
            raise RuntimeError("No MIDI output port connected.")
        ch = preset["channel"]
        for cc_num, val in preset["ccs"]:
            self._port.send(
                mido.Message("control_change", channel=ch, control=cc_num, value=val)
            )
        sync = preset.get("state_sync") or {}
        if "chord_cutoff" in sync:
            self.state.chord_cutoff = int(sync["chord_cutoff"])
        if "chord_res" in sync:
            self.state.chord_res = int(sync["chord_res"])
        if "dub_delay_send" in sync:
            self.state.dub_delay_send = int(sync["dub_delay_send"])
        self.state.active_presets[inst] = preset_name

    def apply_preset(self, instrument: str, preset_name: str) -> dict:
        """Apply a Reason 14 MIDI CC sound preset."""
        with self._lock:
            # Force re-send when triggered manually by user
            self.state.active_presets[instrument.lower().strip()] = ""
            self._apply_preset_unlocked(instrument, preset_name)
            return self.get_state_dict()

    def _run_auto_perform_step_unlocked(self, bar: int, step: int) -> None:
        """Automatically switch Sound Designer presets and trigger dub throws across the 128-bar arc."""
        if not self.state.auto_perform or not self.state.send_cc:
            return
        bar_in_cycle = bar % 128
        # Trigger automatic dub throws 1 bar before major transitions
        if bar_in_cycle in (15, 47, 63, 103, 115) and step == 8:
            cur = bar * 16 + step
            self.state.dub_throw_until_step = cur + 8
        if step != 0:
            return

        # Bar-based preset choreography
        plan = {
            0:   (("monotone", "deep_sub"), ("europa_chords", "underwater"), ("europa_pad", "dark_ocean"), ("the_echo", "infinite_wash")),
            16:  (("monotone", "deep_sub"), ("europa_chords", "basic_channel"), ("europa_pad", "tape_fog"), ("the_echo", "classic_tape")),
            32:  (("monotone", "punchy_dub"), ("europa_chords", "deepchord_warm"), ("europa_pad", "tape_fog"), ("the_echo", "classic_tape")),
            48:  (("monotone", "deep_sub"), ("europa_chords", "underwater"), ("europa_pad", "airy_haze"), ("the_echo", "infinite_wash")),
            64:  (("monotone", "punchy_dub"), ("europa_chords", "detroit_bright"), ("europa_pad", "airy_haze"), ("the_echo", "classic_tape")),
            84:  (("monotone", "dark_acid"), ("europa_chords", "detroit_bright"), ("europa_pad", "tape_fog"), ("the_echo", "tight_dub")),
            104: (("monotone", "deep_sub"), ("europa_chords", "deepchord_warm"), ("europa_pad", "tape_fog"), ("the_echo", "classic_tape")),
            116: (("monotone", "deep_sub"), ("europa_chords", "underwater"), ("europa_pad", "dark_ocean"), ("the_echo", "infinite_wash")),
        }
        # Find active cue for current bar
        active_cue = plan[0]
        for cue_bar in sorted(plan):
            if bar_in_cycle >= cue_bar:
                active_cue = plan[cue_bar]
        for inst, preset_name in active_cue:
            self._apply_preset_unlocked(inst, preset_name)

    def update_state(self, patch: dict) -> dict:
        with self._lock:
            if "bpm" in patch:
                self.state.bpm = max(90.0, min(150.0, float(patch["bpm"])))
            if "swing" in patch:
                self.state.swing = max(0.0, min(0.35, float(patch["swing"])))
            if "root_note" in patch:
                self.state.root_note = max(36, min(60, int(patch["root_note"])))
            if "scene" in patch and patch["scene"] in SCENES:
                self.state.scene = patch["scene"]
            if "auto_arrange" in patch:
                self.state.auto_arrange = bool(patch["auto_arrange"])
            if "auto_perform" in patch:
                self.state.auto_perform = bool(patch["auto_perform"])
                if self.state.auto_perform:
                    self.state.auto_arrange = True
                    # Apply the preset matching the current bar immediately if port is connected
                    if self._port is not None:
                        self._run_auto_perform_step_unlocked(self.state.current_bar, 0)
            if "send_cc" in patch:
                self.state.send_cc = bool(patch["send_cc"])
                if not self.state.send_cc:
                    self.state.auto_perform = False
            if "chord_cutoff" in patch:
                self.state.chord_cutoff = max(0, min(127, int(patch["chord_cutoff"])))
            if "chord_res" in patch:
                self.state.chord_res = max(0, min(127, int(patch["chord_res"])))
            if "dub_delay_send" in patch:
                self.state.dub_delay_send = max(0, min(127, int(patch["dub_delay_send"])))
            if "dub_reverb_send" in patch:
                self.state.dub_reverb_send = max(0, min(127, int(patch["dub_reverb_send"])))
            if "filter_lfo_depth" in patch:
                self.state.filter_lfo_depth = max(0, min(50, int(patch["filter_lfo_depth"])))
            if "mutes" in patch and isinstance(patch["mutes"], dict):
                for k, v in patch["mutes"].items():
                    if k in self.state.mutes:
                        self.state.mutes[k] = bool(v)
            if "port_name" in patch and patch["port_name"]:
                if patch["port_name"] != self.state.port_name:
                    self.connect(patch["port_name"])
            return self.get_state_dict()

    def get_state_dict(self) -> dict:
        with self._lock:
            s = self.state
            return {
                "bpm": s.bpm,
                "swing": s.swing,
                "root_note": s.root_note,
                "scene": get_scene_for_bar(s.current_bar % 128) if s.auto_arrange else s.scene,
                "auto_arrange": s.auto_arrange,
                "auto_perform": s.auto_perform,
                "send_cc": s.send_cc,
                "chord_cutoff": s.chord_cutoff,
                "chord_res": s.chord_res,
                "dub_delay_send": s.dub_delay_send,
                "dub_reverb_send": s.dub_reverb_send,
                "filter_lfo_depth": s.filter_lfo_depth,
                "mutes": dict(s.mutes),
                "playing": s.playing,
                "port_name": s.port_name,
                "ports": self.list_ports(),
                "current_bar": s.current_bar,
                "current_step": s.current_step,
                "scenes": list(SCENES),
                "active_presets": dict(s.active_presets),
                "presets_catalog": get_presets_catalog(),
            }

    def _flush_due_note_offs(self, now: float) -> None:
        still_active: List[Tuple[float, int, int]] = []
        for off_t, ch, note in self._active_notes:
            if now >= off_t:
                if self._port is not None:
                    self._port.send(mido.Message("note_off", channel=ch, note=note, velocity=0))
            else:
                still_active.append((off_t, ch, note))
        self._active_notes = still_active

    def _run_loop(self) -> None:
        rng = random.Random(909)
        next_step_time = time.perf_counter()

        while not self._stop_event.is_set():
            now = time.perf_counter()
            with self._lock:
                self._flush_due_note_offs(now)
                step_dur = 60.0 / self.state.bpm / 4.0  # 16th note duration
                bar = self.state.current_bar
                step = self.state.current_step

                # Apply swing on odd 16th steps
                swing_delay = (step_dur * self.state.swing) if (step % 2 == 1) else 0.0
                target_time = next_step_time + swing_delay

            if now < target_time:
                sleep_for = min(0.004, target_time - now)
                if sleep_for > 0:
                    time.sleep(sleep_for)
                continue

            with self._lock:
                if self._port is None:
                    break
                self._run_auto_perform_step_unlocked(bar, step)
                notes, ccs = generate_step_events(self.state, bar, step, rng)

                for ch, cc_num, val in ccs:
                    self._port.send(
                        mido.Message("control_change", channel=ch, control=cc_num, value=val)
                    )

                for ch, note, vel, dur_steps in notes:
                    self._port.send(
                        mido.Message("note_on", channel=ch, note=note, velocity=vel)
                    )
                    off_time = target_time + dur_steps * step_dur
                    self._active_notes.append((off_time, ch, note))

                # Advance step
                step += 1
                if step >= 16:
                    step = 0
                    bar += 1
                self.state.current_step = step
                self.state.current_bar = bar

            next_step_time += step_dur

    def export_full_track_midi(self, output_path: str, bars: int = 128) -> str:
        """
        Export a full multi-track dub techno arrangement as a Standard MIDI File (.mid)
        ready for File -> Import MIDI File in Reason 14.
        """
        with self._lock:
            snap = DubState(
                bpm=self.state.bpm,
                swing=self.state.swing,
                root_note=self.state.root_note,
                scene=self.state.scene,
                auto_arrange=True,
                chord_cutoff=self.state.chord_cutoff,
                chord_res=self.state.chord_res,
                dub_delay_send=self.state.dub_delay_send,
                dub_reverb_send=self.state.dub_reverb_send,
                filter_lfo_depth=self.state.filter_lfo_depth,
                mutes={k: False for k in self.state.mutes},
            )

        tpb = 480  # ticks per beat (quarter note)
        step_ticks = tpb // 4  # 120 ticks per 16th note
        mid = mido.MidiFile(type=1, ticks_per_beat=tpb)

        # Tempo / meta track
        meta_track = mido.MidiTrack()
        meta_track.append(mido.MetaMessage("track_name", name="Dub Techno Master", time=0))
        meta_track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(snap.bpm), time=0))
        meta_track.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
        mid.tracks.append(meta_track)

        track_names = [
            "Ch1_Kong_Drums",
            "Ch2_Monotone_SubBass",
            "Ch3_Europa_DubChords",
            "Ch4_Europa_DubPad",
            "Ch5_TheEcho_Delay",
            "Ch6_RV7000_Reverb",
            "Ch7_Europa_DetroitArp",
            "Ch8_Europa_AtmoFX",
        ]
        # Collect absolute-tick events per channel
        ch_events: Dict[int, List[Tuple[int, int, mido.Message]]] = {i: [] for i in range(8)}
        rng = random.Random(909)

        for bar in range(bars):
            for step in range(16):
                # Trigger automatic dub throws before transitions (bars 47, 63, 103)
                if bar in (47, 63, 103) and step == 8:
                    snap.dub_throw_until_step = bar * 16 + step + 8

                notes, ccs = generate_step_events(snap, bar, step, rng)
                base_tick = (bar * 16 + step) * step_ticks
                swing_ticks = int(step_ticks * snap.swing) if (step % 2 == 1) else 0
                on_tick = base_tick + swing_ticks

                for ch, cc_num, val in ccs:
                    ch_events[ch].append(
                        (on_tick, 0, mido.Message("control_change", channel=ch, control=cc_num, value=val))
                    )
                for ch, note, vel, dur_steps in notes:
                    off_tick = on_tick + max(20, int(dur_steps * step_ticks))
                    ch_events[ch].append(
                        (on_tick, 1, mido.Message("note_on", channel=ch, note=note, velocity=vel))
                    )
                    ch_events[ch].append(
                        (off_tick, 0, mido.Message("note_off", channel=ch, note=note, velocity=0))
                    )

        for ch in range(8):
            tr = mido.MidiTrack()
            tr.append(mido.MetaMessage("track_name", name=track_names[ch], time=0))
            events = sorted(ch_events[ch], key=lambda item: (item[0], item[1]))
            last_tick = 0
            for abs_tick, _, msg in events:
                delta = max(0, abs_tick - last_tick)
                tr.append(msg.copy(time=delta))
                last_tick = abs_tick
            tr.append(mido.MetaMessage("end_of_track", time=0))
            mid.tracks.append(tr)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        mid.save(output_path)
        return output_path
