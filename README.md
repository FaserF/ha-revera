<p align="center">
  <img src="images/logo.png" alt="Revera Media Hub" width="420" />
</p>

# Revera Media Hub for Home Assistant

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/FaserF/ha-revera/actions/workflows/ci.yml/badge.svg)](https://github.com/FaserF/ha-revera/actions/workflows/ci.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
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
