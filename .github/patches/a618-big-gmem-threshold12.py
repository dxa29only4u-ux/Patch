#!/usr/bin/env python3
"""A/B test: lower A618 BIG_GMEM threshold from >=10 to  >=12 draw calls.

Preserves TUNE_SMALL, the default BANDWIDTH autotune algorithm, and the
previously tested KGSL PWR_MAX path. Only the BIG_GMEM draw-count cutoff changes.
"""
from pathlib import Path

target = Path("src/freedreno/vulkan/tu_autotune.cc")
src = target.read_text()

old_condition = "rp_state->drawcall_count >= 10"
new_condition = "rp_state->drawcall_count  >= 12"
old_comment = "All RPs with >= 10 draws use GMEM."
new_comment = "All RPs with  >= 12 draws use GMEM."

condition_count = src.count(old_condition)
if condition_count == 1:
    src = src.replace(old_condition, new_condition, 1)
    print("APPLIED: BIG_GMEM threshold 10 -> 8 draw calls")
elif condition_count == 0 and new_condition in src:
    print("ALREADY APPLIED: BIG_GMEM threshold is 8 draw calls")
else:
    raise SystemExit(
        f"ANCHOR ERROR: expected one BIG_GMEM threshold condition, "
        f"found {condition_count}; threshold12_present={new_condition in src}"
    )

comment_count = src.count(old_comment)
if comment_count == 1:
    src = src.replace(old_comment, new_comment, 1)
elif comment_count == 0 and new_comment in src:
    print("ALREADY APPLIED: BIG_GMEM comment reflects threshold 8")
else:
    raise SystemExit(
        f"COMMENT ANCHOR ERROR: expected one BIG_GMEM comment, "
        f"found {comment_count}; updated_comment_present={new_comment in src}"
    )

for marker in (
    "mod_flag::BIG_GMEM",
    "mod_flag::TUNE_SMALL",
    new_condition,
    new_comment,
    "algorithm algo = algorithm::DEFAULT;",
):
    if marker not in src:
        raise SystemExit(f"POST-CHECK FAILED: missing marker: {marker}")

if old_condition in src or old_comment in src:
    raise SystemExit("POST-CHECK FAILED: stale threshold-10 marker remains")

target.write_text(src)
print("A618 BIG_GMEM threshold-12 experiment applied and audited.")

# Threshold experiment is isolated from the tested >=10 rollback branch.
