# ChronoSync Pacing Engine

ChronoSync is a forced-alignment-inspired pacing engine that turns a script plus simulated word-level timing into a declarative timeline JSON for an editor layer.

It does not generate video. Instead, it helps an AI animation workflow pre-sync character states, camera shifts, reaction shots, and pacing suggestions before the creator manually reviews the timeline.

## Live Demo

Live demo link placeholder: `https://example.com/chronosync`

## Screenshot

Screenshot placeholder: `screenshots/chronosync-demo.png`

## Problem Statement

Creators building 5 to 10 minute animated story videos still have to manually align talking states, listening states, scene cuts, reaction shots, camera focus, and pacing edits with the voiceover timeline.

That orchestration work is time-consuming, repetitive, and easy to get wrong when a story has multiple characters or long dialogue beats.

## Why Manual Timeline Syncing Is a Bottleneck

- It is hard to keep character emotion, shot choice, and edit rhythm aligned across every line.
- Long dialogue can create static shots that feel slow even when the script itself is strong.
- Scene changes often need visual resets that are easy to miss during manual editing.
- Creators should spend time on story decisions, not on adjusting dozens of timeline markers one by one.

## How ChronoSync Works

ChronoSync simulates a forced-alignment layer without external APIs or model downloads.

1. A mock creator script is generated with multiple scenes and characters.
2. The engine simulates word-level timestamps using a configurable speech rate.
3. Dialogue lines are grouped into timing blocks.
4. Character-state events are generated for speakers and listeners.
5. Camera events are generated for closeups, two-shots, and scene resets.
6. Retention pacing events are generated to reduce long static shots.
7. Everything is assembled into declarative timeline JSON for editor review.

## Architecture Flow

```mermaid
flowchart LR
    A[Creator script] --> B[Dialogue parser]
    B --> C[Simulated word-level timestamps]

    C --> D[Dialogue block builder]
    D --> E[Character state engine]
    D --> F[Camera focus engine]
    D --> G[Retention pacing engine]

    E --> H[Declarative timeline JSON]
    F --> H
    G --> H

    H --> I[AutoDraft-style timeline editor]
    I --> J[Creator reviews and tweaks]
    J --> K[Final animated video render]
```

## Streamlit Demo Sections

- `Script`: the original story script.
- `Word Timing`: simulated word-level timing preview with scene and speaker filters.
- `Dialogue Blocks`: grouped dialogue timing blocks.
- `Timeline Events`: character states, camera focus, and pacing guidance.
- `Timeline JSON / Export`: JSON preview and downloadable exports.

## Example Output

ChronoSync produces output such as:

- talking states like `talking_curious`
- listener states like `listening`
- reaction states like `reaction_surprised`
- camera events like `speaker_closeup` and `two_shot`
- pacing suggestions like `camera_push_in` and `scene_transition`

## Generated Timeline JSON

The generated JSON contains:

- `project_name`
- `duration_seconds`
- `scenes`
- `dialogue_blocks`
- `tracks`

The timeline tracks include:

1. `dialogue_track`
2. `character_state_track`
3. `camera_track`
4. `pacing_track`

## How to Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the terminal demo:

```bash
python main.py
```

## How to Run the Streamlit Demo

```bash
streamlit run app.py
```

## How to Run with Docker

Build the image:

```bash
docker build -t chronosync-pacing-engine .
```

Run the terminal demo container:

```bash
docker run --rm chronosync-pacing-engine
```

## Why This Matters for AI Storytelling Tools

ChronoSync represents the timing layer that sits between text-to-speech output and final animation rendering.

That makes it useful for teams building:

- AI story editors
- creator workflow tools
- script-to-timeline systems
- pre-render review layers
- pacing automation prototypes

## Future Improvements

- real TTS audio ingestion
- real forced alignment using torchaudio MMS / Wav2Vec2
- multilingual Hindi / Hinglish / regional-language alignment
- lip-sync phoneme mapping
- browser timeline preview
- React timeline UI
- FFmpeg render prototype
- YouTube retention scoring
- character consistency checks
- scene regeneration diffing
- creator asset memory

## Disclaimer

ChronoSync is an independent mock-data prototype. It does not generate video, does not claim perfect lip sync, does not use external APIs, and does not run any heavy model downloads.

