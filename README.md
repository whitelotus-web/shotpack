# shotpack

Write a short film as a structured text script, then turn it into
AI-video prompts, a shot list, subtitles, and a finished video.

`shotpack` is a small, dependency-free Python CLI for people making
films with AI video models (Veo, Flow, and similar) plus ffmpeg.
You describe characters, locations, scenes and shots once, in a
readable `.shotfilm` file; shotpack checks the script for consistency,
exports a prompt pack you can paste into your video model, and later
assembles the generated clips into one film with dialogue subtitles.

## Why

AI video models generate one shot at a time. Without structure,
characters drift, locations change, and you lose track of which clip
belongs where. A `.shotfilm` script keeps the whole film in one
diff-friendly text file:

- `@character` / `@location` / `@prop` blocks define reusable entities,
  so every prompt repeats the same description for continuity.
- Scenes group shots by place and time; each shot records camera size,
  angle, movement, action, dialogue, audio and duration.
- `validate` catches unknown characters, speakers who are not in the
  shot, missing durations and duplicate shot numbers before you spend
  generation credits.

## Install

Requires Python 3.9+ and `ffmpeg`/`ffprobe` on your PATH (only for
`assemble`).

```bash
pip install .
```

Or run without installing:

```bash
PYTHONPATH=src python3 -m shotpack.cli --help
```

## Quick start

```bash
# 1. Check the example script
shotpack validate examples/rooftop-dawn.shotfilm

# 2. Export a prompt pack for Veo (or --target flow / generic)
shotpack prompts examples/rooftop-dawn.shotfilm --target veo -o prompts.md

# 3. Generate each shot in your video model and save the clips as
#    clips/shot-01.mp4, clips/shot-02.mp4, clips/shot-03.mp4

# 4. Assemble the film (dialogue subtitles burned in, .srt written too)
shotpack assemble examples/rooftop-dawn.shotfilm \
    --clips clips -o rooftop-dawn.mp4 --burn-subtitles
```

Other exports:

```bash
shotpack shots examples/rooftop-dawn.shotfilm -o shots.json   # shot list
shotpack subtitles examples/rooftop-dawn.shotfilm -o film.srt # dialogue SRT
```

## The .shotfilm format

```text
title: Rooftop Dawn
aspect: 9:16
fps: 24
style: cinematic realism, soft golden-hour light

@character MINH
description: Vietnamese man in his early 30s, short black hair
wardrobe: plain white t-shirt and dark jeans

@location ROOFTOP
description: small city rooftop with potted plants and a low railing

scene 1 ROOFTOP dawn
mood: quiet, hopeful

[shot 1 duration=4 camera=wide angle=eye-level movement=slow push-in]
characters: MINH
action: Minh steps onto the rooftop carrying two cups of coffee.
audio: distant city hum, birds, soft wind

[shot 2 duration=5 camera=medium angle=over-the-shoulder movement=static]
characters: MINH, LAN
action: Lan joins Minh at the railing; he hands her a cup.
dialogue: LAN: You actually woke up before the sun today.
```

Rules of thumb:

- Header keys (`title`, `aspect`, `fps`, `style`) come first.
  Aspect is one of `9:16`, `16:9`, `1:1`, `4:5`.
- Entity names are UPPERCASE words; reference them in scenes,
  `characters:` lists and `dialogue:` speakers.
- Shot attributes: `duration` (seconds), `camera` (wide / medium /
  close-up ...), `angle`, `movement`. Multi-word values are fine.
- Shot fields: `characters`, `action`, `dialogue` (repeatable),
  `audio`.

See [examples/rooftop-dawn.shotfilm](examples/rooftop-dawn.shotfilm)
for a complete 3-shot short film.

## How assembly works

`assemble` looks for `shot-01.mp4`, `shot-02.mp4`, ... in the clips
folder, normalizes each clip to the script canvas (scale + pad, fps),
trims or freeze-pads it to the shot duration, adds silent audio to
clips that have none, concatenates everything, and writes a dialogue
`.srt` next to the output. `--burn-subtitles` renders the subtitles
into the video.

## Roadmap

- Reference-image lists per character for image-to-video workflows
- Exporters for more models and for ComfyUI workflows
- Voice-over track mixing from per-shot audio files
- A `new` command that scaffolds a script from a one-line idea

Issues and pull requests are welcome — see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).
