#!/usr/bin/env python3
"""Talk to a Creality K1's CrealityOS websocket (port 9999).

usage:
  k1send.py HOST list                  list gcode files on the printer
  k1send.py HOST print NAME [SECS]     start print NAME, watch status SECS (default 60)

Protocol: heartbeat {"ModeCode": "heart_beat", "msg": ...}; commands
{"method": "get"|"set", "params": {...}}. File list arrives as one
";"-separated string in retGcodeFileInfo (path:name:size:... entries);
starting a print is opGcodeFile "printprt:<path>/<name>".
"""
import base64, datetime, json, os, socket, struct, sys, time

HOST, ACTION = sys.argv[1], sys.argv[2]
NAME = sys.argv[3] if len(sys.argv) > 3 else ""
SECS = float(sys.argv[4]) if len(sys.argv) > 4 else 60.0
GCODE_DIR = "/usr/data/printer_data/gcodes"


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


def recv(s, timeout=2.0):
    s.settimeout(timeout)
    try:
        b1, b2 = s.recv(2)
    except (socket.timeout, BlockingIOError):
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


def hb(s):
    send(s, {"ModeCode": "heart_beat", "msg": datetime.datetime.now().isoformat()})


def watch(s, secs, tag):
    end = time.time() + secs
    nxt = time.time()
    last = ""
    while time.time() < end:
        if time.time() > nxt:
            hb(s); nxt = time.time() + 5
        m = recv(s)
        if not m or "__raw__" in m:
            continue
        if "printProgress" in m or "deviceState" in m:
            sig = {k: m[k] for k in ("printProgress", "nozzleTemp", "targetNozzleTemp",
                                     "state", "deviceState", "layer", "TotalLayer",
                                     "printFileName", "printLeftTime") if k in m}
            err = m.get("err")
            if err and err.get("errcode"):
                sig["ERR"] = err
            line = time.strftime("%H:%M:%S") + " " + json.dumps(sig, ensure_ascii=False)
            if line != last:
                print(line, flush=True); last = line


s = connect(HOST)
hb(s)
if ACTION == "list":
    send(s, {"method": "get", "params": {"reqGcodeFile": 1}})
    end = time.time() + 8
    while time.time() < end:
        m = recv(s)
        if m and "retGcodeFileInfo" in m:
            for e in m["retGcodeFileInfo"]["fileInfo"].split(";"):
                p = e.split(":")
                if len(p) > 2:
                    print(f"{p[1]:60s} {int(p[2]):>9d} B")
            break
elif ACTION == "print":
    send(s, {"method": "set", "params": {"opGcodeFile": f"printprt:{GCODE_DIR}/{NAME}"}})
    print(f"print started: {NAME}", flush=True)
    watch(s, SECS, "print")
else:
    sys.exit(f"unknown action {ACTION}")