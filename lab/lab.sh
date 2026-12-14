#!/usr/bin/env bash
# NCPV T0 lab: network namespaces t0_r1 (router) + t0_emp1/t0_hr1/t0_adm1 (hosts).
# Needs root, iproute2, iptables. Touches ONLY namespaces prefixed "t0_" and veth names "t0h_*/t0r_*";
# it never modifies the host's own iptables, routes or sysctls.
# usage: sudo ./lab.sh up | down | apply <router|host> <correct|faulty|restored> | show
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RULES="$HERE/../rules"
PFX="t0_"
NODES="r1 emp1 hr1 adm1"
ACCEPT_ALL=$'*filter\n:INPUT ACCEPT [0:0]\n:FORWARD ACCEPT [0:0]\n:OUTPUT ACCEPT [0:0]\nCOMMIT\n'

link() { # host router host_if router_if host_cidr router_cidr
  local h=$1 r=$2 hif=$3 rif=$4 hc=$5 rc=$6 hn="$PFX$1" rn="$PFX$2"
  ip link add "t0h_$h" type veth peer name "t0r_$h"
  ip link set "t0h_$h" netns "$hn" name "$hif"
  ip link set "t0r_$h" netns "$rn" name "$rif"
  ip -n "$hn" addr add "$hc" dev "$hif"; ip -n "$hn" link set "$hif" up
  ip -n "$rn" addr add "$rc" dev "$rif"; ip -n "$rn" link set "$rif" up
}
reset() { for n in $NODES; do printf '%s' "$ACCEPT_ALL" | ip netns exec "$PFX$n" iptables-restore; done; }
down()  { for n in $NODES; do ip netns del "$PFX$n" 2>/dev/null || true; done; }
up() {
  down
  for n in $NODES; do ip netns add "$PFX$n"; ip -n "$PFX$n" link set lo up; done
  link emp1 r1 eth0 swp1 10.10.20.10/24 10.10.20.1/24
  link hr1  r1 eth0 swp2 10.10.30.10/24 10.10.30.1/24
  link adm1 r1 eth0 swp3 10.10.10.10/24 10.10.10.1/24
  ip netns exec "${PFX}r1" sysctl -qw net.ipv4.ip_forward=1
  ip -n "${PFX}emp1" route add default via 10.10.20.1
  ip -n "${PFX}hr1"  route add default via 10.10.30.1
  ip -n "${PFX}adm1" route add default via 10.10.10.1
  reset
  echo "lab up"
}
apply() {
  local mode=$1 var=$2
  [ "$var" = restored ] && var=correct      # A-B-A check: 'restored' re-applies the correct rules
  reset
  if [ "$mode" = router ]; then
    ip netns exec "${PFX}r1" iptables-restore < "$RULES/router/$var/r1.iptables"
  elif [ "$mode" = host ]; then
    for f in "$RULES/host/$var"/*.iptables; do
      ip netns exec "$PFX$(basename "$f" .iptables)" iptables-restore < "$f"
    done
  else echo "mode must be router|host" >&2; exit 2; fi
  echo "applied mode=$mode variant=$var"
}
show() { for n in $NODES; do echo "== $n"; ip netns exec "$PFX$n" iptables-save -t filter | grep -v '^#' || true; done; }
case "${1:-}" in
  up) up ;; down) down ;; apply) apply "${2:?mode}" "${3:?variant}" ;; show) show ;;
  *) echo "usage: $0 up|down|apply <router|host> <correct|faulty|restored>|show" >&2; exit 2 ;;
esac
