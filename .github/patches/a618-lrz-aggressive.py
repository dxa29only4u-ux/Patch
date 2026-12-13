#!/usr/bin/env python3
"""A/B test: disable conservative LRZ invalidation by default on Turnip.

The DRI option remains intact and is still queried at instance creation.
Only its default changes from false to true, allowing LRZ to remain valid
across blend + depth-write draws in workloads that are safe for this.
This can cause rendering artifacts in affected applications.
"""
from pathlib import Path

target = Path("src/freedreno/vulkan/tu_device.cc")
src = target.read_text()

old = "DRI_CONF_DISABLE_CONSERVATIVE_LRZ(false)"
new = "DRI_CONF_DISABLE_CONSERVATIVE_LRZ(true)"

count = src.count(old)
if count == 1:
    src = src.replace(old, new, 1)
    print("APPLIED: default disable_conservative_lrz=false -> true")
elif count == 0 and new in src:
    print("ALREADY APPLIED: conservative LRZ invalidation disabled by default")
else:
    raise SystemExit(
        f"ANCHOR ERROR: expected exactly one LRZ option default, found {count}; "
        f"new_present={new in src}"
    )

# Keep runtime DRI configuration handling unchanged.
required = (
    new,
    'instance->conservative_lrz =',
    '!driQueryOptionb(&instance->dri_options, "disable_conservative_lrz");',
)
for marker in required:
    if marker not in src:
        raise SystemExit(f"POST-CHECK FAILED: missing marker: {marker}")

if old in src:
    raise SystemExit("POST-CHECK FAILED: old conservative-LRZ default remains")

target.write_text(src)
print("A618 aggressive-LRZ default patch applied and audited.")
