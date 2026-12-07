# Copyright (c) 2026 cura-presets
# Cura is released under the terms of the LGPLv3 or higher.
"""Minimal local client for a Creality K1 (CrealityOS).

Only the standard library is used, so this module can also be exercised
outside Cura:

    python3 -c "import K1Client; print(K1Client.default_config())"

The K1 accepts an HTTP multipart upload at ``POST /upload/<name>`` and starts
prints over its websocket on port 9999 with
``{"method": "set", "params": {"opGcodeFile": "printprt:<path>/<name>"}}``.
"""

import base64
import datetime
import http.client
import json
import os
import re
import socket
import struct
import urllib.parse

GCODE_DIR = "/usr/data/printer_data/gcodes"
DEFAULT_HOST = "192.168.3.149"
DEFAULT_HTTP_PORT = 80
DEFAULT_WS_PORT = 9999
CONFIG_NAME = "k1_printer.json"


def default_config():
    """Return the built-in defaults. The printer IP is the one used by the
    rest of this preset repository; override it with k1_printer.json or the
    K1_HOST / K1_PORT / K1_WS_PORT environment variables."""

    return {
        "host": DEFAULT_HOST,
        "port": DEFAULT_HTTP_PORT,
        "ws_port": DEFAULT_WS_PORT,
        "name": "Creality K1",
    }


def load_config(data_dir=None):
    """Load k1_printer.json from the Cura data directory, then apply env vars."""

    config = default_config()
    path = os.environ.get("K1_CONFIG", "")
    if not path and data_dir:
        path = os.path.join(data_dir, CONFIG_NAME)

    if path:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                values = json.load(handle)
            if isinstance(values, dict):
                config.update(values)
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            pass

    config["host"] = os.environ.get("K1_HOST", config["host"])
    try:
        config["port"] = int(os.environ.get("K1_PORT", config["port"]))
    except (TypeError, ValueError):
        config["port"] = DEFAULT_HTTP_PORT
    try:
        config["ws_port"] = int(os.environ.get("K1_WS_PORT", config["ws_port"]))
    except (TypeError, ValueError):
        config["ws_port"] = DEFAULT_WS_PORT
    return config


def safe_filename(name):
    """Make a name that survives an HTTP header and a FAT filesystem."""

    name = os.path.basename(name or "print")
    name = name.replace('"', "_").replace("\\", "_")
    name = "".join(char if 32 <= ord(char) < 127 else "_" for char in name)
    if not name.lower().endswith(".gcode"):
        name += ".gcode"
    return name


def upload_gcode(host, port, name, payload, timeout=120):
    """Upload payload (bytes) as name. Returns (ok, message)."""

    boundary = "----K1CuraBoundary%s" % base64.urlsafe_b64encode(os.urandom(9)).decode()
    body = (
        ("--%s\r\n" % boundary).encode("ascii")
        + ('Content-Disposition: form-data; name="file"; filename="%s"\r\n' % name).encode("ascii")
        + b"Content-Type: application/octet-stream\r\n\r\n"
        + payload
        + ("\r\n--%s--\r\n" % boundary).encode("ascii")
    )
    path = "/upload/" + urllib.parse.quote(name)
    try:
        connection = http.client.HTTPConnection(host, port, timeout=timeout)
        try:
            connection.request(
                "POST",
                path,
                body=body,
                headers={
                    "Content-Type": "multipart/form-data; boundary=%s" % boundary,
                    "Content-Length": str(len(body)),
                },
            )
            response = connection.getresponse()
            raw = response.read()
        finally:
            connection.close()
    except (OSError, http.client.HTTPException) as exception:
        return False, str(exception)

    text = raw.decode("utf-8", "replace").strip()
    try:
        result = json.loads(text)
        if int(result.get("code", 0)) == 200:
            return True, result.get("message", "OK")
        return False, text or "HTTP %s" % response.status
    except (ValueError, TypeError):
        if 200 <= response.status < 300:
            return True, text or "OK"
        return False, "HTTP %s: %s" % (response.status, text[:200])


def _ws_frame(payload):
    data = payload.encode("utf-8")
    mask = os.urandom(4)
    header = bytearray([0x81])
    length = len(data)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header += struct.pack(">H", length)
    else:
        header.append(0x80 | 127)
        header += struct.pack(">Q", length)
    header += mask
    return bytes(header) + bytes(byte ^ mask[index % 4] for index, byte in enumerate(data))


def _ws_recv(sock, timeout=3.0):
    sock.settimeout(timeout)
    try:
        first, second = sock.recv(2)
    except (socket.timeout, BlockingIOError):
        return None
    opcode = first & 0x0F
    length = second & 0x7F
    if length == 126:
        length = struct.unpack(">H", sock.recv(2))[0]
    elif length == 127:
        length = struct.unpack(">Q", sock.recv(8))[0]
    if second & 0x80:
        sock.recv(4)
    data = b""
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            break
        data += chunk
    if opcode == 0x8:
        return None
    try:
        return json.loads(data.decode("utf-8"))
    except ValueError:
        return None


def _ws_send(sock, message):
    sock.sendall(_ws_frame(json.dumps(message)))


def start_print(host, ws_port, name, timeout=8):
    """Ask the K1 to start printing name. Returns (ok, message)."""

    sock = socket.create_connection((host, ws_port), timeout=timeout)
    try:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            "GET / HTTP/1.1\r\n"
            "Host: %s:%s\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        ) % (host, ws_port, key)
        sock.sendall(request.encode("ascii"))
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response += chunk
        if b"101" not in response.split(b"\r\n", 1)[0]:
            return False, "websocket handshake failed"

        _ws_send(sock, {"ModeCode": "heart_beat", "msg": datetime.datetime.now().isoformat()})
        _ws_send(
            sock,
            {
                "method": "set",
                "params": {"opGcodeFile": "printprt:%s/%s" % (GCODE_DIR, name)},
            },
        )
        # Give the printer a moment to acknowledge; failure to read is not fatal.
        _ws_recv(sock, timeout=2.0)
        return True, "print started"
    except (OSError, socket.timeout) as exception:
        return False, str(exception)
    finally:
        sock.close()


def strip_creality_thumbnail(gcode):
    """Remove a leading Creality ``; png begin`` block, if present."""

    if not gcode.startswith("; png begin"):
        return gcode
    match = re.search(r"^;\s*png end\s*$", gcode, re.MULTILINE)
    if not match:
        return gcode
    return gcode[match.end():].lstrip("\r\n")


def creality_thumbnail_block(png_bytes, size=96):
    """Return the K1's thumbnail convention for an encoded PNG."""

    encoded = base64.b64encode(png_bytes).decode("ascii")
    lines = ["; png begin %d*%d %d" % (size, size, len(png_bytes))]
    lines += ["; " + encoded[index:index + 78] for index in range(0, len(encoded), 78)]
    lines += ["; png end", ""]
    return "\n".join(lines) + "\n"
