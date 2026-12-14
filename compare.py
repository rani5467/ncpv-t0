#!/usr/bin/env python3
"""Compare policy (expected) vs Batfish prediction vs live observation.
usage: python3 compare.py --pred out/predict_B_host_faulty.json --live out/live_host_faulty.json
Metrics:
  agreement      = predicted == observed
  violations     = flows where observed != expected policy  (true problems in the config)
  detected (TP)  = violations that Batfish also predicts as violations
  missed  (FN)   = real violations Batfish did not predict
  false alarms   = Batfish predicts a violation, live shows compliance"""
import argparse, json, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True); ap.add_argument("--live", required=True)
    ap.add_argument("--flows", default=str(ROOT / "flows.yaml"))
    a = ap.parse_args()
    flows = yaml.safe_load(open(a.flows))["flows"]
    pj = json.load(open(a.pred))
    if "error" in pj:
        print("prediction failed for this snapshot:", pj["error"][:200]); return
    pred = pj["predictions"]; live = json.load(open(a.live))
    tp = fn = fp = agree = viol = 0
    print("%-3s %-10s %-7s %-9s %-9s %s" % ("id", "flow", "policy", "batfish", "live", "note"))
    for f in flows:
        i = f["id"]; exp = f["expect"]; p = pred[i]["predicted"]; o = live[i]["observed"]
        note = []
        if p == o: agree += 1
        else: note.append("MISMATCH batfish vs live")
        if o != exp:
            viol += 1
            if p != exp: tp += 1; note.append("violation detected")
            else: fn += 1; note.append("violation MISSED")
        elif p != exp:
            fp += 1; note.append("false alarm")
        label = "%s>%s %s/%s" % (f["src"], f["dst"], f["proto"], f.get("dport", "-"))
        print("%-3s %-10s %-7s %-9s %-9s %s" % (i, label[:10], exp, p, o, "; ".join(note)))
    n = len(flows)
    print("\nagreement batfish/live : %d/%d (%.0f%%)" % (agree, n, 100.0 * agree / n))
    print("real violations        : %d | detected %d | missed %d | false alarms %d" % (viol, tp, fn, fp))

if __name__ == "__main__":
    main()
