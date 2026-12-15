<!-- readme:header-start -->
# repo

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/repo-template/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/repo-template/actions/workflows/ci.yml)
[![GitHub Release](https://img.shields.io/github/v/release/FaserF/repo-template?style=flat-square)](https://github.com/FaserF/repo-template/releases)
[![License](https://img.shields.io/github/license/FaserF/repo-template.svg?style=flat-square)](LICENSE)
[![Hermes Agent](https://img.shields.io/badge/managed_by-Hermes_Fleet_AI-blue.svg)](https://github.com/apps/faserf-hermes-agent)
<!-- ha-marketplace:exclude-end -->

## 🧭 Quick Links

| | | | |
| :--- | :--- | :--- | :--- |
| [📖 Repository](https://github.com/FaserF/repo-template) | [✨ Features](#-features) | [📦 Installation](#-installation) | [🐛 Issues](https://github.com/FaserF/repo-template/issues) |
| [🛡️ Security](SECURITY.md) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |
<!-- readme:header-end -->

<!-- readme:custom-start -->
<!-- ha-marketplace:exclude-start -->
<!-- ha-marketplace:exclude-end -->

Home Assistant custom integration & official companion Revera extension repository for **Revera Media Hub** (`FaserF/hassio-addons/media-hub`) and the **official Revera Android / Android TV apps**.

## Features

- **Supervisor & Zeroconf Auto-Discovery:** Automatically discovers the `media-hub` Home Assistant App (`_revera-hub._tcp.local.`).
- **Official Revera App Support:**
  - **QR Login Transfer (`orpheon://pass`):** Scan the QR code in `media-hub` from your Revera phone app to transfer cookies & extensions over LAN.
  - **Companion Webhook (`ha-revera-companion`):** Install `io.github.faserf.ha_revera_companion` from `revera_extensions/index.json` and configure your external HTTPS HA webhook URL (`SafeNet.kt` requires public HTTPS).
- **Full `media_player` & Native `media_source`:** Play/pause/seek/volume/shuffle/repeat, Spotify Connect & Chromecast source selection, and native Home Assistant Media Browser (`Liked Tracks`, `Playlists`, `Live Hub Audio Stream`).
- **Companion Extensions (`revera_extensions/`):**
  - `ha-revera-companion`: Official Revera app <-> HA webhook sync.
  - `group-sessions-sync`: Collaborative playlist sync for Group Sessions.
  - `youtube-music-cli-bridge` & `soundcloud-cli-bridge`: Optional CLI fallback audio sources.

## Credits & Open-Source Attribution

Explicit thanks and attribution to:

- **[Revera (`caruno-git/Revera`)](https://github.com/caruno-git/Revera)** (GPL-3.0)
- **[Orpheon (`kota-zo/Orpheon`)](https://github.com/kota-zo/Orpheon)** (GPL-3.0)

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
<!-- readme:custom-end -->

<!-- readme:install-start -->
<!-- ha-marketplace:exclude-start -->
## 📦 Installation

### Home Assistant Marketplace (fka HACS) (Recommended)

1. Open **Home Assistant Marketplace** (or **HACS**) in Home Assistant.
2. Search for **repo** (or add `https://github.com/FaserF/repo-template` as a custom repository).
3. Download the integration and restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add Integration** (`repo`).

<!-- ha-marketplace:exclude-end -->
<!-- readme:install-end -->

<!-- readme:support-start -->
## ❤️ Support This Project

> I maintain this project in my **free time** — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.

<div align="center">

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&logo=github-sponsors&logoColor=white)](https://github.com/sponsors/FaserF)&nbsp;&nbsp;
[![PayPal](https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FaserF)

</div>
<!-- readme:support-end -->

<!-- readme:footer-start -->
## 🤖 Autonomous Agent Commands

Interact with `faserf-hermes-agent[bot]` in issues and pull requests:

- `@faserf-hermes-agent review` — Request an on-demand automated code review.
- `@faserf-hermes-agent resolve` — Request autonomous investigation and bugfix PR generation.
- `@faserf-hermes-agent help` — Display supported commands and capabilities.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome via the [issues page](https://github.com/FaserF/repo-template/issues).

## 📄 License

Distributed under the [MIT License](LICENSE).
<!-- readme:footer-end -->
