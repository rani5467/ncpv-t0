#!/usr/bin/env python3
"""Ask Batfish what it predicts for every flow of flows.yaml, per snapshot.
usage: python3 predict.py [--host localhost] [snapshot ...]     (default: all in ../snapshots)
Output: ../out/predict_<snapshot>.json  +  a health report (parse status, init issues).
A snapshot with parse failures / init issues must NOT be trusted until inspected."""
import argparse, json, pathlib, sys, time
import yaml
from pybatfish.client.session import Session
from pybatfish.datamodel.flow import HeaderConstraints

ROOT = pathlib.Path(__file__).resolve().parent.parent

def header(f, nodes):
    kw = dict(srcIps=nodes[f["src"]]["ip"], dstIps=nodes[f["dst"]]["ip"],
              ipProtocols=[f["proto"].upper()])
    if f["proto"] == "icmp":
        kw["icmpTypes"] = 8          # echo request
    else:
        kw["dstPorts"] = str(f["dport"])
    return HeaderConstraints(**kw)

def predict_snapshot(bf, name, cfg):
    path = ROOT / "snapshots" / name
    t0 = time.time()
    bf.init_snapshot(str(path), name=name, overwrite=True)
    t_init = time.time() - t0
    bf.set_snapshot(name)
    health = {
        "init_seconds": round(t_init, 2),
        "file_parse_status": bf.q.fileParseStatus().answer().frame().astype(str).to_dict("records"),
        "init_issues": bf.q.initIssues().answer().frame().astype(str).to_dict("records"),
    }
    preds = {}
    for f in cfg["flows"]:
        fr = bf.q.traceroute(startLocation=f["src"], headers=header(f, cfg["nodes"])).answer().frame()
        disp = []
        for traces in fr["Traces"]:
            for t in traces:
                disp.append(str(t.disposition))
        preds[f["id"]] = {"predicted": "ALLOW" if "ACCEPTED" in disp else "DENY",
                          "dispositions": sorted(set(disp))}
    return health, preds

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost")
    ap.add_argument("snapshots", nargs="*")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(ROOT / "flows.yaml"))
    names = a.snapshots or sorted(p.name for p in (ROOT / "snapshots").iterdir() if p.is_dir())
    bf = Session(host=a.host)
    bf.set_network("ncpv-t0")
    (ROOT / "out").mkdir(exist_ok=True)
    for n in names:
        print("=" * 60, "\nSNAPSHOT", n)
        try:
            health, preds = predict_snapshot(bf, n, cfg)
        except Exception as e:                       # a failure IS a T0 result: record it
            print("  FAILED:", type(e).__name__, str(e)[:300])
            json.dump({"error": str(e)}, open(ROOT / "out" / ("predict_%s.json" % n), "w"), indent=2)
            continue
        bad = [r for r in health["file_parse_status"] if "PASSED" not in str(r.get("Status"))]
        print("  parse problems: %d | init issues: %d | init %.1fs" %
              (len(bad), len(health["init_issues"]), health["init_seconds"]))
        for r in bad: print("   parse:", r)
        for r in health["init_issues"][:10]: print("   issue:", r)
        for fid, p in preds.items():
            print("  %-3s -> %-5s %s" % (fid, p["predicted"], p["dispositions"]))
        json.dump({"health": health, "predictions": preds},
                  open(ROOT / "out" / ("predict_%s.json" % n), "w"), indent=2)

if __name__ == "__main__":
    main()
