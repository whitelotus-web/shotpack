# Contributing to shotpack

Thanks for your interest! shotpack is a small tool with a simple goal:
make AI short films easier to plan, generate and assemble.

## Getting started

```bash
git clone <your-fork-url>
cd shotpack
PYTHONPATH=src python3 -m shotpack.cli validate examples/rooftop-dawn.shotfilm
python3 -m pytest tests/ -q   # or: python3 -m unittest discover tests
```

`ffmpeg` and `ffprobe` must be on your PATH to test `assemble`.

## Good first contributions

- New prompt targets (exporters for other video models)
- Validation rules you wish existed while writing a script
- Example `.shotfilm` scripts in `examples/`
- Documentation fixes and clearer error messages

## Guidelines

- Keep the core dependency-free (Python standard library only).
- Add a test for every behavior change.
- Keep the `.shotfilm` format readable in a plain text editor and
  friendly to `git diff`.
- One topic per pull request, with a short description of the problem
  it solves.

## Reporting issues

Please include your `.shotfilm` script (or a minimal version of it),
the command you ran, and the full output. For `assemble` problems,
also include `ffmpeg -version`.
