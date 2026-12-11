"""Pull Ohio State dining menus from OSU's public Nutrislice feed and write data.json.

Run:  python fetch_menus.py
Needs Python 3.9+ and no extra packages. Covers today plus the next 7 days
for every Columbus-campus dining location.
"""
import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BASE = "https://osu.api.nutrislice.com/menu/api"
TZ = ZoneInfo("America/New_York")
DAYS_AHEAD = 7


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SwipeSmart/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def num(v):
    try:
        return round(float(v), 1)
    except (TypeError, ValueError):
        return 0.0


def numbers_add_up(cal, p, c, f):
    """OSU's data sometimes has impossible numbers. Calories from macros should
    roughly match listed calories; if not, the item is flagged and not ranked."""
    if cal <= 0:
        return False
    est = 4 * p + 4 * c + 9 * f
    diff = abs(est - cal)
    return diff <= 25 or diff / cal <= 0.33


def main():
    today = datetime.now(TZ).date()
    want = [today + timedelta(days=i) for i in range(DAYS_AHEAD + 1)]
    want_iso = {d.isoformat() for d in want}

    schools = get(f"{BASE}/schools/?format=json")
    schools = [s for s in schools if "regional-campus" not in s["slug"]]

    locations, foods, menus = [], [], []
    food_index = {}  # (nutrislice id, serving, nutrition) -> our id
    ingredients = {}  # our id -> ingredient list text (loaded by the page only when asked)

    for s in schools:
        meals = [{"slug": m["slug"], "name": m["name"]} for m in s.get("active_menu_types", [])]
        if not meals:
            continue
        locations.append({"slug": s["slug"], "name": s["name"], "meals": meals})
        # Nutrislice returns a Sunday-Saturday week for any date in it.
        week_starts = sorted({d - timedelta(days=(d.weekday() + 1) % 7) for d in want})
        for m in meals:
            for ws in week_starts:
                url = f"{BASE}/weeks/school/{s['slug']}/menu-type/{m['slug']}/{ws.year}/{ws.month}/{ws.day}/?format=json"
                try:
                    week = get(url)
                except Exception as e:
                    print("skip", url, e)
                    continue
                for day in week.get("days", []):
                    date = day.get("date")
                    if date not in want_iso:
                        continue
                    station = ""
                    for it in day.get("menu_items", []):
                        if it.get("is_station_header") or it.get("is_section_title"):
                            station = (it.get("text") or "").strip()
                            continue
                        fd = it.get("food")
                        if not fd or not fd.get("name"):
                            continue
                        n = fd.get("rounded_nutrition_info") or {}
                        if n.get("calories") is None and n.get("g_protein") is None:
                            continue
                        ss = fd.get("serving_size_info") or {}
                        serv = " ".join(x for x in [ss.get("serving_size_amount") or "", ss.get("serving_size_unit") or ""] if x).strip()
                        cal, p, c, f = num(n.get("calories")), num(n.get("g_protein")), num(n.get("g_carbs")), num(n.get("g_fat"))
                        key = (fd["id"], serv, cal, p, c, f)
                        if key not in food_index:
                            food_index[key] = len(foods) + 1
                            tags = [i.get("name") for i in (fd.get("icons") or {}).get("food_icons", []) if i.get("name")]
                            foods.append({
                                "id": food_index[key], "name": fd["name"].strip(), "serv": serv, "tags": tags,
                                "cal": cal, "p": p, "c": c, "f": f,
                                "fib": num(n.get("g_fiber")), "sug": num(n.get("g_sugar")), "na": num(n.get("mg_sodium")),
                                "ok": numbers_add_up(cal, p, c, f),
                            })
                            ing = " ".join((fd.get("ingredients") or "").split())
                            if ing:
                                ingredients[food_index[key]] = ing[:700] + ("…" if len(ing) > 700 else "")
                        menus.append([s["slug"], m["slug"], date, station, food_index[key]])
                time.sleep(0.2)

    dates = sorted({m[2] for m in menus})
    out = {
        "generated": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": "osu.nutrislice.com (Ohio State Dining Services)",
        "dates": dates, "locations": locations, "foods": foods, "menus": menus,
    }
    with open("data.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"), ensure_ascii=False)
    with open("ingredients.json", "w", encoding="utf-8") as fh:
        json.dump(ingredients, fh, separators=(",", ":"), ensure_ascii=False)
    print(f"{len(ingredients)} ingredient lists")
    print(f"{len(locations)} locations, {len(foods)} foods, {len(menus)} menu rows, dates {dates[:1]}..{dates[-1:]}")


if __name__ == "__main__":
    main()
