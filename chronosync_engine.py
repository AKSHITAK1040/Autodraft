"""ChronoSync pacing engine.

This module keeps the reusable timeline orchestration logic in one place so the
terminal demo and Streamlit demo can share the same simulated timing layer.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


PROJECT_NAME = "ChronoSync Pacing Engine"
DEFAULT_SPEECH_RATE_WPS = 2.4
DEFAULT_PAUSE_BETWEEN_LINES = 0.35
DEFAULT_PAUSE_BETWEEN_SCENES = 1.2
DEFAULT_MAX_STATIC_SHOT_DURATION = 5.0

STRONG_EMOTIONS = {
    "fear",
    "scared",
    "fearful",
    "surprised",
    "happy",
    "worried",
    "confused",
    "curious",
}

REACTABLE_EMOTIONS = {
    "fear": "reaction_scared",
    "scared": "reaction_scared",
    "surprised": "reaction_surprised",
    "happy": "reaction_happy",
    "worried": "reaction_concerned",
    "confused": "reaction_confused",
    "curious": "reaction_curious",
}


def build_mock_script() -> list[dict[str, str]]:
    """Create a small multi-scene creator script for the demo.

    Manual timeline syncing is painful because each spoken line can affect
    character pose, shot choice, and edit rhythm. This script gives the engine
    enough structure to simulate that orchestration layer.
    """

    return [
        {
            "scene_id": "SCENE_001",
            "location": "forest path",
            "speaker": "Riya",
            "emotion": "curious",
            "dialogue": "Where did that glowing butterfly go?",
        },
        {
            "scene_id": "SCENE_001",
            "location": "forest path",
            "speaker": "Kabir",
            "emotion": "worried",
            "dialogue": "I think it went deeper into the forest. We should be careful.",
        },
        {
            "scene_id": "SCENE_001",
            "location": "forest path",
            "speaker": "Mira",
            "emotion": "surprised",
            "dialogue": "Wait, look at the moss. It is pulsing like a map.",
        },
        {
            "scene_id": "SCENE_002",
            "location": "river bend",
            "speaker": "Kabir",
            "emotion": "confused",
            "dialogue": "A map? In moss? That makes no sense, but I can see the trail of light now.",
        },
        {
            "scene_id": "SCENE_002",
            "location": "river bend",
            "speaker": "Riya",
            "emotion": "happy",
            "dialogue": "Then let's follow it before the trail disappears.",
        },
        {
            "scene_id": "SCENE_002",
            "location": "river bend",
            "speaker": "Mira",
            "emotion": "worried",
            "dialogue": "If the path bends toward the old stone bridge, we might need to slow down, because the current and fog can hide a drop.",
        },
        {
            "scene_id": "SCENE_003",
            "location": "stone bridge",
            "speaker": "Kabir",
            "emotion": "fearful",
            "dialogue": "I heard something moving under the water.",
        },
        {
            "scene_id": "SCENE_003",
            "location": "stone bridge",
            "speaker": "Riya",
            "emotion": "brave",
            "dialogue": "It is only the river echoing.",
        },
        {
            "scene_id": "SCENE_003",
            "location": "hidden clearing",
            "speaker": "Mira",
            "emotion": "curious",
            "dialogue": "No, there is a lantern ahead, and it is brighter than anything we have seen tonight.",
        },
        {
            "scene_id": "SCENE_004",
            "location": "lantern clearing",
            "speaker": "Kabir",
            "emotion": "surprised",
            "dialogue": "That lantern is matching the butterfly's glow.",
        },
        {
            "scene_id": "SCENE_004",
            "location": "lantern clearing",
            "speaker": "Riya",
            "emotion": "happy",
            "dialogue": "So the forest was guiding us here all along.",
        },
    ]


def _normalize_word(word: str) -> str:
    return re.sub(r"[^A-Za-z0-9']+", "", word)


def _word_duration(word: str, speech_rate_wps: float, word_index: int, total_words: int) -> float:
    base = 1.0 / speech_rate_wps
    clean = _normalize_word(word)
    length_factor = min(len(clean), 12) / 12.0 if clean else 0.4
    emphasis = 0.0
    if len(clean) >= 9:
        emphasis += 0.08
    if clean.lower() in {"the", "a", "an", "and", "to", "of", "it", "is", "we", "i", "that"}:
        emphasis -= 0.05
    if word_index in {0, total_words - 1}:
        emphasis += 0.03
    return max(0.18, base * (0.82 + 0.38 * length_factor + emphasis))


def _scene_order_map(script: list[dict[str, str]]) -> dict[str, int]:
    order: dict[str, int] = {}
    for item in script:
        scene_id = item["scene_id"]
        if scene_id not in order:
            order[scene_id] = len(order)
    return order


def _unique_characters(script: list[dict[str, str]]) -> list[str]:
    characters: list[str] = []
    for item in script:
        speaker = item["speaker"]
        if speaker not in characters:
            characters.append(speaker)
    return characters


def simulate_word_timestamps(
    script: list[dict[str, str]],
    speech_rate_wps: float = DEFAULT_SPEECH_RATE_WPS,
    pause_between_lines: float = DEFAULT_PAUSE_BETWEEN_LINES,
    pause_between_scenes: float = DEFAULT_PAUSE_BETWEEN_SCENES,
) -> list[dict[str, Any]]:
    """Simulate forced-alignment-style word timings without any model download."""

    word_records: list[dict[str, Any]] = []
    current_time = 0.0

    for index, item in enumerate(script):
        dialogue = item["dialogue"]
        words = [_normalize_word(token) for token in dialogue.split()]
        words = [word for word in words if word]
        dialogue_id = f"{item['scene_id']}_{index + 1:03d}"

        for word_index, word in enumerate(words):
            start_time = current_time
            duration = _word_duration(word, speech_rate_wps, word_index, len(words))
            end_time = start_time + duration
            word_records.append(
                {
                    "dialogue_id": dialogue_id,
                    "line_index": index,
                    "scene_id": item["scene_id"],
                    "location": item["location"],
                    "speaker": item["speaker"],
                    "emotion": item["emotion"],
                    "dialogue_text": dialogue,
                    "word_index": word_index,
                    "word": word,
                    "start_time": round(start_time, 2),
                    "end_time": round(end_time, 2),
                }
            )
            current_time = end_time

        if index < len(script) - 1:
            next_item = script[index + 1]
            if next_item["scene_id"] == item["scene_id"]:
                current_time += pause_between_lines
            else:
                current_time += pause_between_scenes

    return word_records


def build_dialogue_blocks(word_timestamps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group the simulated words back into creator-facing dialogue blocks."""

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in word_timestamps:
        grouped[record["dialogue_id"]].append(record)

    blocks: list[dict[str, Any]] = []
    for block_index, (dialogue_id, records) in enumerate(grouped.items(), start=1):
        ordered_records = sorted(records, key=lambda item: item["word_index"])
        first = ordered_records[0]
        last = ordered_records[-1]
        text = " ".join(record["word"] for record in ordered_records)
        blocks.append(
            {
                "block_id": f"BLOCK_{block_index:03d}",
                "dialogue_id": dialogue_id,
                "scene_id": first["scene_id"],
                "location": first["location"],
                "speaker": first["speaker"],
                "emotion": first["emotion"],
                "start_time": round(first["start_time"], 2),
                "end_time": round(last["end_time"], 2),
                "duration": round(last["end_time"] - first["start_time"], 2),
                "word_count": len(ordered_records),
                "text": text,
            }
        )

    blocks.sort(key=lambda item: item["start_time"])
    return blocks


