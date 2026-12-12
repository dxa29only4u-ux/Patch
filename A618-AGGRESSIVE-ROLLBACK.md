# A618 A76 CPU-Tuned Build Profile — rollback and A/B test

This branch is isolated from `main`. It does not replace the stock baseline workflow or its artifact.

## Profile changes

- NDK target API and Mesa Android platform SDK: 31 (Android 12 baseline).
- AArch64 compiler scheduling: `-mtune=cortex-a76`, without raising the generic ARMv8 ISA target.
- Mesa's build system explicitly rejects LTO, so ThinLTO is not enabled. No LTO guard is bypassed.
- Mesa source: cloned from upstream `main`, then checked against the baseline artifact's recorded short revision `da3f9ea`. The build aborts if the current clone does not match; it does not silently compare different Mesa revisions.
- A618 device properties, UBWC format policy, KGSL synchronization and blit WFI quirk are not modified.

A76 tuning targets CPU-side driver and shader/pipeline work. It is not a guaranteed increase in GPU shader throughput; only same-scene A/B testing can establish a gain.

## A/B protocol

1. Keep the stock baseline ZIP unchanged.
2. Test baseline and this profile on the same game, scene, resolution, frame cap, driver settings and thermal starting condition.
3. Warm the game identically before recording. Use at least five runs per driver.
4. Record average FPS, 1% low (or minimum FPS if no frame-time tool is available), stutter count, GPU load, temperature and any visual corruption/crash.
5. Reject the profile if it improves average FPS but worsens frame pacing, stability or image correctness.

## Rollback

- Do not merge this branch into `main) until A/B testing is complete.
- To revert the build patch in Git, revert the commit that added `.github/patches/a618-aggressive-lto-api31.patch`.
- To revert a device test, switch back to the stock baseline Turnip ZIP from run `49036548070`; do not stack multiple driver packages.
- Keep the baseline file and checksum as the recovery point:
  `b5d24d2af762f3f1b6e44d7f9260878dff2da1310aecf96c43202adff7dafa68`.

## Not changed intentionally

A618 is listed with the A6xx Gen1 profile and `blit_wfi_quirk = True). Do not disable that wait as an FPS tweak: the source documents an A618 hang in a draw-to-A2D-blit sequence without an intervening event or wait. UBWC and texture prefetch remain at upstream device defaults until device-side measurements justify a change.
