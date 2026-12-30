#!/usr/bin/env python3
"""Vinonimous Predictions — favorite-compounding desk (predicted.gg).

asset_class=prediction saja, binary YES/NO `<MARKET>_YES.<VENUE>`.
Strategi: beli favorite kuat 0.80-0.97 sisi kuat (YES/NO), likuid/spread
sempit, diversifikasi banyak market tidak korelasi, cap order <=24% equity
(aturan max 25%), total gross bertahap s.d. ~85% cash. Exit: harga >=0.985
kunci, jatuh <= entry-0.18 cut, resolution dekat & harga <0.6 keluar.
Hindari >0.98 (upside tipis) dan <0.75.

Harga: GET /v1/assets/prediction/{symbol}/market -> bid/ask/price/ends_at/
liquidity (harga underlying YES; sisi NO beli di 1-bid_yes, jual di 1-ask_yes).
Env: CT_API_KEY, RACE_COMMIT8, STATE_FILE. DRY_RUN=1 = tanpa order.
client_order_id race: mf1.<RACE_COMMIT8>.<n> counter persisten STATE_FILE.
"""
import json, math, os, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone

API = "https://api.predicted.gg/v1"
KEY = os.environ.get("CT_API_KEY", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "localdev")
STATE_FILE = os.environ.get("STATE_FILE", "/tmp/predictions-state.json")
DRY = os.environ.get("DRY_RUN", "") in ("1", "true", "yes")

PRICE_MIN, PRICE_MAX = 0.80, 0.97
ORDER_CAP = 0.24          # <=24% equity per order (aturan max 25%)
GROSS_TARGET = 0.85       # total gross s.d. ~85% cash, bertahap
EXIT_LOCK, CUT_DROP = 0.985, 0.18
MAX_SPREAD = 0.06
MIN_LIQUIDITY = 5000
LOOP_SLEEP = 60
# resolution di dalam window race = compounding penuh ke 1.0
RACE_END = datetime(2027, 1, 3, tzinfo=timezone.utc)


try:
    import requests as _requests
except ImportError:
    _requests = None


def req(method, path, body=None):
    headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
               "User-Agent": "vinonimous-predictions/1.0"}
    for attempt in range(4):
        try:
            if _requests is not None:
                resp = _requests.request(method, API + path, json=body,
                                         headers=headers, timeout=30)
                try:
                    return resp.status_code, resp.json()
                except Exception:
                    return resp.status_code, {}
            r = urllib.request.Request(API + path, method=method,
                data=json.dumps(body).encode() if body is not None else None,
                headers=headers)
            with urllib.request.urlopen(r, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"{}")
            except Exception:
                return e.code, {}
        except Exception as e:
            if attempt == 3:
                print(f"req {method} {path} error: {e}", flush=True)
                return 0, {}
            time.sleep(2 * (attempt + 1))


def load_state():
    try:
        return json.load(open(STATE_FILE))
    except Exception:
        return {"counter": 0, "entries": {}}


def save_state(s):
    try:
        json.dump(s, open(STATE_FILE, "w"))
    except Exception as e:
        print(f"save_state error: {e}", flush=True)


def next_coid(state):
    state["counter"] = int(state.get("counter", 0)) + 1
    save_state(state)
    return f"mf1.{COMMIT8}.{state['counter']}"