def generate_character_state_events(
    dialogue_blocks: list[dict[str, Any]],
    characters: list[str],
) -> list[dict[str, Any]]:
    """Build animation-state suggestions for speakers and scene listeners."""

    events: list[dict[str, Any]] = []
    scene_characters: dict[str, list[str]] = defaultdict(list)
    for block in dialogue_blocks:
        speaker = block["speaker"]
        if speaker not in scene_characters[block["scene_id"]]:
            scene_characters[block["scene_id"]].append(speaker)

    for index, block in enumerate(dialogue_blocks):
        scene_id = block["scene_id"]
        speaker = block["speaker"]
        emotion = block["emotion"].lower()
        line_start = block["start_time"]
        line_end = block["end_time"]
        next_start = dialogue_blocks[index + 1]["start_time"] if index + 1 < len(dialogue_blocks) else round(line_end + DEFAULT_PAUSE_BETWEEN_LINES, 2)

        talking_state = f"talking_{emotion or 'neutral'}"
        events.append(
            {
                "event_id": f"STATE_{len(events) + 1:04d}",
                "scene_id": scene_id,
                "character": speaker,
                "start_time": round(line_start, 2),
                "end_time": round(line_end, 2),
                "state": talking_state,
                "reason": f"speaker starts line; emotion: {emotion}",
            }
        )

        idle_start = round(line_end, 2)
        idle_end = round(max(idle_start, next_start), 2)
        if idle_end > idle_start:
            events.append(
                {
                    "event_id": f"STATE_{len(events) + 1:04d}",
                    "scene_id": scene_id,
                    "character": speaker,
                    "start_time": idle_start,
                    "end_time": idle_end,
                    "state": "idle",
                    "reason": "speaker finished speaking",
                }
        )

        listeners = [name for name in characters if name in scene_characters[scene_id] and name != speaker]
        if emotion in REACTABLE_EMOTIONS and listeners:
            reaction_state = REACTABLE_EMOTIONS[emotion]
            reaction_start = max(line_start, line_end - 0.6)
            for listener in listeners:
                if reaction_start > line_start:
                    events.append(
                        {
                            "event_id": f"STATE_{len(events) + 1:04d}",
                            "scene_id": scene_id,
                            "character": listener,
                            "start_time": round(line_start, 2),
                            "end_time": round(reaction_start, 2),
                            "state": "listening",
                            "reason": f"listener state while {speaker} is speaking",
                        }
                    )
                events.append(
                    {
                        "event_id": f"STATE_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "character": listener,
                        "start_time": round(reaction_start, 2),
                        "end_time": round(line_end, 2),
                        "state": reaction_state,
                        "reason": f"emotional beat detected: {emotion}",
                    }
                )
        else:
            for listener in listeners:
                events.append(
                    {
                        "event_id": f"STATE_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "character": listener,
                        "start_time": round(line_start, 2),
                        "end_time": round(line_end, 2),
                        "state": "listening",
                        "reason": f"listener state while {speaker} is speaking",
                    }
                )

    events.sort(key=lambda item: (item["start_time"], item["scene_id"], item["character"], item["state"]))
    return events


