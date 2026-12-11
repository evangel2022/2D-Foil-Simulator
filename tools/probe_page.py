"""Headless page probe: load the demo in Chrome, dump console + JS errors.

Uses Chrome's DevTools protocol via the --remote-debugging-port WebSocket,
implemented with the stdlib only (no websocket package needed is not
possible, so we instead use the simpler CDP HTTP + raw socket framing).
"""
import json
import socket
import struct
import subprocess
import sys
import time
import tempfile
import os

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333


def ws_connect(host, port, path):
    s = socket.create_connection((host, port), timeout=10)
    key = "dGhlIHNhbXBsZSBub25jZQ=="
    req = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\n"
           f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
    s.sendall(req.encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += s.recv(4096)
    return s


def ws_send(s, payload: bytes):
    header = bytearray()
    header.append(0x81)                    # FIN + text
    n = len(payload)
    mask = b"\x00\x00\x00\x00"
    if n < 126:
        header.append(0x80 | n)
    elif n < 65536:
        header.append(0x80 | 126)
        header += struct.pack(">H", n)
    else:
        header.append(0x80 | 127)
        header += struct.pack(">Q", n)
    s.sendall(bytes(header) + mask + payload)


def ws_recv(s):
    def rd(n):
        b = b""
        while len(b) < n:
            c = s.recv(n - len(b))
            if not c:
                raise ConnectionError("closed")
            b += c
        return b
    h = rd(2)
    ln = h[1] & 0x7F
    if ln == 126:
        ln = struct.unpack(">H", rd(2))[0]
    elif ln == 127:
        ln = struct.unpack(">Q", rd(8))[0]
    return rd(ln)


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8777/"
    prof = tempfile.mkdtemp(prefix="foilprof_")
    proc = subprocess.Popen([
        CHROME, "--headless=new", "--no-sandbox",
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
        "--window-size=1600,950", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    time.sleep(3)
    import urllib.request
    try:
        tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
    except Exception as e:
        print("cannot reach devtools:", e)
        proc.kill(); return 1
    page = next(t for t in tabs if t["type"] == "page")
    s = ws_connect("127.0.0.1", PORT, page["webSocketDebuggerUrl"].split(str(PORT))[1])

    mid = [0]
    def cmd(method, params=None):
        mid[0] += 1
        ws_send(s, json.dumps({"id": mid[0], "method": method,
                               "params": params or {}}).encode())
        return mid[0]

    cmd("Runtime.enable")
    cmd("Log.enable")
    cmd("Page.enable")
    cmd("Page.navigate", {"url": url})

    events = []
    s.settimeout(1.0)
    t0 = time.time()
    while time.time() - t0 < 12:
        try:
            msg = json.loads(ws_recv(s))
        except socket.timeout:
            continue
        except Exception:
            break
        m = msg.get("method")
        if m == "Runtime.exceptionThrown":
            d = msg["params"]["exceptionDetails"]
            txt = d.get("exception", {}).get("description") or d.get("text")
            events.append(("EXCEPTION", txt))
        elif m == "Runtime.consoleAPICalled":
            typ = msg["params"]["type"]
            args = " ".join(str(a.get("value", a.get("description", "")))
                            for a in msg["params"].get("args", []))
            if typ in ("error", "warning"):
                events.append((typ.upper(), args))
        elif m == "Log.entryAdded":
            e = msg["params"]["entry"]
            if e.get("level") in ("error", "warning"):
                events.append((e["level"].upper(), f"{e.get('text')} {e.get('url','')}"))

    # evaluate some DOM state
    mid[0] += 1
    myid = mid[0]
    ws_send(s, json.dumps({"id": myid, "method": "Runtime.evaluate",
                           "params": {"expression":
                              "JSON.stringify({scn:document.querySelectorAll('.scn').length,"
                              "stxt:document.querySelector('#stxt')?.textContent,"
                              "ds:document.querySelector('#k-ds')?.textContent,"
                              "hud:document.querySelector('#h-dm')?.textContent})",
                              "returnByValue": True}}).encode())
    dom = None
    t1 = time.time()
    while time.time() - t1 < 5:
        try:
            msg = json.loads(ws_recv(s))
        except socket.timeout:
            continue
        if msg.get("id") == myid:
            dom = msg.get("result", {}).get("result", {}).get("value")
            break

    print("=== DOM STATE ===")
    print(dom)
    print()
    print("=== CONSOLE / ERRORS ===")
    if not events:
        print("(none)")
    for kind, txt in events[:25]:
        print(f"[{kind}] {str(txt)[:600]}")

    proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