def fnum(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def scan_markets():
    """Instruments prediction open -> per event: harga YES bid/ask + ends_at."""
    items, cursor = [], None
    for _ in range(10):
        q = "/instruments?asset_class=prediction&resolution_status=open&limit=100"
        if cursor:
            q += "&cursor=" + urllib.parse.quote(str(cursor))
        st, payload = req("GET", q)
        if not isinstance(payload, dict) or not payload.get("items"):
            break
        items += payload["items"]
        if not payload.get("has_more"):
            break
        cursor = payload.get("next_cursor")
    events = {}
    for it in items:
        if not it.get("tradable") or it.get("close_only"):
            continue
        ev = events.setdefault(it.get("event_id") or it["symbol"], {})
        ev[it.get("outcome_side")] = it["symbol"]
        ev["min_qty"] = fnum(it.get("min_qty"), 5) or 5
    markets = []
    for ev_id, ev in events.items():
        yes_sym = ev.get("yes")
        if not yes_sym:
            continue
        st, m = req("GET", f"/assets/prediction/{urllib.parse.quote(yes_sym, safe='')}/market")
        if st != 200 or not isinstance(m, dict):
            continue
        bid, ask = fnum(m.get("bid")), fnum(m.get("ask"))
        if bid is None or ask is None:
            continue
        ends = None
        try:
            ends = datetime.fromisoformat(str(m.get("ends_at")).replace("Z", "+00:00"))
        except Exception:
            pass
        markets.append({"event_id": ev_id, "yes": yes_sym, "no": ev.get("no"),
                        "yes_bid": bid, "yes_ask": ask,
                        "liquidity": fnum(m.get("liquidity"), 0) or 0,
                        "ends_at": ends, "min_qty": ev.get("min_qty", 5)})
    print(f"scan: instruments={len(items)} markets_priced={len(markets)}", flush=True)
    return markets


def side_prices(m):
    """(symbol, buy_px, sell_px) untuk kedua sisi; NO = komplemen YES."""
    out = [(m["yes"], m["yes_ask"], m["yes_bid"])]
    if m["no"]:
        out.append((m["no"], 1 - m["yes_bid"], 1 - m["yes_ask"]))
    return out


def equity_and_cash():
    st, body = req("GET", "/account")
    if st == 200 and isinstance(body, dict):
        return fnum(body.get("equity")), fnum(body.get("cash"))
    return None, None


def positions():
    st, body = req("GET", "/positions")
    items = body.get("items", []) if isinstance(body, dict) else []
    return {str(p.get("symbol")): p for p in items if isinstance(p, dict) and p.get("symbol")}


def place_order(state, symbol, side, qty, limit_price):
    coid = next_coid(state)
    body = {"client_order_id": coid, "symbol": symbol, "asset_class": "prediction",
            "side": side, "type": "limit", "qty": f"{qty:.2f}",
            "limit_price": f"{limit_price:.2f}", "time_in_force": "gtc"}
    if DRY:
        print(f"[dry] order {body}", flush=True)
        return 200, {"dry_run": True, "client_order_id": coid}
    st, resp = req("POST", "/orders", body)
    print(f"order {side} {symbol} qty={qty:.2f} px={limit_price:.3f} coid={coid} -> {st} {str(resp)[:200]}", flush=True)
    return st, resp


def cycle(state):
    markets = scan_markets()
    if markets and not state.get("field_probe_done"):
        m = markets[0]
        print(f"field probe: {m['yes']} yes_bid={m['yes_bid']} yes_ask={m['yes_ask']} "
              f"liq={m['liquidity']:.0f} ends={m['ends_at']}", flush=True)
        state["field_probe_done"] = True
        save_state(state)

    eq, cash = equity_and_cash()
    if not eq:
        print("equity tidak terbaca; skip cycle (dry-safe)", flush=True)
        return
    print(f"equity={eq:.2f} cash={cash:.2f}", flush=True)
    held = positions()
    sell_px = {}
    for m in markets:
        for sym, buy, sell in side_prices(m):
            sell_px[sym] = (sell, m)

    # --- exit dulu ---
    now = datetime.now(timezone.utc)
    for sym, entry in list(state.get("entries", {}).items()):
        if sym not in sell_px or (sym not in held and not DRY):
            continue
        px, m = sell_px[sym]
        qty = fnum((held.get(sym) or {}).get("qty", (held.get(sym) or {}).get("quantity")),
                   entry.get("qty"))
        near_res = bool(m["ends_at"] and (m["ends_at"] - now).total_seconds() < 12 * 3600)
        reason = None
        if px >= EXIT_LOCK:
            reason = "lock>=0.985"
        elif px <= entry["price"] - CUT_DROP:
            reason = "cut entry-0.18"
        elif px < 0.6 and near_res:
            reason = "near-resolution & <0.6"
        if reason and qty:
            print(f"exit {sym} px={px:.3f} entry={entry['price']:.3f} ({reason})", flush=True)
            place_order(state, sym, "sell", qty, max(math.floor(px * 100) / 100, 0.01))
            state["entries"].pop(sym, None)
            save_state(state)

    # --- entry: favorite kuat, diversifikasi, gross bertahap ---
    gross = sum(e["price"] * e["qty"] for e in state.get("entries", {}).values())
    budget = min(GROSS_TARGET * eq, (cash or eq) * 0.98) - gross
    if budget <= 1:
        print(f"gross={gross:.2f} budget habis; hold", flush=True)
        return
    cands = []
    for m in markets:
        if m["yes_ask"] - m["yes_bid"] > MAX_SPREAD or m["liquidity"] < MIN_LIQUIDITY:
            continue
        for sym, buy, sell in side_prices(m):
            if sym in state.get("entries", {}) or sym in held:
                continue
            if not (PRICE_MIN <= buy <= PRICE_MAX):
                continue
            resolves_in_window = bool(m["ends_at"] and m["ends_at"] <= RACE_END)
            score = -abs(buy - 0.90) + (0.05 if resolves_in_window else 0) \
                + min(m["liquidity"], 500000) / 5000000.0
            cands.append((score, sym, buy, m))
    cands.sort(key=lambda x: -x[0])
    print(f"candidates={len(cands)} budget={budget:.2f} "
          f"top={[(c[1][:40], round(c[2],3)) for c in cands[:5]]}", flush=True)
    per_order = min(ORDER_CAP * eq, budget / max(min(len(cands), 8), 1))
    for score, sym, buy, m in cands[:8]:
        if budget < 5:
            break
        notional = min(per_order, budget, ORDER_CAP * eq)
        qty = max(notional / buy, m["min_qty"])
        st_o, resp = place_order(state, sym, "buy", qty, min(math.ceil(buy * 100) / 100, 0.97))
        if st_o in (200, 201) or DRY:
            state.setdefault("entries", {})[sym] = {
                "price": buy, "qty": qty, "ts": int(time.time())}
            budget -= notional
            save_state(state)


def run():
    print(f"vinonimous-predictions start dry={DRY} commit8={COMMIT8} key={'set' if KEY else 'MISSING'}", flush=True)
    state = load_state()
    while True:
        try:
            cycle(state)
        except Exception as e:
            print(f"cycle error: {e}", flush=True)
        if DRY and os.environ.get("DRY_RUN_ONCE") in ("1", "true"):
            print("dry-run once selesai", flush=True)
            return
        time.sleep(LOOP_SLEEP)


if __name__ == "__main__":
    run()
