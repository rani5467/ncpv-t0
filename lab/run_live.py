#!/usr/bin/env python3
"""Run every flow of flows.yaml against the live namespace lab and record ALLOW/DENY.
usage: sudo python3 run_live.py --out ../out/live_router_faulty.json"""
import argparse, json, pathlib, subprocess, sys, time
import yaml

HERE = pathlib.Path(__file__).resolve().parent
PROBE = str(HERE / "probe.py")

def ns(node, *cmd):
    return ["ip", "netns", "exec", "t0_" + node, *cmd]

def run_flow(f, nodes):
    src, dst, proto = f["src"], f["dst"], f["proto"]
    dst_ip = nodes[dst]["ip"]
    if proto == "icmp":
        r = subprocess.run(ns(src, "ping", "-c", "1", "-W", "1", dst_ip), capture_output=True)
        return "ALLOW" if r.returncode == 0 else "DENY", "ping rc=%d" % r.returncode
    payload = "NCPV-%s" % f["id"]
    port = str(f["dport"])
    lst = subprocess.Popen(ns(dst, sys.executable, PROBE, "listen", proto, port, "2.5"),
                           stdout=subprocess.PIPE, text=True)
    ready = lst.stdout.readline().strip()
    if ready != "READY":
        lst.kill(); return "ERROR", "listener failed"
    subprocess.run(ns(src, sys.executable, PROBE, "send", proto, dst_ip, port, payload, "1.5"),
                   capture_output=True, text=True, timeout=10)
    out = lst.stdout.readline().strip()
    lst.wait(timeout=10)
    ok = out.startswith("RECEIVED") and payload in out
    return ("ALLOW" if ok else "DENY"), out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flows", default=str(HERE.parent / "flows.yaml"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.flows))
    res = {}
    for f in cfg["flows"]:
        obs, detail = run_flow(f, cfg["nodes"])
        res[f["id"]] = {"observed": obs, "detail": detail}
        print("%-3s %-5s %-4s -> %-5s  (%s)" % (f["id"], f["proto"], f.get("dport", ""), obs, detail))
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=2)

if __name__ == "__main__":
    main()
