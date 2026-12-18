#!/usr/bin/env python3
"""Fake `colab` CLI for colab-gate tests. World state lives in $FAKE_COLAB_WORLD (JSON).

World keys: assignments [{name, endpoint, accel}], gpu_cap (int, 412 when reached),
unavailable [accel...] (503), balance, rate, calls [log of argv].
"""
import fcntl
import json
import os
import sys
import time

WORLD = os.environ["FAKE_COLAB_WORLD"]
SESSIONS = os.environ["COLAB_GATE_COLAB_SESSIONS"]


def main() -> int:
    args = sys.argv[1:]
    with open(WORLD + ".lock", "a+") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        w = json.load(open(WORLD))
        w.setdefault("calls", []).append({"t": time.time(), "args": args})
        rc, out, err = 0, "", ""
        try:
            local = json.load(open(SESSIONS))
        except Exception:
            local = {}
        cmd = args[0]
        if cmd == "sessions":
            out = "\n".join(f"[{a['name']}] {a['endpoint']} | Hardware: {'CPU' if a['accel'] == 'NONE' else a['accel']} | Shape: Standard | Variant: X"
                            for a in w["assignments"]) or "[colab] No active sessions found on server."
        elif cmd == "usage":
            out = f"Current balance: {w['balance']:.2f} compute units\nUsage rate: {w.get('rate', 0):.2f}/hr\nActive assignments: {len(w['assignments'])}"
        elif cmd == "new":
            name = args[args.index("-s") + 1]
            accel = args[args.index("--gpu") + 1].upper() if "--gpu" in args else "NONE"
            gpus = sum(1 for a in w["assignments"] if a["accel"] != "NONE")
            w.setdefault("posts", []).append({"t": time.time(), "accel": accel})
            if accel != "NONE" and gpus >= w.get("gpu_cap", 99):
                rc, err = 1, "[colab] Allocation refused (precondition failed). This can mean too many active sessions"
            elif accel in w.get("unavailable", []):
                rc, err = 1, f"[colab] Backend returned HTTP 503 while allocating {accel}."
            else:
                ep = f"ep-{name}"
                w["assignments"].append({"name": name, "endpoint": ep, "accel": accel})
                local[name] = {"name": name, "endpoint": ep, "accelerator": accel}
                out = "[colab] Session READY."
        elif cmd == "stop":
            name = args[args.index("-s") + 1]
            w["assignments"] = [a for a in w["assignments"] if a["name"] != name]
            local.pop(name, None)
        elif cmd == "exec":
            sys.stdin.read()
        json.dump(w, open(WORLD, "w"))
        json.dump(local, open(SESSIONS, "w"))
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return rc


sys.exit(main())
