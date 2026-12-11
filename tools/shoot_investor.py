"""Drive the investor presentation and capture every step.

Navigates the demo, opens the investor deck, then steps through the 8
slides, capturing each one after its content has settled.

Run:  py -3.14 tools\\shoot_investor.py
"""
import base64
import json
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9335
OUT = r"E:\AI-Lab\2D-Foil-Simulator\docs\screenshots"
NAMES = ["01-intro", "02-problem", "03-viz", "04-params",
         "05-spectral", "06-compare", "07-arch", "08-value"]


def ws_connect(host, port, path):
    s = socket.create_connection((host, port), timeout=20)
    s.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\n"
               "Upgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
               "Sec-WebSocket-Version: 13\r\n\r\n").encode())
    b = b""
    while b"\r\n\r\n" not in b:
        b += s.recv(4096)
    return s


def send(s, p):
    h = bytearray([0x81])
    n = len(p)
    if n < 126:
        h.append(0x80 | n)
    elif n < 65536:
        h.append(0x80 | 126)
        h += struct.pack(">H", n)
    else:
        h.append(0x80 | 127)
        h += struct.pack(">Q", n)
    s.sendall(bytes(h) + b"\x00\x00\x00\x00" + p)


def recv(s):
    def rd(n):
        b = b""
        while len(b) < n:
            c = s.recv(n - len(b))
            if not c:
                raise ConnectionError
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
    prof = tempfile.mkdtemp(prefix="foilinv_")
    proc = subprocess.Popen([
        CHROME, "--headless=new", "--no-sandbox",
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
        "--window-size=1600,950", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)

    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
    page = next(t for t in tabs if t["type"] == "page")
    s = ws_connect("127.0.0.1", PORT,
                   page["webSocketDebuggerUrl"].split(str(PORT))[1])
    s.settimeout(40)
    mid = [0]
    errors = []

    def call(method, params=None):
        mid[0] += 1
        me = mid[0]
        send(s, json.dumps({"id": me, "method": method,
                            "params": params or {}}).encode())
        while True:
            m = json.loads(recv(s))
            if m.get("id") == me:
                return m.get("result")
            if m.get("method") == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                errors.append(d.get("exception", {}).get("description")
                              or d.get("text"))

    call("Runtime.enable")
    call("Page.enable")
    call("Emulation.setDeviceMetricsOverride",
         {"width": 1600, "height": 950, "deviceScaleFactor": 1, "mobile": False})
    call("Page.navigate", {"url": "http://127.0.0.1:8777/"})
    time.sleep(7)

    def ev(expr):
        r = call("Runtime.evaluate",
                 {"expression": expr, "returnByValue": True})
        return r.get("result", {}).get("value")

    print("open investor tab:", ev(
        """(function(){
          const t=document.querySelector('.tab[data-view=investor]');
          if(t) t.click();
          return t?'clicked':'missing';
        })()"""))
    time.sleep(4)

    print("pause auto:", ev(
        """(function(){
          const b=document.querySelector('#inv-auto');
          if(b && b.textContent.includes('暂停')) b.click();
          return b?b.textContent:'missing';
        })()"""))

    for i, name in enumerate(NAMES):
        ev(f"""(function(){{
          const d=document.querySelectorAll('#inv-dots .dot');
          if(d[{i}]) d[{i}].click();
          return 'ok';
        }})()""")
        time.sleep(0.9)
        st = ev("(document.querySelector('#inv h2')||{}).textContent")
        print(f"step {i+1}: {st}")

        if name == "06-compare":
            filled = False
            for _ in range(40):
                filled = ev("""(function(){
                  const tb=document.querySelector('#cmp-table tbody');
                  if(!tb) return false;
                  return tb.textContent.indexOf('计算中') < 0;
                })()""")
                if filled:
                    break
                time.sleep(0.25)
            print("  table filled:", bool(filled))

        time.sleep(2.0 if i not in (3, 5) else 4.4)
        shot = call("Page.captureScreenshot", {"format": "png"})
        data = base64.b64decode(shot["data"])
        path = f"{OUT}\\inv-{name}.png"
        with open(path, "wb") as fh:
            fh.write(data)
        print(f"  saved {path} ({len(data)} B)")

    print("\nJS exceptions:", errors[:5] if errors else "(none)")
    proc.kill()


if __name__ == "__main__":
    main()
