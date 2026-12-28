#!/usr/bin/env python3
"""Sync MuseWins Xiaohongshu daily packs into jiewuai /muse-daily/ section.

Usage: sync-muse-daily.py [days]   (default: all packs not yet synced are added;
existing dates are refreshed). Pilot run used last 7 days via --last 7.
"""
import json, re, shutil, sys
from pathlib import Path

HOME = Path.home()
PACKS = HOME / "workspace/goals/muse-use-cases-website/files/promo/daily"
PUBLISHED = HOME / "workspace/muse-use-cases/published.json"
ROOT = HOME / "workspace/toolbox"
DATA = ROOT / "src/data/muse-daily.json"
IMG = ROOT / "public/images/muse-daily"

def section(md, name):
    m = re.search(rf"^## {name}(?:（[^）]*）)?\s*\n(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1).strip() if m else ""

def pack_dir(d):
    # Edition pack (<date>-edNN-xiaohongshu) supersedes the same-day rotation pack
    eds = sorted(PACKS.glob(f"{d}-ed*-xiaohongshu"))
    return eds[-1] if eds else PACKS / f"{d}-xiaohongshu"

def parse_pack(d):
    pack = pack_dir(d)
    md = (pack / "copy_xiaohongshu.md").read_text(encoding="utf-8")
    title = section(md, "标题").splitlines()[0].strip()
    body = [p.strip() for p in section(md, "正文").split("\n\n") if p.strip()]
    tags = section(md, "话题").split()
    img_titles = {}
    for line in section(md, "图片").splitlines():
        m = re.match(r"- (\w+)\.jpg — (.+)", line.strip())
        if m: img_titles[m.group(1)] = re.sub(r"（封面）$", "", m.group(2).strip())
    cases = []
    for line in section(md, "案例").splitlines():
        m = re.match(r"- ([\w-]+)（(.+)）", line.strip())
        if m: cases.append({"slug": m.group(1), "note": m.group(2).strip()})
    return title, body, tags, img_titles, cases

def main():
    last = None
    if "--last" in sys.argv:
        last = int(sys.argv[sys.argv.index("--last") + 1])
    # 2026-12-28+ packs are 3 images (card1 doubles as cover, no cover.jpg);
    # older packs keep the cover requirement so pre-pilot packs stay excluded.
    dates = sorted({p.name[:10] for p in PACKS.glob("*-xiaohongshu")
                    if (p / "copy_xiaohongshu.md").exists()
                    and ((p / "cover.jpg").exists()
                         or (p.name[:10] >= "2026-12-28" and (p / "card1.jpg").exists()))})
    if last: dates = dates[-last:]
    pub = {e["id"]: e["url"] for e in json.loads(PUBLISHED.read_text())["published"]}
    entries, missing = [], []
    for d in dates:
        title, body, tags, img_titles, cases = parse_pack(d)
        if d == "2026-12-16":  # NZ pilot amounts are NZD, pack copy said USD
            body = [b.replace("美元", "新西兰元") for b in body]
            img_titles = {k: v.replace("美元", "新西兰元") for k, v in img_titles.items()}
        for c in cases:
            c["original"] = pub.get(c["slug"])
            c["musewins"] = f"https://musewins.dev/cases/{c['slug']}/"
            if not c["original"]: missing.append(c["slug"])
        dest = IMG / d; dest.mkdir(parents=True, exist_ok=True)
        images = []
        for name in ["cover", "card1", "card2", "card3"]:
            src = pack_dir(d) / f"{name}.jpg"
            if src.exists():
                # 2026-12-16 cover/card2 were regenerated with NZD wording; keep them
                if not (d == "2026-12-16" and name in ("cover", "card2") and (dest / f"{name}.jpg").exists()):
                    shutil.copyfile(src, dest / f"{name}.jpg")
                images.append({"src": f"/images/muse-daily/{d}/{name}.jpg",
                               "alt": img_titles.get(name, title)})
        entries.append({"date": d, "title": title, "body": body, "tags": tags,
                        "images": images, "cases": cases})
    entries.sort(key=lambda e: e["date"], reverse=True)
    DATA.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"synced {len(entries)} days: {[e['date'] for e in entries]}")
    if missing: print("MISSING original urls:", missing)

    # sitemap: rebuild muse-daily entries
    sm = ROOT / "public/sitemap.xml"; s = sm.read_text(encoding="utf-8")
    s = re.sub(r"\s*<url><loc>https://jiewuai\.com/muse-daily/[^<]*</loc>.*?</url>", "", s)
    today = entries[0]["date"] if entries else "2026-12-17"
    add = [f'  <url><loc>https://jiewuai.com/muse-daily/</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>0.8</priority></url>']
    for e in entries:
        add.append(f'  <url><loc>https://jiewuai.com/muse-daily/{e["date"]}/</loc><lastmod>{e["date"]}</lastmod><changefreq>monthly</changefreq><priority>0.7</priority></url>')
    sm.write_text(s.replace("</urlset>", "\n".join(add) + "\n</urlset>"), encoding="utf-8")

    # llms.txt / llms-full.txt: replace muse-daily block between markers
    for fname, full in [("llms.txt", False), ("llms-full.txt", True)]:
        p = ROOT / "public" / fname; t = p.read_text(encoding="utf-8")
        t = re.sub(r"\n## Muse 每日精选\n.*?(?=\n## |\Z)", "\n", t, flags=re.S)
        lines = ["", "## Muse 每日精选", "",
                 "- [Muse 每日精选](https://jiewuai.com/muse-daily/)：每天 3 个 Meta Muse 真实使用案例精选，附原帖链接。"]
        if full:
            for e in entries:
                lines.append(f'- [{e["date"]} {e["title"]}](https://jiewuai.com/muse-daily/{e["date"]}/)：{e["body"][0][:80]}')
        block = "\n".join(lines) + "\n"
        anchor = "\n## 其他\n"
        t = t.replace(anchor, block + anchor) if anchor in t else t.rstrip() + "\n" + block
        p.write_text(t, encoding="utf-8")
    print("sitemap/llms updated")

if __name__ == "__main__":
    main()
