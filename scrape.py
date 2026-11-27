"""Daily updater for the Mushroom Archive.

Crawls every listing page of vintage-mushroom.net, merges into data.json:
  - new listings are added (firstSeen = today)
  - listings that flipped to SOLD get their sold price (from the product page) and soldOn = today
  - listings that disappear from the shop are kept (archive)
First run (no data.json) fetches every sold item's product page for its price, which takes a while.

data.json format: {"updated": "YYYY-MM-DD", "items": [[pid, name, price, sold(0/1), firstSeen, soldOn], ...]}
"""
import html
import json
import os
import re
import sys
import time
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import requests

BASE = "https://vintage-mushroom.net/"
LIST_URL = BASE + "?mode=srh&cid=&keyword=&sort=n&page={}"
PER_PAGE = 24
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).strftime("%Y-%m-%d")

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (mushroom-archive daily updater)"

ITEM_RE = re.compile(r'<li class="prd_lst_unit[^"]*">(.*?)</li>', re.S)
PID_NAME_RE = re.compile(r'<span class="prd_lst_name[^"]*">\s*<a href="\?pid=(\d+)">(.*?)</a>', re.S)
PRICE_RE = re.compile(r'<span class="prd_lst_price[^"]*">(.*?)</span>', re.S)
TOTAL_RE = re.compile(r"/\s*(\d+)\s*ITEMS")
SALES_RE = re.compile(r'"sales_price_including_tax":(\d+)')


def get(url):
    for i in range(5):
        try:
            r = S.get(url, timeout=30)
            if r.ok:
                return r.content.decode("euc-jp", errors="replace")
        except requests.RequestException:
            pass
        time.sleep(2 * (i + 1))
    raise RuntimeError("failed: " + url)


def parse_list(page_html):
    out = []
    for block in ITEM_RE.findall(page_html):
        m = PID_NAME_RE.search(block)
        if not m:
            continue
        pid = int(m.group(1))
        name = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        sold = "prd_lst_soldout" in block
        price = None
        pm = PRICE_RE.search(block)
        if pm:
            txt = re.sub(r"<[^>]+>", "", pm.group(1))
            nums = re.findall(r"[\d,]+", txt)
            nums = [int(n.replace(",", "")) for n in nums if n.replace(",", "").isdigit()]
            if nums:
                price = nums[-1] if len(nums) > 1 else nums[0]  # tax-included when shown
        out.append((pid, name, price, sold))
    return out


def product_price(pid):
    try:
        m = SALES_RE.search(get(BASE + "?pid=%d" % pid))
    except RuntimeError:
        return None
    return int(m.group(1)) if m else None


def main():
    db = {}
    if os.path.exists(DATA):
        with open(DATA, encoding="utf-8") as f:
            for row in json.load(f)["items"]:
                row = list(row) + [None] * (6 - len(row))
                db[row[0]] = row[:6]
    first_run = not db

    first = get(LIST_URL.format(1))
    total = int(TOTAL_RE.search(html.unescape(re.sub(r"<[^>]+>", " ", first))).group(1))
    pages = -(-total // PER_PAGE)
    print(f"{total} listings on {pages} pages; {len(db)} already known", flush=True)

    seen = {}
    for it in parse_list(first):
        seen[it[0]] = it
    with ThreadPoolExecutor(6) as ex:
        for res in ex.map(lambda p: parse_list(get(LIST_URL.format(p))), range(2, pages + 1)):
            for it in res:
                seen[it[0]] = it
    print(f"crawled {len(seen)} listings", flush=True)
    if len(seen) < 0.9 * total:
        sys.exit("crawl looks incomplete, not saving")

    need_price, added, newly_sold = [], 0, 0
    for pid, (_, name, price, sold) in seen.items():
        row = db.get(pid)
        if row is None:
            row = [pid, name, price, 1 if sold else 0, None if first_run else TODAY, None]
            db[pid] = row
            added += 1
            if sold:
                if not first_run:
                    row[5] = TODAY
                need_price.append(pid)
            continue
        row[1] = name
        if sold and not row[3]:
            row[3], row[5] = 1, TODAY
            newly_sold += 1
            need_price.append(pid)  # confirm final sold price
        elif not sold:
            row[3] = 0
            row[5] = None
            if price:
                row[2] = price
        if sold and not row[2]:
            need_price.append(pid)

    need_price = list(dict.fromkeys(need_price))
    print(f"new: {added}, newly sold: {newly_sold}, fetching {len(need_price)} sold prices", flush=True)
    with ThreadPoolExecutor(8) as ex:
        for pid, p in zip(need_price, ex.map(product_price, need_price)):
            if p:
                db[pid][2] = p

    items = sorted(db.values(), key=lambda r: -r[0])
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump({"updated": TODAY, "items": items}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"saved {len(items)} items", flush=True)


if __name__ == "__main__":
    main()
