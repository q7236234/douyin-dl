# 抖音无水印 (douyin-dl)

Android app that downloads Douyin / TikTok videos without watermark, using only on-device parsing — no third-party APIs, no login, no external services.

- Paste or share a Douyin/TikTok link (or let clipboard auto-detection pick it up); the app resolves the watermark-free `play_addr` locally and saves the video to the gallery album.
- Batch queue, duplicate detection (already-downloaded videos prompt before re-downloading), built-in player, poster saving.
- Single-module Java, zero third-party libraries. Manual build pipeline (aapt2 → javac → d8 → zipalign → apksigner), no Gradle.

## Build

Requires a JDK and Android SDK build-tools 34 + android-34 platform. Paths at the top of `build.sh` point to a local toolchain layout — adjust `JDK`, `SDK`, and `ROOT` for your machine.

Launcher icons are generated, not committed:

```bash
python3 make_icon.py   # writes src/res/mipmap-*/ic_launcher*.png
./build.sh             # produces douyin-dl.apk (debug-signed)
```

For personal use. Respect the platforms' terms and creators' rights.
