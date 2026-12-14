#!/usr/bin/env python3
"""FLIP TEST - the decisive T0 check.
Does Batfish's prediction change when (and only when) the real behaviour changes
between the 'correct' and the 'faulty' configuration?
usage: python3 flip.py --pred-a out/predict_C1_router_correct.json --pred-b out/predict_C1_router_faulty.json \
                       --live-a out/live_router_correct.json   --live-b out/live_router_faulty.json
Verdict: PASS only if every flow that flipped live also flipped in Batfish, and nothing else flipped."""
import argparse, json

def load(p):
    j = json.load(open(p))
    if "error" in j: raise SystemExit("prediction file contains an error: " + j["error"][:200])
    return j["predictions"] if "predictions" in j else j

ap = argparse.ArgumentParser()
for k in ("pred-a", "pred-b", "live-a", "live-b"): ap.add_argument("--" + k, required=True)
for k in ("pred-c", "live-c"): ap.add_argument("--" + k)   # optional: restored state (A-B-A)
a = ap.parse_args()
pa, pb = load(a.pred_a), load(a.pred_b)
la, lb = json.load(open(a.live_a)), json.load(open(a.live_b))
live_flip = {f for f in la if la[f]["observed"] != lb[f]["observed"]}
pred_flip = {f for f in pa if pa[f]["predicted"] != pb[f]["predicted"]}
print("flows that flipped live    :", sorted(live_flip))
print("flows that flipped Batfish :", sorted(pred_flip))
print("missed flips (Batfish blind to the change):", sorted(live_flip - pred_flip))
print("spurious flips                            :", sorted(pred_flip - live_flip))
ok = live_flip == pred_flip and bool(live_flip)
if a.pred_c and a.live_c:
    pc = load(a.pred_c); lc = json.load(open(a.live_c))
    bad_p = sorted(f for f in pa if pa[f]["predicted"] != pc[f]["predicted"])
    bad_l = sorted(f for f in la if la[f]["observed"] != lc[f]["observed"])
    print("\nA-B-A restore check: prediction differs from first state on", bad_p,
          "| live differs on", bad_l)
    ok = ok and not bad_p and not bad_l
print("\nFLIP TEST:", "PASS - Batfish models this filtering" if ok else
      "FAIL - this encoding is not reliable (see lists above)")
