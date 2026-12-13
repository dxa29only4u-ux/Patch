#!/usr/bin/env python3
"""Enable the Mesa BIG_GMEM autotune experiment on top of A618 TUNE_SMALL + PWR_MAX.

BIG_GMEM is an existing Turnip autotune flag: render passes with >=10 draw calls
are directed to GMEM. This is an A/B test only; upstream documentation warns
that forcing GMEM can reduce performance in many workloads.
"""
from pathlib import Path

target = Path("src/freedreno/vulkan/tu_autotune.cc")
src = target.read_text()

old = "uint32_t mod_flags = static_cast<uint32_t>(mod_flag::TUNE_SMALL);"
new = """uint32_t mod_flags =
         static_cast<uint32_t>(mod_flag::TUNE_SMALL) |
         static_cast<uint32_t>(mod_flag::BIG_GMEM);"""

count = src.count(old)
if count == 1:
    src = src.replace(old, new, 1)
    print("APPLIED: enable BIG_GMEM while preserving TUNE_SMALL")
elif count == 0 and new in src:
    print("ALREADY APPLIED: BIG_GMEM + TUNE_SMALL")
else:
    raise SystemExit(
        f"ANCHOR ERROR: expected one TUNE_SMALL default, found {count}; "
        f"already_patched={new in src}"
    )

# Fail closed if the relevant upstream autotune definitions or parser vanished.
for marker in (
    "BIG_GMEM = BIT(1)",
    "TUNE_SMALL = BIT(2)",
    '"big_gmem"',
    "mod_flag::BIG_GMEM",
    "mod_flag::TUNE_SMALL",
):
    if marker not in src:
        raise SystemExit(f"POST-CHECK FAILED: missing upstream autotune marker: {marker}")

target.write_text(src)
print("A618 BIG_GMEM experiment applied: >=10-draw render passes use GMEM.")
