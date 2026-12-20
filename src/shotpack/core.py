"""Core parser, validator, prompt exporter and assembler for shotpack.

The .shotfilm format is a small, original, line-oriented screenplay format
designed for AI video generation pipelines. It is intentionally dependency
free so scripts stay readable in any text editor and easy to diff in git.
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class Entity:
    kind: str  # character | location | prop
    name: str
    fields: dict = field(default_factory=dict)


@dataclass
class Shot:
    scene: int
    number: int
    duration: float = 0.0
    camera: str = ""
    angle: str = ""
    movement: str = ""
    action: str = ""
    dialogue: list = field(default_factory=list)  # [(speaker, line)]
    audio: str = ""
    characters: list = field(default_factory=list)

    @property
    def id(self) -> str:
        return f"shot-{self.number:02d}"


@dataclass
class Scene:
    number: int
    location: str
    time: str = ""
    fields: dict = field(default_factory=dict)
    shots: list = field(default_factory=list)


@dataclass
class Script:
    title: str = "Untitled"
    aspect: str = "9:16"
    fps: int = 24
    style: str = ""
    meta: dict = field(default_factory=dict)
    entities: dict = field(default_factory=dict)  # name -> Entity
    scenes: list = field(default_factory=list)

    @property
    def shots(self) -> list:
        return [s for scene in self.scenes for s in scene.shots]

    @property
    def total_duration(self) -> float:
        return sum(s.duration for s in self.shots)


_SHOT_RE = re.compile(
    r"^\[shot\s+(?P<num>\d+)(?P<attrs>[^\]]*)\]\s*$", re.IGNORECASE)
_ATTR_RE = re.compile(r"(\w+)=([^\s]+(?:\s(?!\w+=)[^\s]+)*)")


def parse(text: str) -> Script:
    script = Script()
    current_entity = None
    current_scene = None
    current_shot = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("@"):
            parts = line[1:].split(None, 1)
            if len(parts) != 2:
                raise ValueError(f"line {lineno}: expected '@kind NAME'")
            kind, name = parts[0].lower(), parts[1].strip().upper()
            if kind not in ("character", "location", "prop"):
                raise ValueError(f"line {lineno}: unknown entity kind '{kind}'")
            current_entity = Entity(kind=kind, name=name)
            script.entities[name] = current_entity
            current_scene = current_shot = None
            continue

        if line.lower().startswith("scene "):
            # scene 1 ROOFTOP dawn
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"line {lineno}: expected 'scene N LOCATION [time]'")
            current_scene = Scene(number=int(parts[1]),
                                  location=parts[2].upper(),
                                  time=" ".join(parts[3:]))
            script.scenes.append(current_scene)
            current_entity = current_shot = None
            continue

        m = _SHOT_RE.match(line)
        if m:
            if current_scene is None:
                raise ValueError(f"line {lineno}: shot outside a scene")
            attrs = {k.lower(): v.strip()
                     for k, v in _ATTR_RE.findall(m.group("attrs"))}
            current_shot = Shot(
                scene=current_scene.number,
                number=int(m.group("num")),
                duration=float(attrs.get("duration", 0) or 0),
                camera=attrs.get("camera", ""),
                angle=attrs.get("angle", ""),
                movement=attrs.get("movement", ""),
            )
            current_scene.shots.append(current_shot)
            current_entity = None
            continue

        if ":" not in line:
            raise ValueError(f"line {lineno}: expected 'key: value', got '{line}'")
        key, value = line.split(":", 1)
        key, value = key.strip().lower(), value.strip()

        if current_shot is not None:
            if key == "action":
                current_shot.action = value
            elif key == "audio":
                current_shot.audio = value
            elif key == "characters":
                current_shot.characters = [c.strip().upper()
                                           for c in value.split(",") if c.strip()]
            elif key == "dialogue":
                if ":" not in value:
                    raise ValueError(
                        f"line {lineno}: dialogue must be 'NAME: line'")
                speaker, spoken = value.split(":", 1)
                current_shot.dialogue.append(
                    (speaker.strip().upper(), spoken.strip()))
            else:
                raise ValueError(f"line {lineno}: unknown shot field '{key}'")
        elif current_scene is not None:
            current_scene.fields[key] = value
        elif current_entity is not None:
            current_entity.fields[key] = value
        else:
            script.meta[key] = value
            if key == "title":
                script.title = value
            elif key == "aspect":
                script.aspect = value
            elif key == "fps":
                script.fps = int(value)
            elif key == "style":
                script.style = value
    return script


def validate(script: Script) -> list:
    """Return a list of human-readable problems (empty means valid)."""
    problems = []
    if script.aspect not in ("9:16", "16:9", "1:1", "4:5"):
        problems.append(f"unsupported aspect '{script.aspect}' "
                        "(use 9:16, 16:9, 1:1 or 4:5)")
    if not script.scenes:
        problems.append("script has no scenes")
    seen_shots = set()
    for scene in script.scenes:
        loc = script.entities.get(scene.location)
        if loc is None or loc.kind != "location":
            problems.append(
                f"scene {scene.number}: unknown location '{scene.location}' "
                "(declare it with @location)")
        if not scene.shots:
            problems.append(f"scene {scene.number}: has no shots")
        for shot in scene.shots:
            if shot.number in seen_shots:
                problems.append(f"duplicate shot number {shot.number}")
            seen_shots.add(shot.number)
            if shot.duration <= 0:
                problems.append(f"{shot.id}: duration must be > 0 seconds")
            if not shot.action:
                problems.append(f"{shot.id}: missing action")
            if not shot.camera:
                problems.append(f"{shot.id}: missing camera size "
                                "(e.g. camera=wide)")
            for name in shot.characters:
                ent = script.entities.get(name)
                if ent is None or ent.kind != "character":
                    problems.append(
                        f"{shot.id}: unknown character '{name}' "
                        "(declare it with @character)")
            for speaker, _ in shot.dialogue:
                ent = script.entities.get(speaker)
                if ent is None or ent.kind != "character":
                    problems.append(
                        f"{shot.id}: dialogue speaker '{speaker}' is not a "
                        "declared @character")
                elif speaker not in shot.characters:
                    problems.append(
                        f"{shot.id}: speaker '{speaker}' is not listed in "
                        "characters for this shot")
    return problems


def _entity_line(script: Script, name: str) -> str:
    ent = script.entities.get(name)
    if not ent:
        return name.title()
    desc = ent.fields.get("description", "")
    extra = "; ".join(f"{k}: {v}" for k, v in ent.fields.items()
                      if k != "description")
    parts = [f"{name.title()} — {desc}" if desc else name.title()]
    if extra:
        parts.append(extra)
    return ". ".join(parts)


def shot_prompt(script: Script, shot: Shot, scene: Scene,
                target: str = "veo") -> str:
    lines = []
    if script.style:
        lines.append(f"Style: {script.style}.")
    lines.append(f"Location: {_entity_line(script, scene.location)}"
                 + (f", {scene.time}" if scene.time else "") + ".")
    if scene.fields.get("mood"):
        lines.append(f"Mood: {scene.fields['mood']}.")
    for name in shot.characters:
        lines.append(f"Character: {_entity_line(script, name)}.")
    cam = ", ".join(x for x in [shot.camera and f"{shot.camera} shot",
                                shot.angle, shot.movement] if x)
    if cam:
        lines.append(f"Camera: {cam}.")
    lines.append(f"Action: {shot.action}")
    for speaker, spoken in shot.dialogue:
        lines.append(f'{speaker.title()} says: "{spoken}"')
    if shot.audio:
        lines.append(f"Audio: {shot.audio}.")
    lines.append(f"Duration: {shot.duration:g} seconds, "
                 f"aspect ratio {script.aspect}.")
    if target == "veo":
        lines.append("Photorealistic motion, consistent character identity, "
                     "no subtitles, no watermark, no on-screen text.")
    elif target == "flow":
        lines.append("Keep the same characters and location as the previous "
                     "shot for continuity. No subtitles or watermark.")
    return " ".join(lines)


def prompt_pack(script: Script, target: str = "veo") -> str:
    out = [f"# {script.title} — prompt pack ({target})", "",
           f"Aspect {script.aspect}, {script.fps} fps, "
           f"{len(script.shots)} shots, "
           f"total {script.total_duration:g}s.", ""]
    for scene in script.scenes:
        out.append(f"## Scene {scene.number} — {scene.location.title()}"
                   + (f" ({scene.time})" if scene.time else ""))
        out.append("")
        for shot in scene.shots:
            out.append(f"### {shot.id} ({shot.duration:g}s)")
            out.append("")
            out.append(shot_prompt(script, shot, scene, target))
            out.append("")
            out.append(f"Save the generated clip as `{shot.id}.mp4`.")
            out.append("")
    return "\n".join(out)


def shots_json(script: Script) -> str:
    data = {
        "title": script.title,
        "aspect": script.aspect,
        "fps": script.fps,
        "style": script.style,
        "total_duration": script.total_duration,
        "entities": {name: {"kind": e.kind, **e.fields}
                     for name, e in script.entities.items()},
        "shots": [],
    }
    start = 0.0
    for scene in script.scenes:
        for shot in scene.shots:
            entry = asdict(shot)
            entry["id"] = shot.id
            entry["location"] = scene.location
            entry["start"] = round(start, 3)
            entry["end"] = round(start + shot.duration, 3)
            entry["clip_file"] = f"{shot.id}.mp4"
            entry["prompt"] = shot_prompt(script, shot, scene)
            data["shots"].append(entry)
            start += shot.duration
    return json.dumps(data, indent=2, ensure_ascii=False)


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def subtitles_srt(script: Script) -> str:
    blocks, start, index = [], 0.0, 1
    for shot in script.shots:
        if shot.dialogue:
            per = shot.duration / len(shot.dialogue)
            for i, (speaker, spoken) in enumerate(shot.dialogue):
                blocks.append(
                    f"{index}\n{_srt_time(start + i * per)} --> "
                    f"{_srt_time(start + (i + 1) * per)}\n"
                    f"{speaker.title()}: {spoken}\n")
                index += 1
        start += shot.duration
    return "\n".join(blocks)


_CANVAS = {"9:16": (1080, 1920), "16:9": (1920, 1080),
           "1:1": (1080, 1080), "4:5": (1080, 1350)}


def _has_audio(path: Path) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True)
    return bool(out.stdout.strip())


def assemble(script: Script, clips_dir: Path, output: Path,
             burn_subtitles: bool = False) -> Path:
    """Concatenate shot-01.mp4, shot-02.mp4, ... into one film with ffmpeg.

    Each clip is scaled/padded to the script canvas, trimmed or freeze-padded
    to the shot duration, and given silent audio when it has none.
    """
    clips_dir, output = Path(clips_dir), Path(output)
    missing, found = [], []
    for shot in script.shots:
        match = next((p for p in sorted(clips_dir.glob(f"{shot.id}.*"))
                      if p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")),
                     None)
        (found if match else missing).append(match or shot.id)
    if missing:
        raise FileNotFoundError(
            "missing clips for: " + ", ".join(missing) +
            f" (expected {missing[0]}.mp4 etc. in {clips_dir})")

    width, height = _CANVAS[script.aspect]
    tmp = output.parent / (output.stem + "_segments")
    tmp.mkdir(parents=True, exist_ok=True)
    segments = []
    for shot, clip in zip(script.shots, found):
        seg = tmp / f"{shot.id}.mp4"
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
              f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
              f"fps={script.fps},setsar=1,"
              f"tpad=stop_mode=clone:stop_duration={shot.duration},"
              f"trim=duration={shot.duration},setpts=PTS-STARTPTS")
        if _has_audio(clip):
            cmd = ["ffmpeg", "-y", "-i", str(clip), "-vf", vf,
                   "-af", f"aresample=48000,apad,atrim=duration={shot.duration}",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-t", str(shot.duration), str(seg)]
        else:
            cmd = ["ffmpeg", "-y", "-i", str(clip),
                   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                   "-vf", vf, "-map", "0:v", "-map", "1:a",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-t", str(shot.duration), str(seg)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        segments.append(seg)

    list_file = tmp / "concat.txt"
    list_file.write_text("".join(f"file '{s.resolve()}'\n" for s in segments))
    srt_path = output.with_suffix(".srt")
    srt_path.write_text(subtitles_srt(script), encoding="utf-8")

    if burn_subtitles and srt_path.read_text(encoding="utf-8").strip():
        escaped = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
               "-vf", f"subtitles='{escaped}':force_style="
                      "'FontSize=20,PrimaryColour=&H00FFFF&,Outline=2'",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy",
               str(output)]
    else:
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
               "-c", "copy", str(output)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return output
