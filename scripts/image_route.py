#!/usr/bin/env python3
"""Plan image execution without prompts, uploads, API calls or model inference."""

import argparse
import json
import sys

import doctor

PROVIDERS = {
    "gpt": {"t2i", "ti2i", "transparent"},
    "boogu": {"t2i", "ti2i", "seed", "custom-size"},
    "agnes": {"t2i", "ti2i", "transparent", "custom-size"},
    "kolors": {"t2i"},
}
GOALS = {
    "general": ("gpt", "agnes", "boogu", "kolors"),
    "local": ("boogu",),
    "speed": ("boogu", "gpt", "agnes", "kolors"),
    "repeatable": ("boogu",),
}


def select(operation, provider, goal, local_only, required, keys, boogu_state, gpt_available):
    wanted = set(required) | {operation}
    if goal == "repeatable":
        wanted.add("seed")
    local_only = local_only or goal == "local"
    if local_only and provider not in ("auto", "boogu"):
        return {"stage": "blocked", "reason": "local_only", "candidates": []}
    order = ("boogu",) if local_only else GOALS[goal]
    if provider != "auto":
        order = (provider,)

    flags = {}
    candidates = []
    for name in order:
        missing = sorted(wanted - PROVIDERS[name])
        if missing:
            candidates.append({"provider": name, "ready": False, "reason": "unsupported", "missing": missing})
            continue
        if name == "boogu":
            assets = set(boogu_state.get("models", []))
            models = [(turbo, fp8, model) for (mode, turbo, fp8), model in doctor.boogu.MATRIX.items()
                      if mode == operation and model in assets]
            if not boogu_state.get("ok") or not boogu_state.get("gpu") or not models:
                candidates.append({"provider": name, "ready": False,
                                   "reason": "local_stack_missing" if not boogu_state.get("ok") else
                                   "cuda_unavailable" if not boogu_state.get("gpu") else "compatible_model_missing"})
                continue
            want_turbo = goal == "speed"
            turbo, fp8, model = min(models, key=lambda item: (item[0] != want_turbo, item[1], item[2]))
            flags[name] = {"model": model, "turbo": turbo, "quantized": fp8, "runner": "scripts/boogu.py"}
        elif name == "gpt":
            if not gpt_available:
                candidates.append({"provider": name, "ready": False, "reason": "host_image_tool_unavailable"})
                continue
            flags[name] = {"runner": "host_image_generation", "model": None}
        else:
            key_name = "AGNES_API_KEY" if name == "agnes" else "AIPING_API_KEY"
            if not keys.get(key_name):
                candidates.append({"provider": name, "ready": False, "reason": "credential_not_configured"})
                continue
            flags[name] = {"runner": f"scripts/{name}.py"}
        candidates.append({"provider": name, "ready": True,
                           "readiness": "local_preflight" if name == "boogu" else
                           "host_tool_reported" if name == "gpt" else "credential_presence_only"})

    chosen = next((row["provider"] for row in candidates if row["ready"]), None)
    if chosen is None:
        return {"stage": "blocked", "reason": "no_matching_ready_provider", "candidates": candidates}
    return {"stage": "route_only", "provider": chosen, "operation": operation,
            "transfers_inputs_to_service": chosen != "boogu", "requested_capabilities": sorted(wanted),
            **flags[chosen], "candidates": candidates}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("t2i", "ti2i"))
    p.add_argument("--provider", choices=("auto", *PROVIDERS), default="auto")
    p.add_argument("--goal", choices=GOALS, default="general")
    p.add_argument("--local-only", action="store_true")
    p.add_argument("--require", choices=("transparent", "seed", "custom-size"), action="append", default=[])
    p.add_argument("--gpt-available", action="store_true",
                   help="set only if the current host exposes its native GPT image tool")
    args = p.parse_args()
    local_only = args.local_only or args.goal == "local"
    needs_boogu = args.provider in ("auto", "boogu")
    needs_cloud_keys = not local_only and args.provider in ("auto", "agnes", "kolors")
    result = select(args.operation, args.provider, args.goal, local_only, args.require,
                    doctor.check_keys() if needs_cloud_keys else {},
                    doctor.check_boogu() if needs_boogu else {}, args.gpt_available)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["stage"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
