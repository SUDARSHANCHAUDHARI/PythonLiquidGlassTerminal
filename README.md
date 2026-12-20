# PythonLiquidGlassTerminal

**Web version:** https://liquidglass.three.sudarshantechlabs.com

![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Python 3](https://img.shields.io/badge/python-3-blue) ![Terminal](https://img.shields.io/badge/platform-terminal-lightgrey)

> A wobbling, iridescent glass blob follows your pointer in a warm room, drawn with 24-bit upper-half blocks.

PythonLiquidGlassTerminal ports the liquid glass page's camera sizing, pointer spring, pull direction, wobble, splash timing and six drifting shapes. The terminal renderer approximates the photographed room and physical glass with procedural colour.

## Overview

The WebGL page uses a displaced icosahedron, physical transmission and an HDR restaurant environment. This terminal twin keeps the page's frame state and paints a small truecolour picture with two square pixels per terminal cell.

## Features

- Pointer spring motion, velocity-driven wobble and click ripple.
- Six coloured shapes move behind the glass.
- 24-bit colour upper half blocks (`▀`).
- Snapshot, self-check, twin-check and benchmark modes.
- Terminal state restoration after quit or interruption.

## Usage

```sh
python3 -B liquidglass.py
```

## Keys

- Mouse move: pull the blob.
- Mouse click: start a ripple.
- `Space`: pause or resume.
- `Q`, `Esc`, or `Ctrl-C`: quit.
- Arrow keys: reserved view controls.

## Options

- `--seed N`: repeatable shape setup.
- `--at T`: print one plain-text frame at time T.
- `--selftest`: run known-answer and frame-state checks.
- `--selftest-control`: deliberately fail one check.
- `--dump N`: emit sampled state from N frames for the twin.
- `--bench N`: render N frames and report measured speed.

Set `COLUMNS` and `LINES` for snapshot dimensions. Minimum is 40 × 16.

## Requirements

Python 3 standard library. Live keyboard and mouse input requires a POSIX terminal with 24-bit colour support.

## How It Works

`PAGE` holds the page's sizing and frame-state logic. `checks/js-twin.mjs` extracts the page's own maths block and checks it alongside a multi-frame Python state trace. The renderer approximates the page's HDR reflections, detailed plaster texture, simplex-noise displacement and three.js material pipeline because the terminal has no WebGL shader or image decoder.

## Checks

```sh
python3 -B liquidglass.py --selftest
python3 -B liquidglass.py --selftest-control
node checks/js-twin.mjs
node checks/js-twin.mjs --control
COLUMNS=120 LINES=40 python3 -B liquidglass.py --at 3
COLUMNS=30 LINES=10 python3 -B liquidglass.py --at 1
COLUMNS=120 LINES=40 python3 -B liquidglass.py --bench 90
```

## Tech Stack

- Python 3 standard library.
- ANSI truecolour and upper-half block rendering.
- `termios`, `tty`, and `select` terminal input.
- Node.js twin check with the page's own JavaScript maths.

## License

MIT © 2026 Sudarshan Kishor Chaudhari (SudarshanTechLabs) — see [LICENSE](LICENSE).

---

## About

I'm Sudarshan Kishor Chaudhari, a Senior Quality Engineer, Test Automation specialist, and AI systems builder based in Bangkok, Thailand.

I have 13+ years of experience in software quality engineering, working across SaaS, fintech, gaming, web, mobile, cloud, and digital signage platforms. My background combines hands-on test automation with QA leadership, test strategy, CI/CD, release quality, production investigation, and cross-platform validation.

Alongside my professional QA career, I run [SudarshanTechLabs](https://sudarshantechlabs.com/), my independent engineering and product lab where I design, build, test, and ship software across Android, web, AI, cybersecurity, developer tooling, and cross-platform applications.

### What I work on

- ⚙️ **Quality Engineering & Test Automation** — Playwright, Selenium, Cypress, Appium, API testing, automation frameworks, end-to-end testing, CI/CD, release gates, GitHub Actions, risk-based testing, and production validation
- 🤖 **AI Systems & Automation** — AI agents, multi-agent orchestration, MCP servers, AI-assisted QA, prompt tooling, developer workflows, automation systems, and Claude Code plugins
- 📱 **Mobile & Cross-Platform Applications** — Android applications built with Kotlin and Jetpack Compose, Google Play releases, automated build and publishing pipelines, and cross-platform development spanning iOS, web, Windows, and macOS
- 🌐 **Web Applications & Platforms** — Full-stack applications using Next.js, TypeScript, Firebase, Cloudflare, REST APIs, and modern web infrastructure
- 🛠️ **Developer Tooling & CLI Engineering** — Rust, Python, TypeScript, CLI utilities, multi-repository tooling, build automation, release tooling, and engineering productivity systems
- 🛡️ **Cybersecurity & Observability** — Threat detection, log analysis, security auditing, vulnerability assessment, monitoring, and security-focused developer tools
- 📺 **Digital Signage & Device Platforms** — Content validation, playback testing, device compatibility, production investigation, monitoring, and QA across diverse hardware and operating-system environments

My work sits at the intersection of quality engineering, automation, AI, and software development. I approach products with a QA mindset from the beginning: understanding failure modes, designing for testability, automating repetitive work, and building release confidence into the engineering process.

Through SudarshanTechLabs, I also build products and tools from idea to production, covering architecture, development, testing, CI/CD, automation, monitoring, and ongoing maintenance.

🌐 [sudarshantechlabs.com](https://sudarshantechlabs.com/) · 💼 [LinkedIn](https://linkedin.com/in/sudarshan-chaudhari) · 🐙 [GitHub](https://github.com/SUDARSHANCHAUDHARI) · ✉️ [sunny.sudarshan@gmail.com](mailto:sunny.sudarshan@gmail.com)
