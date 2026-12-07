"""
Reason 14 MIDI CC Sound Designer presets for Monotone, Europa, and The Echo.

Uses Reason 14 standard MIDI Implementation Chart CCs so knobs move directly
in the rack without manual Remote Override mapping.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

SOUND_PRESETS: Dict[str, Dict[str, dict]] = {
    "monotone": {
        "deep_sub": {
            "label": "Deep Sub",
            "channel": 1,
            "ccs": [
                (74, 36),  # Filter Freq
                (71, 14),  # Filter Reso
                (73, 4),   # Amp Attack
                (75, 68),  # Amp Decay
                (72, 28),  # Amp Release
                (5, 16),   # Glide
            ],
        },
        "punchy_dub": {
            "label": "Punchy Dub Bass",
            "channel": 1,
            "ccs": [
                (74, 50),
                (71, 32),
                (73, 0),
                (75, 48),
                (72, 20),
                (5, 8),
            ],
        },
        "dark_acid": {
            "label": "Dark Acid Sub",
            "channel": 1,
            "ccs": [
                (74, 58),
                (71, 68),
                (73, 0),
                (75, 40),
                (72, 22),
                (5, 28),
            ],
        },
    },
    "europa_chords": {
        "basic_channel": {
            "label": "Basic Channel Stab",
            "channel": 2,
            "ccs": [
                (74, 54),  # Filter Freq
                (71, 46),  # Filter Reso
                (73, 0),   # Amp Attack
                (75, 42),  # Amp Decay
                (72, 40),  # Amp Release
            ],
            "state_sync": {"chord_cutoff": 54, "chord_res": 46},
        },
        "deepchord_warm": {
            "label": "DeepChord Warm",
            "channel": 2,
            "ccs": [
                (74, 64),
                (71, 30),
                (73, 10),
                (75, 64),
                (72, 68),
            ],
            "state_sync": {"chord_cutoff": 64, "chord_res": 30},
        },
        "detroit_bright": {
            "label": "Detroit Bright",
            "channel": 2,
            "ccs": [
                (74, 80),
                (71, 60),
                (73, 0),
                (75, 34),
                (72, 30),
            ],
            "state_sync": {"chord_cutoff": 80, "chord_res": 60},
        },
        "underwater": {
            "label": "Underwater Dub",
            "channel": 2,
            "ccs": [
                (74, 32),
                (71, 52),
                (73, 14),
                (75, 70),
                (72, 76),
            ],
            "state_sync": {"chord_cutoff": 32, "chord_res": 52},
        },
    },
    "europa_pad": {
        "tape_fog": {
            "label": "Tape Fog",
            "channel": 3,
            "ccs": [(74, 50), (71, 24), (73, 76), (75, 72), (72, 92)],
        },
        "dark_ocean": {
            "label": "Dark Ocean",
            "channel": 3,
            "ccs": [(74, 30), (71, 38), (73, 90), (75, 82), (72, 104)],
        },
        "airy_haze": {
            "label": "Airy Haze",
            "channel": 3,
            "ccs": [(74, 82), (71, 40), (73, 62), (75, 68), (72, 86)],
        },
    },
    "the_echo": {
        "classic_tape": {
            "label": "Classic Tape Dub",
            "channel": 4,
            "ccs": [
                (14, 72),  # Feedback
                (17, 54),  # Diffuse Spread
                (18, 42),  # Diffuse Amount
                (19, 44),  # Drive
                (21, 58),  # Filter Freq
                (22, 36),  # Filter Reso
                (24, 34),  # Wobble
                (28, 36),  # Ducking
            ],
            "state_sync": {"dub_delay_send": 72},
        },
        "infinite_wash": {
            "label": "Infinite Dub Wash",
            "channel": 4,
            "ccs": [
                (14, 102),  # High Feedback
                (17, 86),   # Wide Diffuse
                (18, 74),   # Heavy Diffuse
                (19, 58),   # Warm Drive
                (21, 46),   # Darker Filter
                (22, 52),   # Resonant tail
                (24, 48),   # Tape Wobble
                (28, 48),   # Ducking
            ],
            "state_sync": {"dub_delay_send": 102},
        },
        "tight_dub": {
            "label": "Tight Minimal Echo",
            "channel": 4,
            "ccs": [
                (14, 52),
                (17, 30),
                (18, 22),
                (19, 30),
                (21, 74),
                (22, 24),
                (24, 18),
                (28, 28),
            ],
            "state_sync": {"dub_delay_send": 52},
        },
    },
}


def get_presets_catalog() -> Dict[str, List[Tuple[str, str]]]:
    """Return {instrument: [(preset_id, label), ...]} for UI/API."""
    return {
        inst: [(pid, pdata["label"]) for pid, pdata in presets.items()]
        for inst, presets in SOUND_PRESETS.items()
    }
