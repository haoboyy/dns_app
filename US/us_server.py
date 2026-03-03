import socket
import requests
from flask import Flask, request, Response

app = Flask(__name__)

US_PORT = 8080

def dns_query(as_ip: str, as_port: int, hostname: str) -> str | None:
    msg = f"TYPE=A\nNAME={hostname}\n"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2.0)
    try:
        s.sendto(msg.encode(), (as_ip, as_port))
        data, _ = s.recvfrom(4096)
        text = data.decode(errors="ignore").strip()
        if text in ("NOTFOUND", "ERROR") or not text:
            return None

        # Expect:
        # TYPE=A
        # NAME=xxx VALUE=ip TTL=10
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for ln in lines:
            if ln.startswith("NAME=") and "VALUE=" in ln:
                # NAME=host VALUE=1.2.3.4 TTL=10
                parts = ln.split()
                for p in parts:
                    if p.startswith("VALUE="):
                        return p.split("=", 1)[1]
        return None
    except Exception:
        return None
    finally:
        s.close()

@app.get("/fibonacci")
def fibonacci():
    hostname = request.args.get("hostname")
    fs_port = request.args.get("fs_port")
    number = request.args.get("number")
    as_ip = request.args.get("as_ip")
    as_port = request.args.get("as_port")

    # Validate required params
    if not all([hostname, fs_port, number, as_ip, as_port]):
        return Response("Bad Request\n", status=400)

    try:
        fs_port_i = int(fs_port)
        as_port_i = int(as_port)
        n = int(number)
    except Exception:
        return Response("Bad Request\n", status=400)

    fs_ip = dns_query(as_ip, as_port_i, hostname)
    if not fs_ip:
        return Response("DNS Lookup Failed\n", status=500)

    url = f"http://{fs_ip}:{fs_port_i}/fibonacci"
    try:
        r = requests.get(url, params={"number": str(n)}, timeout=3.0)
    except Exception:
        return Response("FS Request Failed\n", status=500)

    if r.status_code != 200:
        return Response("FS Error\n", status=500)

    return Response(r.text, status=200, mimetype="text/plain")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=US_PORT, debug=False)
