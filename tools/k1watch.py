#!/usr/bin/env python3
"""Standalone K1 print watcher: log status changes until complete/error/timeout."""
import base64, datetime, json, os, socket, struct, sys, time

HOST = sys.argv[1] if len(sys.argv) > 1 else "192.168.3.149"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 3300


def connect(host, port=9999):
    s = socket.create_connection((host, port), timeout=10)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((f"GET / HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
               f"Sec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(4096)
    assert "101" in buf.split(b"\r\n", 1)[0].decode()
    return s


def send(s, obj):
    payload = json.dumps(obj).encode()
    mask = os.urandom(4)
    n = len(payload)
    h = bytearray([0x81])
    if n < 126:
        h.append(0x80 | n)
    elif n < 65536:
        h.append(0x80 | 126); h += struct.pack(">H", n)
    else:
        h.append(0x80 | 127); h += struct.pack(">Q", n)
    h += mask
    s.sendall(bytes(h) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


def recv(s, timeout=3.0):
    try:
        s.settimeout(timeout)
        b1, b2 = s.recv(2)
    except (socket.timeout, BlockingIOError, ConnectionResetError, OSError):
        return None
    op, n = b1 & 0x0F, b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", s.recv(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", s.recv(8))[0]
    if b2 & 0x80:
        s.recv(4)
    data = b""
    while len(data) < n:
        c = s.recv(n - len(data))
        if not c:
            break
        data += c
    if op == 0x8:
        return None
    try:
        return json.loads(data.decode())
    except Exception:
        return None


s = connect(HOST)
send(s, {"ModeCode": "heart_beat", "msg": datetime.datetime.now().isoformat()})
end = time.time() + SECS
nxt, last, prog = time.time(), "", 0
while time.time() < end:
    if time.time() > nxt:
        send(s, {"ModeCode": "heart_beat", "msg": datetime.datetime.now().isoformat()})
        nxt = time.time() + 10
    m = recv(s)
    if not m:
        continue
    if "printProgress" in m or "deviceState" in m:
        sig = {k: m[k] for k in ("printProgress", "nozzleTemp", "targetNozzleTemp", "state",
                                 "layer", "TotalLayer", "printLeftTime") if k in m}
        err = m.get("err")
        if err and err.get("errcode"):
            sig["ERR"] = err
        line = time.strftime("%H:%M:%S") + " " + json.dumps(sig, ensure_ascii=False)
        if line != last:
            print(line, flush=True); last = line
        prog = max(prog, m.get("printProgress") or 0)
        if err and err.get("errcode"):
            print("PRINT ERROR", flush=True); break
        if prog >= 99:
            print("PRINT COMPLETE", flush=True); break
        if sig.get("state") == 4 and prog > 5:
            print(f"print ended early at {prog}%", flush=True); break
print(f"FINAL prog={prog}", flush=True)