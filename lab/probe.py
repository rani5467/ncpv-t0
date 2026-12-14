#!/usr/bin/env python3
"""Real delivery probe (stdlib only). Runs inside a namespace via `ip netns exec`.
  probe.py listen <tcp|udp> <port> <timeout>
  probe.py send   <tcp|udp> <ip> <port> <payload> <timeout>
A flow counts as ALLOWED only if the payload is actually received by the listener
(absence of a reply alone never proves a block)."""
import socket, sys

def listen(proto, port, timeout):
    if proto == "tcp":
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port))
    s.settimeout(timeout)
    if proto == "tcp":
        s.listen(1)
    print("READY", flush=True)
    try:
        if proto == "tcp":
            c, _ = s.accept(); c.settimeout(timeout)
            data = c.recv(256)
        else:
            data, _ = s.recvfrom(256)
        print("RECEIVED " + data.decode(errors="replace"), flush=True)
    except (socket.timeout, OSError):
        print("TIMEOUT", flush=True)

def send(proto, ip, port, payload, timeout):
    try:
        if proto == "tcp":
            s = socket.create_connection((ip, port), timeout=timeout)
            s.sendall(payload.encode()); s.close()
        else:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.sendto(payload.encode(), (ip, port)); s.close()
        print("SENT", flush=True)
    except OSError as e:
        print("ERROR " + str(e), flush=True)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "listen":
        listen(a[1], int(a[2]), float(a[3]))
    else:
        send(a[1], a[2], int(a[3]), a[4], float(a[5]))
