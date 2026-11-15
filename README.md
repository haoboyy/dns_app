# DNS App — Service Discovery with a Custom DNS Server

A small distributed system of three containerized services that find each other through a custom, UDP-based authoritative DNS server. Built for NYU's Data Communications & Networks course.

```
            HTTP GET /fibonacci                      UDP  TYPE=A query
 Client ───────────────────────────▶  US (8080)  ─────────────────────▶  AS (53533/udp)
                                         │                                    ▲
                                         │ HTTP GET /fibonacci?number=N       │ UDP  TYPE=A registration
                                         ▼                                    │
                                     FS (9090)  ──────────────────────────────┘
                                         ▲
             HTTP PUT /register ─────────┘
```

| Service | Role | Stack | Port |
|---|---|---|---|
| **AS** – Authoritative Server | Stores hostname → IP records and answers lookups over a plain-text UDP protocol; records persist to JSON | Python `socket` | 53533/udp |
| **FS** – Fibonacci Server | Computes Fibonacci numbers; registers its own hostname/IP with the AS | Python, Flask | 9090 |
| **US** – User Server | Resolves the FS hostname through the AS, then forwards the request to the FS | Python, Flask, requests | 8080 |

## How it works

1. **Register** — `PUT /register` on the FS with `{hostname, ip, as_ip, as_port}`. The FS sends a UDP registration to the AS:
   ```
   TYPE=A
   NAME=fibonacci.com VALUE=172.18.0.2 TTL=10
   ```
   The AS saves the record and replies `OK`.
2. **Query** — `GET /fibonacci?hostname=fibonacci.com&fs_port=9090&number=10&as_ip=…&as_port=53533` on the US. The US sends a UDP `TYPE=A` lookup to the AS, gets back the FS address, calls the FS, and returns the result.

Errors map to HTTP status codes: missing or invalid parameters → `400`, DNS lookup or upstream failure → `500`, successful registration → `201`.

## Run with Docker

```bash
docker network create dns-net

docker build -t as ./AS && docker run -d --name as --network dns-net -p 53533:53533/udp as
docker build -t fs ./FS && docker run -d --name fs --network dns-net -p 9090:9090 fs
docker build -t us ./US && docker run -d --name us --network dns-net -p 8080:8080 us

# Register the FS with the AS
curl -X PUT localhost:9090/register -H "Content-Type: application/json" \
  -d '{"hostname":"fibonacci.com","ip":"fs","as_ip":"as","as_port":53533}'

# Query through the US
curl "localhost:8080/fibonacci?hostname=fibonacci.com&fs_port=9090&number=10&as_ip=as&as_port=53533"
# → 55
```

## Project structure

```
AS/   UDP authoritative DNS server (as_server.py, records.json, Dockerfile)
FS/   Fibonacci server + DNS registration (fs_server.py, Dockerfile)
US/   User-facing server that resolves and forwards (us_server.py, Dockerfile)
```
