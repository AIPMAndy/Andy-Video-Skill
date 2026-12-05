# Changelog

All notable changes to Andy-Video-Skill are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added — Andy Digital Human Studio local composition
- Measured narration and subtitle timeline, local 1080×1920 composition, stream and decode QA, capabilities check and sequential batch jobs.
- Voice cloning and audio-driven lip-sync are backend handoffs. Test media contains only non-personal fixtures.

### Added — Andy Digital Human Studio v0.1 (2026-12-05)
- Private local brief, explicit self-image/self-voice consent, zero-budget offline preflight and estimated vertical storyboard.
- Director routing for personal digital-human narration; existing recording requests and explicit engine overrides preserved.
- Eleven offline unit tests with synthetic inputs; generation and rendering remain blocked. No third-party dependencies installed.


### Added — 2026-11-10 (V0.4 proposal)
- Evidence-first product promo planning: deterministic 15-second real-UI shot sequence, clear CTA, machine-readable storyboard and protected handoff notes.
- Asset and audio readiness audit (safe relative paths, public demo-data flag, claim references, single-device continuity and measured narration duration).
- First-class product intent stages in Director, bilingual homepage links and a six-round product promo production guide.
- Six additional standard-library unit tests. This release does not claim the planner renders an MP4 or that new external engines were installed.


### Added — 2026-11-02 (V0.3)
- Expanded verified upstream registry from 22 to 30 projects, preserving all 13 bundled Skills.
- Added deterministic multi-stage routing for Chinese TTS, UI motion, 3D, Lottie, audio beat detection and postprocessing.
- Added eight new routing tests and status-explicit integration documentation; external engines are not yet installed or render-tested.


### Added — 2026-10-31
- New **andy-video-director** unified video orchestration Skill with 22 verified source candidates, route selection, runtime doctor, pinned upstream bootstrap and BB-Video project scaffold.
- Complete pinned BB-Video source available on demand with 30 styles and original MIT notice; official MoneyPrinterTurbo and Remotion Skill packs can be staged on demand.
- Deterministic routing unit tests and CI. Existing 12 Skills are preserved.


## [1.0.0] - 2026-08-14

### Added
- Initial repository creation
- 12 skills aggregated across 5 categories:
  - **01-programmatic-animation**: andy-manim-video, andy-p5js, andy-liquid, text-rain-generator
  - **02-recording-to-video**: andy-screencast-to-viral
  - **03-code-to-video**: react-video, react-content-generator, ai-video-producer
  - **04-script-and-planning**: dbs-script-flow, duizhaochao-script-generator, mrbeast-skill
  - **05-stylized-effects**: andy-paper-collage-explainer
- Bilingual documentation (README, INSTALLATION, CONTRIBUTING, CATALOG)
- Static showcase site under `showcase/` for GitHub Pages
- Helper scripts: `install-all.sh`, `update-skill.sh`, `new-skill.sh`, `verify.sh`
- GitHub Actions: Pages deployment, weekly link check
- MIT License
