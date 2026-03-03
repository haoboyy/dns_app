import json
import socket
from flask import Flask, request, Response

app = Flask(__name__)

FS_PORT = 9090

def fib(n: int) -> int:
    if n < 0:
        raise ValueError("negative")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

def send_udp_register(as_ip: str, as_port: int, hostname: str, ip: str, ttl: int = 10) -> bool:
    msg = f"TYPE=A\nNAME={hostname} VALUE={ip} TTL={ttl}\n"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2.0)
    try:
        s.sendto(msg.encode(), (as_ip, as_port))
        data, _ = s.recvfrom(4096)
        return data.decode(errors="ignore").strip() == "OK"
    except Exception:
        return False
    finally:
        s.close()

@app.put("/register")
def register():
    try:
        body = request.get_json(force=True)
    except Exception:
        return Response("Bad Request\n", status=400)

    # Required fields per spec
    for k in ["hostname", "ip", "as_ip", "as_port"]:
        if k not in body:
            return Response("Bad Request\n", status=400)

    hostname = str(body["hostname"])
    ip = str(body["ip"])
    as_ip = str(body["as_ip"])
    try:
        as_port = int(body["as_port"])
    except Exception:
        return Response("Bad Request\n", status=400)

    ok = send_udp_register(as_ip, as_port, hostname, ip, ttl=10)
    if not ok:
        return Response("Registration Failed\n", status=500)

    return Response("Registered\n", status=201)

@app.get("/fibonacci")
def fibonacci():
    num = request.args.get("number", None)
    if num is None:
        return Response("Bad Request\n", status=400)
    try:
        n = int(num)
    except Exception:
        return Response("Bad Request\n", status=400)

    try:
        ans = fib(n)
    except Exception:
        return Response("Bad Request\n", status=400)

    return Response(f"{ans}\n", status=200, mimetype="text/plain")

if __name__ == "__main__":
    # For container
    app.run(host="0.0.0.0", port=FS_PORT, debug=False)
