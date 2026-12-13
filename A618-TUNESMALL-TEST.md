# A618 TUNE_SMALL experiment

This driver is a controlled experiment against the winning stock Turnip baseline.

## Build identity

- Mesa commit: `da3f9ea9b11fc3cf1967a4893a6a78d284652d52`
- NDK: r29
- Android compiler target: API 34
- Mesa platform SDK: 36
- Driver metadata minApi: 28
- Generic AArch64 compiler target; no Cortex-specific `-mtune`
- A618 hardware properties and quirks unchanged, including the A618 blit WFI wait quirk.

## The only runtime-logic change

The default autotune modifier flags now include `TUNE_SMALL`. The default render-mode algorithm remains `BANDWIDTH`.

Turnip normally skips autotuning for render passes with fewer than five draw calls because these small passes can be difficult to hash consistently across command buffers. With `TUNE_SMALL`, those passes are allowed through the existing bandwidth estimator instead of being forced to the default SYSMEM path.

This is not guaranteed to improve performance. Small render passes can be insignificant in many games, and enabling more history/hash work can add CPU overhead or make a game slower. Treat it as an A/B candidate only.

## Test protocol

1. Keep the winning baseline driver available as the rollback option.
2. Use the same game, scene, resolution, graphics settings, FPS cap and thermal starting point.
3. Warm the shader cache in both variants before recording.
4. Run baseline -> TUNE_SMALL -> baseline, with at least five measured passes per stage.
5. Record average FPS, 1% low, frame-time spikes/stutter, CPU load, GPU load, temperature and visual correctness.
6. Reject TUNE_SMALL if 1% low or frame pacing worsens, even if average FPS rises.

## Rollback

Switch the custom-driver selection back to the stock baseline in the game/emulator's driver manager. Do not stack the two packages. No system driver or partition is modified.
