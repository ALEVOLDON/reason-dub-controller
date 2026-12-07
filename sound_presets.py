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
                (74, 44),  # Filter Freq (warm & dark)
                (71, 18),  # Filter Reso (low, no metallic ringing)
                (73, 2),   # Amp Attack
                (75, 40),  # Amp Decay
                (72, 38),  # Amp Release
            ],
            "state_sync": {"chord_cutoff": 44, "chord_res": 18},
        },
        "deepchord_warm": {
            "label": "DeepChord Warm",
            "channel": 2,
            "ccs": [
                (74, 52),
                (71, 12),
                (73, 12),
                (75, 60),
                (72, 64),
            ],
            "state_sync": {"chord_cutoff": 52, "chord_res": 12},
        },
        "detroit_bright": {
            "label": "Detroit Warm Bright",
            "channel": 2,
            "ccs": [
                (74, 66),
                (71, 28),
                (73, 0),
                (75, 34),
                (72, 30),
            ],
            "state_sync": {"chord_cutoff": 66, "chord_res": 28},
        },
        "underwater": {
            "label": "Underwater Dub",
            "channel": 2,
            "ccs": [
                (74, 28),
                (71, 16),
                (73, 14),
                (75, 66),
                (72, 74),
            ],
            "state_sync": {"chord_cutoff": 28, "chord_res": 16},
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
                (14, 62),  # Feedback
                (17, 42),  # Diffuse Spread
                (18, 28),  # Diffuse Amount (less metallic smear)
                (19, 30),  # Warm Drive
                (21, 44),  # Dark Filter Freq
                (22, 8),   # Very low Filter Reso (no ringing!)
                (24, 24),  # Subtle Wobble
                (28, 36),  # Ducking
            ],
            "state_sync": {"dub_delay_send": 62},
        },
        "infinite_wash": {
            "label": "Infinite Dub Wash",
            "channel": 4,
            "ccs": [
                (14, 92),  # High Feedback
                (17, 64),  # Wide Diffuse
                (18, 48),  # Diffuse
                (19, 38),  # Warm Drive
                (21, 36),  # Darker Filter
                (22, 12),  # Low Reso
                (24, 36),  # Tape Wobble
                (28, 48),  # Ducking
            ],
            "state_sync": {"dub_delay_send": 92},
        },
        "tight_dub": {
            "label": "Tight Minimal Echo",
            "channel": 4,
            "ccs": [
                (14, 46),
                (17, 24),
                (18, 16),
                (19, 22),
                (21, 56),
                (22, 6),
                (24, 14),
                (28, 28),
            ],
            "state_sync": {"dub_delay_send": 46},
        },
    },
}


def get_presets_catalog() -> Dict[str, List[Tuple[str, str]]]:
    """Return {instrument: [(preset_id, label), ...]} for UI/API."""
    return {
        inst: [(pid, pdata["label"]) for pid, pdata in presets.items()]
        for inst, presets in SOUND_PRESETS.items()
    }
