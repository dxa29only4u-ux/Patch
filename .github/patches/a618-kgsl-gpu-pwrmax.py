#!/usr/bin/env python3
"""Apply the isolated A618 KGSL GPU performance-floor experiment.

This does not change shader math, compiler optimization, or GMEM policy.
It makes Turnip's own queue contexts eligible for KGSL power constraints,
requests PWR_MAX, and periodically refreshes that request.
"""
from pathlib import Path
import sys

TARGET = Path("src/freedreno/vulkan/tu_knl_kgsl.cc")
src = TARGET.read_text()

def replace_once(old: str, new: str, label: str) -> None:
    global src
    old_count = src.count(old)
    new_present = new in src
    if old_count == 1:
        src = src.replace(old, new, 1)
        print(f"APPLIED: {label}")
    elif old_count == 0 and new_present:
        print(f"ALREADY APPLIED: {label}")
    else:
        raise SystemExit(
            f"ANCHOR ERROR for {label}: expected exactly one old anchor, "
            f"found {old_count}; new_present={new_present}"
        )

# 1) The kernel only applies the constraint to submissions from an eligible context.
replace_once(
    """      .flags = KGSL_CONTEXT_SAVE_GMEM |
               KGSL_CONTEXT_NO_GMEM_ALLOC |
               KGSL_CONTEXT_PREAMBLE,""",
    """      .flags = KGSL_CONTEXT_SAVE_GMEM |
               KGSL_CONTEXT_NO_GMEM_ALLOC |
               KGSL_CONTEXT_PREAMBLE |
               KGSL_CONTEXT_PWR_CONSTRAINT,""",
    "enable KGSL_CONTEXT_PWR_CONSTRAINT on Turnip queue contexts",
)

# 2) Add the KGSL power-constraint ioctl helper immediately before queue creation.
helper = """static int
a618_set_pwr_max_constraint(int fd, uint32_t context_id)
{
   struct kgsl_device_constraint_pwrlevel pwrlevel = {
      .level = KGSL_CONSTRAINT_PWR_MAX,
   };
   struct kgsl_device_constraint constraint = {
      .type = KGSL_CONSTRAINT_PWRLEVEL,
      .context_id = context_id,
      .data = (void *)&pwrlevel,
      .size = sizeof(pwrlevel),
   };
   struct kgsl_device_getproperty prop = {
      .type = KGSL_PROP_PWR_CONSTRAINT,
      .value = (void *)&constraint,
      .sizebytes = sizeof(constraint),
   };

   return safe_ioctl(fd, IOCTL_KGSL_SETPROPERTY, &prop);
}

"""
anchor = "static int\nkgsl_submitqueue_new(struct tu_device *dev, struct tu_queue *queue)\n{"
if "a618_set_pwr_max_constraint(" not in src:
    if src.count(anchor) != 1:
        raise SystemExit("ANCHOR ERROR: queue creation insertion point is not unique")
    src = src.replace(anchor, helper + anchor, 1)
    print("APPLIED: insert KGSL PWR_MAX ioctl helper")
else:
    print("ALREADY APPLIED: KGSL PWR_MAX ioctl helper")

# 3) Request maximum KGSL power level for the newly created queue context.
replace_once(
    """   queue->msm_queue_id = req.drawctxt_id;

   return 0;""",
    """   queue->msm_queue_id = req.drawctxt_id;

   /* A618 experiment: request the highest KGSL GPU performance level. */
   int pwr_ret = a618_set_pwr_max_constraint(
         dev->physical_device->local_fd, req.drawctxt_id);
   if (pwr_ret)
      mesa_logw("A618 GPU PWR_MAX request failed: %s", strerror(errno));

   return 0;""",
    "request PWR_MAX at queue creation",
)

# 4) Mark actual GPU command submissions as power-constrained.
replace_once(
    ".flags = KGSL_CMDBATCH_SUBMIT_IB_LIST,",
    ".flags = KGSL_CMDBATCH_SUBMIT_IB_LIST | KGSL_CMDBATCH_PWR_CONSTRAINT,",
    "add KGSL_CMDBATCH_PWR_CONSTRAINT to GPU submissions",
)

# 5) Refresh the queue constraint periodically, without an ioctl on every frame.
refresh_old = """      timestamp = req.timestamp;
   } else {
      /* kgsl doesn't support multiple bind commands at once */"""
refresh_new = """      /* Re-assert PWR_MAX every 1000 GPU submissions. */
      static uint32_t a618_pwr_refresh_counter = 0;
      uint32_t a618_pwr_count = p_atomic_inc_return(&a618_pwr_refresh_counter);
      if (a618_pwr_count % 1000 == 0) {
         int pwr_ret = a618_set_pwr_max_constraint(
               queue->device->physical_device->local_fd,
               queue->msm_queue_id);
         if (pwr_ret)
            mesa_logw("A618 GPU PWR_MAX refresh failed at submission %u: %s",
                      a618_pwr_count, strerror(errno));
      }

      timestamp = req.timestamp;
   } else {
      /* kgsl doesn't support multiple bind commands at once */"""
replace_once(refresh_old, refresh_new, "refresh PWR_MAX every 1000 GPU submissions")

TARGET.write_text(src)

# Fail closed if any expected feature marker is absent after patching.
for marker in (
    "KGSL_CONTEXT_PWR_CONSTRAINT",
    "KGSL_CMDBATCH_PWR_CONSTRAINT",
    "KGSL_CONSTRAINT_PWR_MAX",
    "a618_set_pwr_max_constraint",
    "a618_pwr_refresh_counter",
):
    if marker not in src:
        raise SystemExit(f"POST-CHECK FAILED: missing marker {marker}")

print("A618 KGSL GPU power-floor patch applied and audited.")