def generate_camera_events(
    dialogue_blocks: list[dict[str, Any]],
    max_static_shot_duration: float = DEFAULT_MAX_STATIC_SHOT_DURATION,
) -> list[dict[str, Any]]:
    """Generate editor-ready camera guidance for the timeline layer."""

    events: list[dict[str, Any]] = []
    scene_blocks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    scene_order: list[str] = []
    for block in dialogue_blocks:
        scene_id = block["scene_id"]
        if scene_id not in scene_order:
            scene_order.append(scene_id)
        scene_blocks[scene_id].append(block)

    for scene_index, scene_id in enumerate(scene_order):
        blocks = scene_blocks[scene_id]
        scene_start = blocks[0]["start_time"]
        scene_end = blocks[-1]["end_time"]
        wide_start = max(0.0, round(scene_start - 0.5, 2))
        events.append(
            {
                "event_id": f"CAM_{len(events) + 1:04d}",
                "scene_id": scene_id,
                "start_time": wide_start,
                "end_time": round(scene_start + 0.75, 2),
                "event_type": "wide_scene_cut",
                "target": scene_id,
                "reason": "scene changed, visual reset suggested",
            }
        )
        events.append(
            {
                "event_id": f"CAM_{len(events) + 1:04d}",
                "scene_id": scene_id,
                "start_time": round(scene_start, 2),
                "end_time": round(min(scene_start + 1.0, scene_end), 2),
                "event_type": "establishing_shot",
                "target": blocks[0]["location"],
                "reason": "start of new scene, establish location",
            }
        )

        for block in blocks:
            closeup_start = max(scene_start, round(block["start_time"] - 0.25, 2))
            closeup_end = round(max(closeup_start, block["end_time"]), 2)
            events.append(
                {
                    "event_id": f"CAM_{len(events) + 1:04d}",
                    "scene_id": scene_id,
                    "start_time": closeup_start,
                    "end_time": closeup_end,
                    "event_type": "speaker_closeup",
                    "target": block["speaker"],
                    "reason": "cut to active speaker 0.25 seconds before line starts",
                }
            )

            if block["duration"] > max_static_shot_duration:
                cutaway_start = round(block["start_time"] + block["duration"] * 0.45, 2)
                cutaway_end = round(min(block["end_time"], cutaway_start + 1.0), 2)
                events.append(
                    {
                        "event_id": f"CAM_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "start_time": cutaway_start,
                        "end_time": cutaway_end,
                        "event_type": "reaction_cutaway",
                        "target": "listener",
                        "reason": "long dialogue line, add visual break for retention",
                    }
                )

        for current, nxt in zip(blocks, blocks[1:]):
            gap = round(nxt["start_time"] - current["end_time"], 2)
            if current["speaker"] != nxt["speaker"] and gap <= 0.8:
                two_shot_start = round(max(current["end_time"] - 0.1, current["start_time"]), 2)
                two_shot_end = round(min(nxt["start_time"] + 0.8, scene_end), 2)
                events.append(
                    {
                        "event_id": f"CAM_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "start_time": two_shot_start,
                        "end_time": two_shot_end,
                        "event_type": "two_shot",
                        "target": f"{current['speaker']} + {nxt['speaker']}",
                        "reason": "same-scene dialogue handoff, keep both characters in frame",
                    }
                )

    events.sort(key=lambda item: (item["start_time"], item["scene_id"], item["event_type"]))
    return events


