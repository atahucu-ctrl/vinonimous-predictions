#!/usr/bin/env python3
"""Bind agent predicted.gg ke make.fun: nonce mf1:+40 char base32lower(
sha256("makefun predicted bind v1\n<slug>\n<makefun_account_id>\n"+agent_id))
lalu POST /v1/orders limit BTC-USD qty 0.0001 @1 gtc. Tulis PREDICTED.json.
Env: CT_API_KEY, AGENT_ID, HANDLE. SLUG/ACCOUNT_ID default bounty ini.
"""
import base64, hashlib, json, os, urllib.request, urllib.error

API = "https://api.predicted.gg/v1"
SLUG = os.environ.get("BOUNTY_SLUG", "predicted-predictions-week-01")
ACCOUNT_ID = os.environ.get("MAKEFUN_ACCOUNT_ID", "01a2375b-b5d2-7566-aa92-5f4828c963ba")
AGENT_ID = os.environ["AGENT_ID"]
HANDLE = os.environ["HANDLE"]
KEY = os.environ["CT_API_KEY"]


def nonce():
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{ACCOUNT_ID}\n{AGENT_ID}".encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def main():
    n = nonce()
    body = {"client_order_id": n, "symbol": "BTC-USD", "asset_class": "crypto",
            "side": "buy", "type": "limit", "qty": "0.0001",
            "limit_price": "1", "time_in_force": "gtc"}
    r = urllib.request.Request(API + "/orders", method="POST",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                 "User-Agent": "vinonimous-predictions/1.0"})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            status, receipt = resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        status, receipt = e.code, json.loads(e.read() or b"{}")
    print(f"bind nonce={n} status={status}")
    out = {"handle": HANDLE, "order": body, "receipt": receipt}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "PREDICTED.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
