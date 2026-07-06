"""Terminal demo for the ChronoSync pacing engine."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from tabulate import tabulate

from chronosync_engine import PROJECT_NAME, run_pipeline, write_timeline_json


def _print_section(title: str) -> None:
    print()
    print("=" * len(title))
    print(title)
    print("=" * len(title))


def _print_table(rows: list[dict], columns: list[str] | None = None, limit: int | None = None) -> None:
    frame = pd.DataFrame(rows)
    if columns:
        frame = frame.loc[:, [col for col in columns if col in frame.columns]]
    if limit is not None:
        frame = frame.head(limit)
    if frame.empty:
        print("No rows available.")
        return
    print(tabulate(frame, headers="keys", tablefmt="github", showindex=False))


def main() -> None:
    root = Path(__file__).resolve().parent
    output_path = root / "sample_timeline.json"

    artifacts = run_pipeline()
    write_timeline_json(artifacts["timeline_json"], output_path)

    print(PROJECT_NAME)
    print("Forced-alignment-inspired timeline orchestration proof of concept")
    print(f"Timeline JSON saved to: {output_path}")

    _print_section("Original Script")
    _print_table(
        artifacts["script"],
        ["scene_id", "location", "speaker", "emotion", "dialogue"],
    )

    _print_section("Word Timestamp Preview")
    _print_table(
        artifacts["word_timestamps"],
        ["scene_id", "speaker", "word", "start_time", "end_time", "emotion"],
        limit=20,
    )

    _print_section("Dialogue Blocks")
    _print_table(
        artifacts["dialogue_blocks"],
        ["block_id", "scene_id", "speaker", "emotion", "start_time", "end_time", "duration", "text"],
    )

    _print_section("Character Animation State Events")
    _print_table(
        artifacts["character_events"],
        ["event_id", "scene_id", "character", "start_time", "end_time", "state", "reason"],
    )

    _print_section("Camera Events")
    _print_table(
        artifacts["camera_events"],
        ["event_id", "scene_id", "start_time", "end_time", "event_type", "target", "reason"],
    )

    _print_section("Retention Pacing Events")
    _print_table(
        artifacts["pacing_events"],
        ["event_id", "scene_id", "start_time", "end_time", "pacing_action", "reason"],
    )

    _print_section("Final Summary Metrics")
    print(tabulate(pd.DataFrame([artifacts["summary"]]), headers="keys", tablefmt="github", showindex=False))

    _print_section("Timeline JSON Preview")
    print(json.dumps(artifacts["timeline_json"], indent=2)[:4000])


if __name__ == "__main__":
    main()