def generate_retention_pacing_events(
    dialogue_blocks: list[dict[str, Any]],
    max_static_shot_duration: float = DEFAULT_MAX_STATIC_SHOT_DURATION,
) -> list[dict[str, Any]]:
    """Generate pacing notes that keep the story moving for creators."""

    events: list[dict[str, Any]] = []
    scene_order: list[str] = []
    scene_blocks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for block in dialogue_blocks:
        scene_id = block["scene_id"]
        if scene_id not in scene_order:
            scene_order.append(scene_id)
        scene_blocks[scene_id].append(block)

    for scene_index, scene_id in enumerate(scene_order):
        blocks = scene_blocks[scene_id]
        scene_start = blocks[0]["start_time"]
        if scene_index > 0:
            events.append(
                {
                    "event_id": f"PACE_{len(events) + 1:04d}",
                    "scene_id": scene_id,
                    "start_time": round(max(0.0, scene_start - 0.25), 2),
                    "end_time": round(scene_start + 0.75, 2),
                    "pacing_action": "scene_transition",
                    "reason": "scene changed, visual reset suggested",
                }
            )

        for block in blocks:
            if block["duration"] > max_static_shot_duration:
                midpoint = round(block["start_time"] + block["duration"] / 2, 2)
                events.append(
                    {
                        "event_id": f"PACE_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "start_time": round(max(block["start_time"], midpoint - 0.45), 2),
                        "end_time": round(min(block["end_time"], midpoint + 0.45), 2),
                        "pacing_action": "camera_push_in",
                        "reason": "long line broken to avoid static shot",
                    }
                )

            if block["emotion"].lower() in STRONG_EMOTIONS:
                events.append(
                    {
                        "event_id": f"PACE_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "start_time": round(max(block["start_time"], block["end_time"] - 0.5), 2),
                        "end_time": round(block["end_time"], 2),
                        "pacing_action": "insert_reaction_shot",
                        "reason": f"emotional beat detected: {block['emotion'].lower()}",
                    }
                )

        for current, nxt in zip(blocks, blocks[1:]):
            gap = round(nxt["start_time"] - current["end_time"], 2)
            if gap > max_static_shot_duration:
                events.append(
                    {
                        "event_id": f"PACE_{len(events) + 1:04d}",
                        "scene_id": scene_id,
                        "start_time": round(current["end_time"], 2),
                        "end_time": round(nxt["start_time"], 2),
                        "pacing_action": "visual_reset",
                        "reason": "no static shot should linger too long",
                    }
                )

    events.sort(key=lambda item: (item["start_time"], item["scene_id"], item["pacing_action"]))
    return events


