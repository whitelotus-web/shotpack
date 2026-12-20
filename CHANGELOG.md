# Changelog

## v0.1.0 — first public release

- `.shotfilm` structured screenplay format: header, `@character` /
  `@location` / `@prop` entities, scenes, and shots with camera,
  action, dialogue, audio and duration.
- `shotpack validate` — consistency checks (unknown entities,
  speakers not in shot, missing duration/camera, duplicate shots).
- `shotpack prompts --target veo|flow|generic` — Markdown prompt pack
  with per-shot prompts and expected clip file names.
- `shotpack shots` — JSON shot list with timing and prompts.
- `shotpack subtitles` — dialogue SRT generated from shot timing.
- `shotpack assemble` — ffmpeg assembly of `shot-01.mp4`, ... into a
  finished film on the script canvas, with optional burned subtitles.
- Example 3-shot vertical short film in `examples/`.
