import json
import os
import socket

HOST = "0.0.0.0"
PORT = 53533
DB_FILE = os.environ.get("DB_FILE", "records.json")

def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

def parse_message(msg: str) -> dict:
    """
    Parses lines like:
    TYPE=A
    NAME=fibonacci.com VALUE=IP TTL=10
    or
    TYPE=A
    NAME=fibonacci.com
    """
    lines = [ln.strip() for ln in msg.strip().splitlines() if ln.strip()]
    out = {}
    for ln in lines:
        if ln.startswith("TYPE="):
            out["TYPE"] = ln.split("=", 1)[1].strip()
        elif ln.startswith("NAME="):
            rest = ln.split("=", 1)[1].strip()
            # rest can be: "fibonacci.com VALUE=1.2.3.4 TTL=10" or just "fibonacci.com"
            parts = rest.split()
            out["NAME"] = parts[0]
            for p in parts[1:]:
                if "=" in p:
                    k, v = p.split("=", 1)
                    out[k.strip()] = v.strip()
    return out

def make_query_response(name: str, ip: str, ttl: str = "10") -> str:
    return f"TYPE=A\nNAME={name} VALUE={ip} TTL={ttl}\n"

def main():
    db = load_db()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))
    print(f"[AS] UDP server listening on {HOST}:{PORT}")

    while True:
        data, addr = sock.recvfrom(4096)
        msg = data.decode(errors="ignore")
        fields = parse_message(msg)

        # Basic validation
        if fields.get("TYPE") != "A" or "NAME" not in fields:
            sock.sendto(b"ERROR\n", addr)
            continue

        name = fields["NAME"]

        # Registration if VALUE present
        if "VALUE" in fields:
            ip = fields["VALUE"]
            ttl = fields.get("TTL", "10")
            db[name] = {"ip": ip, "ttl": ttl}
            save_db(db)
            sock.sendto(b"OK\n", addr)
            continue

        # Query otherwise
        if name not in db:
            sock.sendto(b"NOTFOUND\n", addr)
            continue

        ip = db[name]["ip"]
        ttl = db[name].get("ttl", "10")
        resp = make_query_response(name, ip, ttl)
        sock.sendto(resp.encode(), addr)

if __name__ == "__main__":
    main()