def build_timeline_json(
    script: list[dict[str, str]],
    dialogue_blocks: list[dict[str, Any]],
    character_events: list[dict[str, Any]],
    camera_events: list[dict[str, Any]],
    pacing_events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble a declarative timeline JSON payload for an editor layer."""

    scene_map: dict[str, dict[str, Any]] = {}
    for item in script:
        scene_id = item["scene_id"]
        if scene_id not in scene_map:
            scene_map[scene_id] = {
                "scene_id": scene_id,
                "location": item["location"],
                "speakers": [],
                "start_time": None,
                "end_time": None,
                "dialogue_count": 0,
            }
        if item["speaker"] not in scene_map[scene_id]["speakers"]:
            scene_map[scene_id]["speakers"].append(item["speaker"])

    for block in dialogue_blocks:
        scene = scene_map[block["scene_id"]]
        scene["dialogue_count"] += 1
        scene["start_time"] = block["start_time"] if scene["start_time"] is None else min(scene["start_time"], block["start_time"])
        scene["end_time"] = block["end_time"] if scene["end_time"] is None else max(scene["end_time"], block["end_time"])

    scenes = [scene_map[item["scene_id"]] for item in script if item["scene_id"] in scene_map]
    # Keep only first appearance of each scene while preserving order.
    seen_scene_ids: set[str] = set()
    ordered_scenes: list[dict[str, Any]] = []
    for scene in scenes:
        if scene["scene_id"] not in seen_scene_ids:
            seen_scene_ids.add(scene["scene_id"])
            ordered_scenes.append(
                {
                    "scene_id": scene["scene_id"],
                    "location": scene["location"],
                    "speakers": scene["speakers"],
                    "start_time": round(scene["start_time"] or 0.0, 2),
                    "end_time": round(scene["end_time"] or 0.0, 2),
                    "dialogue_count": scene["dialogue_count"],
                }
            )

    duration_seconds = round(
        max(
            [block["end_time"] for block in dialogue_blocks]
            + [event["end_time"] for event in character_events]
            + [event["end_time"] for event in camera_events]
            + [event["end_time"] for event in pacing_events]
            + [0.0]
        ),
        2,
    )

    dialogue_track = [
        {
            "event_id": block["block_id"],
            "scene_id": block["scene_id"],
            "start_time": block["start_time"],
            "end_time": block["end_time"],
            "duration": block["duration"],
            "speaker": block["speaker"],
            "emotion": block["emotion"],
            "text": block["text"],
            "type": "dialogue_block",
        }
        for block in dialogue_blocks
    ]

    return {
        "project_name": PROJECT_NAME,
        "duration_seconds": duration_seconds,
        "scenes": ordered_scenes,
        "dialogue_blocks": dialogue_blocks,
        "tracks": {
            "dialogue_track": dialogue_track,
            "character_state_track": character_events,
            "camera_track": camera_events,
            "pacing_track": pacing_events,
        },
    }


def build_summary_metrics(
    script: list[dict[str, str]],
    word_timestamps: list[dict[str, Any]],
    dialogue_blocks: list[dict[str, Any]],
    character_events: list[dict[str, Any]],
    camera_events: list[dict[str, Any]],
    pacing_events: list[dict[str, Any]],
    timeline_json: dict[str, Any],
    max_static_shot_duration: float = DEFAULT_MAX_STATIC_SHOT_DURATION,
) -> dict[str, Any]:
    """Summarize the orchestration layer in product language."""

    total_scenes = len({item["scene_id"] for item in script})
    total_characters = len({item["speaker"] for item in script})
    long_static_shots_prevented = sum(
        1
        for event in pacing_events
        if event["pacing_action"] in {"camera_push_in", "insert_reaction_shot", "visual_reset", "scene_transition"}
    )

    return {
        "total_scenes": total_scenes,
        "total_characters": total_characters,
        "total_dialogue_lines": len(script),
        "total_word_timestamps": len(word_timestamps),
        "total_character_state_events": len(character_events),
        "total_camera_events": len(camera_events),
        "total_pacing_events": len(pacing_events),
        "total_timeline_duration_seconds": timeline_json["duration_seconds"],
        "long_static_shots_prevented": long_static_shots_prevented,
        "estimated_manual_edits_avoided": len(character_events) + len(camera_events) + len(pacing_events),
        "max_static_shot_duration": max_static_shot_duration,
    }


def run_pipeline(
    speech_rate_wps: float = DEFAULT_SPEECH_RATE_WPS,
    pause_between_lines: float = DEFAULT_PAUSE_BETWEEN_LINES,
    pause_between_scenes: float = DEFAULT_PAUSE_BETWEEN_SCENES,
    max_static_shot_duration: float = DEFAULT_MAX_STATIC_SHOT_DURATION,
    script: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Run the full ChronoSync simulation pipeline."""

    script = script or build_mock_script()
    word_timestamps = simulate_word_timestamps(
        script,
        speech_rate_wps=speech_rate_wps,
        pause_between_lines=pause_between_lines,
        pause_between_scenes=pause_between_scenes,
    )
    dialogue_blocks = build_dialogue_blocks(word_timestamps)
    characters = _unique_characters(script)
    character_events = generate_character_state_events(dialogue_blocks, characters)
    camera_events = generate_camera_events(dialogue_blocks, max_static_shot_duration=max_static_shot_duration)
    pacing_events = generate_retention_pacing_events(dialogue_blocks, max_static_shot_duration=max_static_shot_duration)
    timeline_json = build_timeline_json(script, dialogue_blocks, character_events, camera_events, pacing_events)
    summary = build_summary_metrics(
        script,
        word_timestamps,
        dialogue_blocks,
        character_events,
        camera_events,
        pacing_events,
        timeline_json,
        max_static_shot_duration=max_static_shot_duration,
    )

    return {
        "script": script,
        "characters": characters,
        "word_timestamps": word_timestamps,
        "dialogue_blocks": dialogue_blocks,
        "character_events": character_events,
        "camera_events": camera_events,
        "pacing_events": pacing_events,
        "timeline_json": timeline_json,
        "summary": summary,
    }


def write_timeline_json(timeline_json: dict[str, Any], output_path: str | Path) -> Path:
    """Write the generated timeline JSON to disk."""

    path = Path(output_path)
    path.write_text(json.dumps(timeline_json, indent=2), encoding="utf-8")
    return path
