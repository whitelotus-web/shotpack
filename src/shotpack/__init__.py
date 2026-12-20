"""shotpack — structured AI-film scripts, prompt packs and assembly."""

from .core import Script, Shot, Scene, parse, validate, prompt_pack, shots_json

__version__ = "0.1.0"
__all__ = ["Script", "Shot", "Scene", "parse", "validate",
           "prompt_pack", "shots_json", "__version__"]
