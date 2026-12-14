#!/usr/bin/env python3
"""Build Batfish snapshots from the SAME iptables-save files that the live lab loads
(single-config principle: what Batfish analyses is exactly what runs).
Encodings (what T0 must discriminate):
  A_control      : r1 as FRR/Cumulus-format config, hosts with accept-all iptables   (negative control)
  B_host_<var>   : r1 FRR config + per-host iptables (INPUT)  -> documented path
  C1_router_<v>  : r1 modelled ONLY as a host with 3 interfaces + FORWARD iptables   -> experimental
  C2_router_<v>  : r1 FRR config AND hosts/r1.json carrying FORWARD iptables         -> experimental
usage: python3 make_snapshots.py"""
import json, pathlib, shutil, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "snapshots"
cfg = yaml.safe_load(open(ROOT / "flows.yaml"))
ACCEPT_ALL = "*filter\n:INPUT ACCEPT [0:0]\n:FORWARD ACCEPT [0:0]\n:OUTPUT ACCEPT [0:0]\nCOMMIT\n"

def r1_cfg():
    r = cfg["router"]["r1"]
    lines = ["r1", "# This file describes the network interfaces",
             "auto lo", "iface lo inet loopback", "    address 1.1.1.1/32", ""]
    for ifn, addr in r.items():
        lines += ["auto %s" % ifn, "iface %s" % ifn, "    address %s" % addr, ""]
    lines += ["# ports.conf --", "# (placeholder: plain Linux has no ports.conf)", "",
              "frr version 8.4", "frr defaults traditional", "hostname r1",
              "service integrated-vtysh-config", "!", "line vty", "!"]
    return "\n".join(lines) + "\n"

def host_json(name, iface, prefix, gw, rules_rel):
    return {"hostname": name, "iptablesFile": rules_rel,
            "hostInterfaces": {iface: {"name": iface, "prefix": prefix, "gateway": gw}}}

def router_host_json(rules_rel):
    ifs = {i: {"name": i, "prefix": a} for i, a in cfg["router"]["r1"].items()}
    return {"hostname": "r1", "iptablesFile": rules_rel, "hostInterfaces": ifs}

def write(p, txt):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(txt)

def build(name, frr_cfg, host_rules, router_rules=None, router_as_host=False):
    d = OUT / name
    if d.exists(): shutil.rmtree(d)
    if frr_cfg: write(d / "configs" / "r1.cfg", r1_cfg())
    for h, n in cfg["nodes"].items():
        rel = "iptables/%s.iptables" % h
        write(d / rel, host_rules.get(h, ACCEPT_ALL))
        write(d / "hosts" / ("%s.json" % h),
              json.dumps(host_json(h, n["iface"], "%s/%d" % (n["ip"], n["prefix"]), n["gw"], rel), indent=2))
    if router_rules is not None:
        write(d / "iptables" / "r1.iptables", router_rules)
        write(d / "hosts" / "r1.json", json.dumps(router_host_json("iptables/r1.iptables"), indent=2))
    print("built", name)

def main():
    if OUT.exists(): shutil.rmtree(OUT)
    build("A_control", True, {})
    for v in ("correct", "faulty", "restored"):
        src = "correct" if v == "restored" else v     # restored = correct re-initialised (A-B-A check)
        hr = {p.stem: p.read_text() for p in (ROOT / "rules/host" / src).glob("*.iptables")}
        build("B_host_" + v, True, hr)
        rr = (ROOT / "rules/router" / src / "r1.iptables").read_text()
        build("C1_router_" + v, False, {}, router_rules=rr)
        build("C2_router_" + v, True, {}, router_rules=rr)

if __name__ == "__main__":
    main()
