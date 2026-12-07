#!/usr/bin/env python3
"""API smoke test (dependency-free): python3 tests/api_smoke.py [base_url]

Checks the endpoints the app depends on, their key fields and that none
returns a 5xx. Use it after a deploy or a data change.
"""
import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def get(path):
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read().decode())


def post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read().decode())


def check(name, fn):
    try:
        fn()
        print(f"ok   {name}")
        return True
    except Exception as e:
        print(f"FAIL {name}: {e}")
        return False


def main():
    failures = 0

    def health():
        code, d = get("/api/health")
        assert code == 200 and d.get("status") == "ok", d

    def supermarkets():
        code, d = get("/api/supermarkets")
        items = d.get("supermarkets") or []
        assert len(items) >= 10, f"solo {len(items)} cadenas"
        assert any(s["name"] == "mercadona" for s in items)

    pid = {}

    def search():
        code, d = get("/api/search?q=leche&limit=5")
        assert d.get("total", 0) > 0, "sin resultados"
        assert len(d["results"]) == 5
        r = d["results"][0]
        assert r.get("name") and r.get("supermarket"), r
        pid["id"] = r["id"]

    def detail():
        code, d = get(f"/api/products/{pid['id']}")
        assert d.get("product"), d.get("error")
        assert "current" in d and "prices" in d

    def stats():
        code, d = get("/api/stats")
        assert d["total"]["products"] > 10000
        assert len(d["by_store"]) >= 10

    def matchings():
        code, d = get("/api/matchings?per_page=2")
        assert d.get("total", 0) > 0
        assert d["groups"][0]["product_count"] >= 2

    def offers():
        code, d = get("/api/offers?limit=3")
        assert d.get("total", 0) > 0, "sin ofertas"
        o = d["offers"][0]
        assert o.get("discount") and o["price"] > 0, o

    def basket():
        code, d = get("/api/basket?kind=household")
        assert d.get("stores"), "sin cesta"
        assert d.get("winner") and d["common_count"] > 0
        code, d = get("/api/basket?kind=basic")
        assert d.get("stores"), "sin cesta basica"
        assert d.get("winner") and d["common_count"] > 0

    def batch():
        code, d = get(f"/api/products-batch?ids={pid['id']}")
        assert d["products"] and d["products"][0]["id"] == pid["id"]

    def cart():
        code, d = post("/api/cart/optimize", [{"id": pid["id"], "quantity": 1}])
        assert d["results"][0]["original_id"] == pid["id"]

    def lists():
        code, d = post("/api/lists", {"name": "smoke", "items": []})
        token = d.get("token")
        assert token, d
        code, check_d = get(f"/api/lists/{token}")
        assert check_d.get("name") == "smoke"
        req = urllib.request.Request(BASE + f"/api/lists/{token}", method="DELETE")
        with urllib.request.urlopen(req, timeout=30) as r:
            assert r.status == 200

    for name, fn in [("health", health), ("supermarkets", supermarkets),
                     ("search", search), ("detail", detail), ("stats", stats),
                     ("matchings", matchings), ("offers", offers),
                     ("basket", basket),
                     ("batch", batch), ("cart", cart), ("lists", lists)]:
        failures += 0 if check(name, fn) else 1

    print(f"\n{'OK' if not failures else str(failures) + ' fallos'}")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
