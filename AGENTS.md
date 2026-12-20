# PythonLiquidGlassTerminal Repository Instructions

## Scope

PythonLiquidGlassTerminal is a standard-library Python terminal rendering of the ThreeJSLiquidGlass scene. `liquidglass.py` holds page logic and ANSI drawing. `checks/js-twin.mjs` checks page maths and frame traces.

## Behavior contracts

- Use Python 3 standard library only. No generated caches in this repository.
- Keep page maths and frame update aligned with `../../ThreeJS/ThreeJSLiquidGlass/index.html`; never change the source page.
- Keep renderer output as 24-bit upper half blocks, with two square pixels per terminal cell.
- `--at` must not touch terminal modes. Live terminal state must restore on exit.
- Keep source textures read-only and do not copy external project content into this repository.

## Verification

```sh
python3 -B liquidglass.py --selftest
python3 -B liquidglass.py --selftest-control
node checks/js-twin.mjs
node checks/js-twin.mjs --control
COLUMNS=120 LINES=40 python3 -B liquidglass.py --at 3
COLUMNS=30 LINES=10 python3 -B liquidglass.py --at 1
COLUMNS=120 LINES=40 python3 -B liquidglass.py --bench 90
```

## Repository safety

- Use `SUDARSHANCHAUDHARI <sunny.sudarshan@gmail.com>` for Git operations.
- Stage files explicitly; do not use `git add .`.
- Never commit `.env*`, credentials, private keys, host-local state, or generated caches.
- Visibility is not decided yet. Treat everything committed here as if it will be world-readable.
- Do not add GitHub Actions workflows.
