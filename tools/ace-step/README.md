# ACE-Step 1.5 tools (placeholder music)

Local tools for generating **AI placeholder** music with [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5),
installed at `D:\Projects\ACE-Step-1.5` (own venv in `.venv`). Used for story 10.1 (M6-pre).

- `run_api_int8.py`: starts the ACE-Step REST API on `127.0.0.1:8001` with INT8 weight-only quantization.
  The stock API server has no INT8 option, so the launcher patches the default; the ACE-Step repo is left untouched.
- `generate.py`: standard-library client. Submits one job, polls, downloads the WAV. `--src` turns the job into a cover task.
  Repaint/reference jobs set `task_type`, `src_audio_path`, `reference_audio_path` directly in the request JSON.
- `make_loop.py`: `trim` cuts the generated fade-out at the last whole bar (makes a clean game loop);
  `head` repeats the first N bars of a clip (source for cover/repaint). Run with ACE-Step's venv python.
- `requests/`: the exact request JSONs of the shipped tracks (`calm`, `combat`, `advanced`, `boss`) and the
  runner-up alternatives (`alt_*`). Placeholders like `<abs path: x.wav>` must be replaced with a real absolute path.

## Known issues (seen in M6-pre, Nov 2026)

- **Server crash (exit 139, native)** about once every 3-5 jobs, always while offloading the INT8 DiT back to CPU.
  Nothing is lost except the running job: restart the server and resubmit.
- **Every track ends with a fade-out** (even with "no fade" in the caption). Always run `make_loop.py trim` before
  putting a track in the game.
- Model load is 30 s to 2 min (cold disk cache). Jobs take 20 s to 2.5 min for 48 s of audio.

## Recipes that worked

| Goal | How |
| --- | --- |
| New track | text2music with a detailed caption + structure tags in `lyrics` (`[Intro - brass fanfare]\n\n[Main Theme]...`) |
| Same sound, new tempo/feel | text2music + `reference_audio_path` = a track you like (timbre/mix only, not melody) |
| Same melody, new arrangement | `task_type: cover` + `src_audio_path`, `audio_cover_strength` 0.5-0.8 (keeps tempo and length) |
| Keep the opening, extend it | `make_loop.py head`, then `task_type: repaint`, `chunk_mask_mode: explicit`, `repainting_start` = end of the part to keep, `repainting_end: -1` |

Captions: ask for "warm clean mix"; words like "screaming", "distorted", "dissonant", "frantic" made the
boss tracks harsh and were rejected.

## Hardware profile (tier1: RTX 3050 Ti, 4 GB)

Turbo DiT, INT8, CPU offload, **no language model**, batch size 1.
Model load takes about 32 s; a 15 s clip takes about 19 s.

## Start the server

PowerShell:

```powershell
$env:ACESTEP_INIT_LLM = "false"
$env:ACESTEP_OFFLOAD_TO_CPU = "true"
$env:ACESTEP_OFFLOAD_DIT_TO_CPU = "true"   # REQUIRED on 4 GB: without it the VAE decode falls back to CPU and hangs 20+ min
$env:ACESTEP_CONFIG_PATH = "acestep-v15-turbo"
D:\Projects\ACE-Step-1.5\.venv\Scripts\python.exe tools\ace-step\run_api_int8.py
```

Wait until `GET http://127.0.0.1:8001/health` answers. Stop the server (Ctrl+C) when done so the GPU is free.

## API flow

1. `POST /release_task` with a JSON body returns `data.task_id`.
2. Poll `POST /query_result` with `{"task_id_list": ["<id>"]}` until the item's `status` is `1` (`0` = running).
3. The item's `result` is a JSON string; its `file` field is a URL like `/v1/audio?path=...`. `GET` it from `http://127.0.0.1:8001`.

Request fields to keep fixed on this hardware:

```json
{
  "prompt": "<detailed English caption>",
  "lyrics": "[Instrumental]",
  "audio_duration": 60, "bpm": 128, "keyscale": "D minor", "time_signature": "4",
  "thinking": false, "use_format": false, "use_cot_caption": false, "use_cot_language": false,
  "inference_steps": 8, "batch_size": 1,
  "use_random_seed": false, "seed": 42,
  "audio_format": "wav"
}
```

Cover task (re-voice an existing clip, keep its structure): add `"task_type": "cover"`,
`"src_audio_path": "<absolute path>"` and `"audio_cover_strength": 0.0-1.0` (higher = closer to the source).

## Example

```powershell
python tools\ace-step\generate.py req_combat.json combat.wav
python tools\ace-step\generate.py req_calm.json calm.wav --src D:\path\to\combat.wav
```

Outputs are AI placeholders: see `game/Assets/Audio/Placeholder/manifest.md` for the usage policy.
