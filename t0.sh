#!/usr/bin/env bash
# NCPV T0 driver.
#   sudo ./t0.sh live      step 1: run the 4 live scenarios (root, Linux, iproute2+iptables)
#   ./t0.sh predict [host] step 2: build snapshots + ask Batfish (Batfish must be running)
#   ./t0.sh verdict        step 3: flip tests per encoding + negative control
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
case "${1:-}" in
  live)
    ./lab/lab.sh up
    for m in "router correct" "router faulty" "router restored" "host correct" "host faulty" "host restored"; do
      set -- $m; ./lab/lab.sh apply "$1" "$2" >/dev/null
      echo "--- live $1/$2"; python3 lab/run_live.py --out "out/live_$1_$2.json"
    done
    ./lab/lab.sh down ;;
  predict)
    python3 batfish/make_snapshots.py
    python3 batfish/predict.py --host "${2:-localhost}" ;;
  verdict)
    echo "=== Negative control A_control (must predict ALLOW everywhere; filters are absent)"
    python3 compare.py --pred out/predict_A_control.json --live out/live_router_correct.json || true
    for enc in "B_host host" "C1_router router" "C2_router router"; do
      set -- $enc
      echo; echo "=== Encoding $1 (live mode: $2)"
      python3 flip.py --pred-a "out/predict_$1_correct.json" --pred-b "out/predict_$1_faulty.json" \
                      --live-a "out/live_$2_correct.json"    --live-b "out/live_$2_faulty.json" \
                      --pred-c "out/predict_$1_restored.json" --live-c "out/live_$2_restored.json" || true
      python3 compare.py --pred "out/predict_$1_faulty.json" --live "out/live_$2_faulty.json" || true
    done ;;
  *) echo "usage: sudo $0 live | $0 predict [batfish-host] | $0 verdict"; exit 2 ;;
esac
