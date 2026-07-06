"""Streamlit live demo for the ChronoSync pacing engine."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from chronosync_engine import (
    DEFAULT_MAX_STATIC_SHOT_DURATION,
    DEFAULT_PAUSE_BETWEEN_LINES,
    DEFAULT_PAUSE_BETWEEN_SCENES,
    DEFAULT_SPEECH_RATE_WPS,
    PROJECT_NAME,
    run_pipeline,
)


st.set_page_config(page_title="ChronoSync", page_icon=":alarm_clock:", layout="wide")

st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top, #16213e 0%, #0f172a 35%, #08111f 100%);
            color: #edf2f7;
        }
        .hero {
            padding: 2rem 1.75rem;
            border-radius: 24px;
            background: linear-gradient(135deg, rgba(15,23,42,0.92), rgba(30,41,59,0.82));
            border: 1px solid rgba(148,163,184,0.24);
            box-shadow: 0 18px 50px rgba(0,0,0,0.26);
            margin-bottom: 1.25rem;
        }
        .hero h1 {
            margin: 0;
            font-size: 3rem;
            line-height: 1.0;
            letter-spacing: -0.03em;
        }
        .hero .sub {
            margin-top: 0.4rem;
            font-size: 1.05rem;
            color: #cbd5e1;
        }
        .hero .tag {
            display: inline-block;
            margin-top: 0.9rem;
            padding: 0.35rem 0.75rem;
            border-radius: 999px;
            background: rgba(59,130,246,0.16);
            color: #bfdbfe;
            font-size: 0.86rem;
        }
        .callout {
            padding: 1rem 1.1rem;
            border-left: 4px solid #38bdf8;
            background: rgba(15,23,42,0.72);
            border-radius: 14px;
            color: #e2e8f0;
            margin: 1rem 0 1.25rem 0;
        }
        .metric-card {
            background: rgba(15,23,42,0.74);
            border: 1px solid rgba(148,163,184,0.18);
            border-radius: 18px;
            padding: 1rem;
            height: 100%;
        }
        .section-title {
            margin-top: 1rem;
            margin-bottom: 0.25rem;
            font-size: 1.1rem;
            color: #e2e8f0;
        }
        .small-muted {
            color: #94a3b8;
            font-size: 0.92rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    f"""
    <div class="hero">
        <h1>ChronoSync</h1>
        <div class="sub">ChronoSync Pacing Engine</div>
        <div class="sub" style="margin-top:0.7rem;">
            A forced-alignment-inspired timeline orchestration prototype that converts script timing into editor-ready character, camera, and pacing events.
        </div>
        <div class="tag">Independent mock-data prototype. No external APIs, no real voiceover audio, no video rendering, and no claim of perfect lip sync.</div>
    </div>
    """,
    unsafe_allow_html=True,
)


st.sidebar.title("Demo Controls")
st.sidebar.caption("Adjust the timing simulation and the demo recalculates the timeline layer.")

speech_rate_wps = st.sidebar.slider(
    "Speech rate (words/sec)",
    min_value=1.6,
    max_value=4.0,
    value=float(DEFAULT_SPEECH_RATE_WPS),
    step=0.1,
)
pause_between_lines = st.sidebar.slider(
    "Pause between dialogue lines",
    min_value=0.1,
    max_value=0.9,
    value=float(DEFAULT_PAUSE_BETWEEN_LINES),
    step=0.05,
)
pause_between_scenes = st.sidebar.slider(
    "Pause between scenes",
    min_value=0.4,
    max_value=2.5,
    value=float(DEFAULT_PAUSE_BETWEEN_SCENES),
    step=0.1,
)
max_static_shot_duration = st.sidebar.slider(
    "Max static shot duration",
    min_value=2.0,
    max_value=8.0,
    value=float(DEFAULT_MAX_STATIC_SHOT_DURATION),
    step=0.25,
)

with st.spinner("Generating the ChronoSync timeline simulation..."):
    artifacts = run_pipeline(
        speech_rate_wps=speech_rate_wps,
        pause_between_lines=pause_between_lines,
        pause_between_scenes=pause_between_scenes,
        max_static_shot_duration=max_static_shot_duration,
    )

scene_options = ["All scenes"] + [scene["scene_id"] for scene in artifacts["timeline_json"]["scenes"]]
speaker_options = ["All speakers"] + artifacts["characters"]

scene_filter = st.sidebar.selectbox("Scene filter", scene_options, index=0)
speaker_filter = st.sidebar.selectbox("Speaker filter", speaker_options, index=0)

summary = artifacts["summary"]
st.markdown(
    f"""
    <div class="callout">
        In this mock story, ChronoSync generated {summary['total_word_timestamps']} word timestamps, {len(artifacts['dialogue_blocks'])} dialogue blocks, {summary['total_character_state_events']} character state events, {summary['total_camera_events']} camera events, and {summary['total_pacing_events']} pacing edits across {summary['total_scenes']} scenes.
    </div>
    """,
    unsafe_allow_html=True,
)

metric_values = [
    ("Scenes", summary["total_scenes"]),
    ("Characters", summary["total_characters"]),
    ("Dialogue lines", summary["total_dialogue_lines"]),
    ("Word timestamps", summary["total_word_timestamps"]),
    ("Character events", summary["total_character_state_events"]),
    ("Camera events", summary["total_camera_events"]),
    ("Pacing events", summary["total_pacing_events"]),
    ("Timeline duration", f"{summary['total_timeline_duration_seconds']:.2f}s"),
    ("Long static shots prevented", summary["long_static_shots_prevented"]),
    ("Estimated manual edits avoided", summary["estimated_manual_edits_avoided"]),
]

st.markdown('<div class="section-title">Executive Metrics</div>', unsafe_allow_html=True)
metric_cols = st.columns(5)
for idx, (label, value) in enumerate(metric_values):
    with metric_cols[idx % 5]:
        st.metric(label, value)

st.markdown(
    """
    <div class="callout">
        ChronoSync does not generate the final video. It generates the timing layer an animation editor needs before rendering: who is talking, who is listening, where camera focus should shift, and where pacing cuts should be reviewed.
    </div>
    """,
    unsafe_allow_html=True,
)


def _show_table(frame: pd.DataFrame, empty_message: str) -> None:
    if frame.empty:
        st.info(empty_message)
    else:
        st.dataframe(frame, use_container_width=True, hide_index=True)


def _filtered_scene_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if scene_filter != "All scenes" and "scene_id" in frame.columns:
        frame = frame[frame["scene_id"] == scene_filter]
    return frame


tabs = st.tabs(["Script", "Word Timing", "Dialogue Blocks", "Timeline Events", "Timeline JSON / Export"])

script_df = pd.DataFrame(artifacts["script"])[["scene_id", "location", "speaker", "emotion", "dialogue"]]
word_df = pd.DataFrame(artifacts["word_timestamps"])
dialogue_df = pd.DataFrame(artifacts["dialogue_blocks"])
character_df = pd.DataFrame(artifacts["character_events"])
camera_df = pd.DataFrame(artifacts["camera_events"])
pacing_df = pd.DataFrame(artifacts["pacing_events"])

with tabs[0]:
    st.markdown('<div class="section-title">Script</div>', unsafe_allow_html=True)
    st.caption("This is the creator's story script before timing orchestration.")
    _show_table(script_df, "No script rows available.")

with tabs[1]:
    st.markdown('<div class="section-title">Word Timing</div>', unsafe_allow_html=True)
    st.caption(
        "This simulates the output of a forced-alignment layer. In production, these timings could come from TTS audio plus a real alignment model."
    )
    filtered_word_df = word_df.copy()
    if scene_filter != "All scenes":
        filtered_word_df = filtered_word_df[filtered_word_df["scene_id"] == scene_filter]
    if speaker_filter != "All speakers":
        filtered_word_df = filtered_word_df[filtered_word_df["speaker"] == speaker_filter]
    _show_table(
        filtered_word_df[["scene_id", "speaker", "word", "start_time", "end_time", "emotion"]],
        "No word timestamps available for this filter.",
    )

with tabs[2]:
    st.markdown('<div class="section-title">Dialogue Blocks</div>', unsafe_allow_html=True)
    st.caption("Blocks show the spoken phrases that the editor would sync before rendering.")
    filtered_dialogue_df = _filtered_scene_frame(dialogue_df.copy())
    _show_table(
        filtered_dialogue_df[["block_id", "scene_id", "speaker", "emotion", "start_time", "end_time", "duration", "text"]],
        "No dialogue blocks available for this scene.",
    )
    if not filtered_dialogue_df.empty:
        chart_df = filtered_dialogue_df.set_index("block_id")[["duration"]]
        st.bar_chart(chart_df)

with tabs[3]:
    st.markdown('<div class="section-title">Timeline Events</div>', unsafe_allow_html=True)
    st.caption("This is the founder-facing section. It shows the editor-ready output ChronoSync creates before manual review.")

    filtered_character_df = _filtered_scene_frame(character_df.copy())
    filtered_camera_df = _filtered_scene_frame(camera_df.copy())
    filtered_pacing_df = _filtered_scene_frame(pacing_df.copy())

    st.markdown("**Character state events**")
    st.caption("Speaker states, listener states, and emotional reactions.")
    _show_table(
        filtered_character_df[["event_id", "scene_id", "character", "start_time", "end_time", "state", "reason"]],
        "No events generated for this scene.",
    )

    st.markdown("**Camera focus events**")
    st.caption("Suggested cuts, closeups, two-shots, and scene resets.")
    _show_table(
        filtered_camera_df[["event_id", "scene_id", "start_time", "end_time", "event_type", "target", "reason"]],
        "No camera events generated for this scene.",
    )

    st.markdown("**Retention pacing events**")
    st.caption("Visual reset and pacing suggestions to reduce long static shots.")
    _show_table(
        filtered_pacing_df[["event_id", "scene_id", "start_time", "end_time", "pacing_action", "reason"]],
        "No pacing edits were required under the current settings.",
    )

with tabs[4]:
    st.markdown('<div class="section-title">Timeline JSON / Export</div>', unsafe_allow_html=True)
    st.caption(
        "The value is the declarative timeline JSON. A future editor could load this file and place camera cuts, talking states, listening states, and pacing suggestions on the timeline before the creator starts manual review."
    )
    st.json(artifacts["timeline_json"])

    json_bytes = json.dumps(artifacts["timeline_json"], indent=2).encode("utf-8")
    st.download_button(
        "Download sample_timeline.json",
        data=json_bytes,
        file_name="sample_timeline.json",
        mime="application/json",
    )

    character_csv = pd.DataFrame(artifacts["character_events"]).to_csv(index=False).encode("utf-8")
    camera_csv = pd.DataFrame(artifacts["camera_events"]).to_csv(index=False).encode("utf-8")
    pacing_csv = pd.DataFrame(artifacts["pacing_events"]).to_csv(index=False).encode("utf-8")

    export_cols = st.columns(3)
    with export_cols[0]:
        st.download_button("Download character events CSV", data=character_csv, file_name="character_events.csv", mime="text/csv")
    with export_cols[1]:
        st.download_button("Download camera events CSV", data=camera_csv, file_name="camera_events.csv", mime="text/csv")
    with export_cols[2]:
        st.download_button("Download pacing events CSV", data=pacing_csv, file_name="pacing_events.csv", mime="text/csv")

st.caption(f"Powered by {PROJECT_NAME}. Local simulation only.")
