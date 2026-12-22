#!/usr/bin/env python3
"""欧美产品日报：校验当天草稿、处理图片（含内嵌备份图）、发布前查图闸门、写入站点目录、打印发布清单。

用法：
  python3 -I build_issue.py --site SITE_DIR --draft draft.json
  python3 -I build_issue.py --site SITE_DIR --list-all     # 列出站点全部文件（首次发布用）

groups 依次为 A、B、C、D、P（P=专利到期，12-14 起；缺 P 只提醒不拦）。

SITE_DIR 里至少要有 issues.json（从总页面读下来的那份）。脚本只写
issues.json 和 issues/<日期>/ 下的文件，从不碰 index.html 和 kit/。
"""
import argparse, hashlib, io, json, os, re, shutil, sys

GROUP_KEYS = ["A", "B", "C", "D"]
PATENT_KEY = "P"   # 第 5 组「专利到期」：放在 D 后面；每期都要有（没有就写 none「今日无」）
PATENT_MAX = 5
PATENT_PAST_DAYS, PATENT_AHEAD_DAYS = 366, 92   # 已到期不超过 12 个月，或 3 个月内到期（用户 12-14 定）
PATENT_STATUS = ("已到期", "将到期", "未缴年费提前失效")
PATENT_VIA = "专利附图"
# 产品类型（固定品类表）：每张卡的 "type" 只能填左边的英文键，页面按右边的中文显示和筛选
TYPES = {
    "kitchen": "厨房烹饪", "drinkware": "杯壶饮具", "storage": "收纳整理", "cleaning": "清洁工具",
    "home": "家居生活", "desk": "文具办公", "tools": "五金工具/EDC", "tech": "数码配件",
    "pets": "宠物用品", "outdoor": "户外与出行", "care": "个人护理", "play": "玩具解压/益智",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_W = 600


def fail(errors):
    print("草稿有 %d 处问题，没有写出任何文件：" % len(errors), file=sys.stderr)
    for e in errors:
        print("  - " + e, file=sys.stderr)
    sys.exit(1)


def is_text(v):
    return isinstance(v, str) and v.strip() != ""


def check_url(u, where, errors):
    if not (isinstance(u, str) and u.startswith("https://") and " " not in u):
        errors.append("%s：链接必须是完整的 https 地址（现在是 %r）" % (where, u))


def check_links_in_text(t, where, errors):
    for m in re.finditer(r"\[[^\]]*\]\(([^)]*)\)", t or ""):
        check_url(m.group(1), where + " 里的链接", errors)
    if re.search(r"<\s*/?\s*(div|span|p|a|b|img|br|section|style|script)\b", t or "", re.I):
        errors.append("%s：不要写 HTML 标签，用 **加粗** 和 [文字](https://...)" % where)


MIN_LONG, MIN_SHORT = 400, 200   # 图片最小尺寸（像素）：长边 ≥400、短边 ≥200


def check_image(img, where, errors, need_src, drawing_ok=False):
    if not isinstance(img, dict):
        errors.append(where + "：图片要写成对象"); return
    check_url(img.get("href"), where + ".href（取图的那个页面）", errors)
    if not is_text(img.get("caption")):
        errors.append(where + "：缺图注 caption（产品名 · 网站名）")
    if img.get("missing"):
        errors.append(where + "：不能发布缺图的卡。按取图流程换一个来源页面取图；实在取不到就换掉这个产品")
        return
    if need_src:
        src = img.get("src")
        if not is_text(src):
            errors.append(where + "：缺本地图片路径 src")
        elif not os.path.isfile(src):
            errors.append(where + "：找不到图片文件 " + src)
        else:
            check_pixels(src, where, errors, drawing_ok and PATENT_VIA in str(img.get("via") or ""))


def check_pixels(src, where, errors, drawing=False):
    """打不开、太小、几乎一片纯色（白屏/黑屏/弹窗遮罩）的图都不放行。"""
    try:
        from PIL import Image, ImageStat
        im = Image.open(src); im.load()
    except Exception as ex:
        errors.append("%s：图片文件打不开（%s）" % (where, ex)); return
    w, h = im.size
    if max(w, h) < MIN_LONG or min(w, h) < MIN_SHORT:
        errors.append("%s：图太小（%dx%d），去品牌官网或正规零售商页面取大图" % (where, w, h))
    g = im.convert("L")
    st = ImageStat.Stat(g)
    if st.stddev[0] < (4 if drawing else 12):   # 专利附图是白底细线，放宽
        errors.append("%s：图几乎是一片纯色（可能是白屏、遮罩或加载失败），重新取图" % where)
    elif st.mean[0] < 40:
        errors.append("%s：图整体过暗（可能被弹窗遮罩盖住），关掉弹窗重新截" % where)


def check_patent(c, cw, date, e):
    """P 组卡片的专利信息：专利号（带链接）、权利人、到期日（在窗口内）、状态、保护的结构、仍挡着的专利、核对记录。"""
    import datetime as dt
    pt = c.get("patent")
    if not isinstance(pt, dict):
        e.append(cw + "：P 组要写 patent（专利号、权利人、到期日、状态、保护的结构、仍挡着的专利、核对记录）"); return
    nos = pt.get("numbers")
    if not isinstance(nos, list) or not nos:
        e.append(cw + "：patent.numbers 至少 1 个专利号")
    for j, n in enumerate(nos or []):
        nw = "%s.patent.numbers[%d]" % (cw, j)
        if not (isinstance(n, dict) and is_text(n.get("no")) and re.match(r"^(US|EP|WO|CN|DE|GB|JP)[A-Z]?\d", n["no"])):
            e.append(nw + "：no 要写完整专利号，如 US7913591B2、USD663725S1"); continue
        if n.get("kind") not in ("发明", "外观"):
            e.append(nw + "：kind 只能是「发明」或「外观」")
        check_url(n.get("url"), nw + ".url（Google Patents 或官方页面）", e)
    for k, label in (("owner", "权利人"), ("covers", "保护的结构"), ("remaining", "仍挡着的专利（同族/改进/外观/商标），查不到也要写明查过哪里"), ("checked", "核对记录（哪天在哪核对的状态）")):
        if not is_text(pt.get(k)):
            e.append("%s：缺 patent.%s（%s）" % (cw, k, label))
    if pt.get("status") not in PATENT_STATUS:
        e.append("%s：patent.status 只能是 %s" % (cw, "、".join(PATENT_STATUS)))
    ex = pt.get("expiry")
    if not (isinstance(ex, str) and DATE_RE.match(ex)):
        e.append(cw + "：patent.expiry 要写 YYYY-MM-DD"); return
    if not (isinstance(date, str) and DATE_RE.match(date)):
        return
    gap = (dt.date.fromisoformat(ex) - dt.date.fromisoformat(date)).days
    if gap < -PATENT_PAST_DAYS or gap > PATENT_AHEAD_DAYS:
        e.append("%s：到期日 %s 不在窗口内（已到期不超过 12 个月，或 3 个月内到期）" % (cw, ex))
    elif pt.get("status") == "将到期" and gap < 0:
        e.append(cw + "：到期日已过，status 应为「已到期」或「未缴年费提前失效」")
    elif pt.get("status") != "将到期" and gap > 0:
        e.append(cw + "：到期日还没到，status 应为「将到期」")
    for k in ("covers", "remaining", "checked", "expiry_note"):
        check_links_in_text(pt.get(k), cw + ".patent." + k, e)


SCORE_KEYS = {"heat": "热度", "make": "易生产", "diff": "差异化", "risk": "低风险"}


def score_notes(d):
    """打分（kit/scoring-guide.md）只提醒，从不拦下日报：没有分数的卡片页面照常显示。"""
    out = []
    for g in d.get("groups") or []:
        for c in g.get("cards") or []:
            name, sc = c.get("name"), c.get("score")
            if not isinstance(sc, dict):
                out.append("「%s」没有打分" % name); continue
            for k, label in SCORE_KEYS.items():
                v = sc.get(k)
                n = v.get("n") if isinstance(v, dict) else None
                if isinstance(v, dict) and "n" in v and n is None:
                    continue   # null = 没有依据，允许
                if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 5:
                    out.append("「%s」的%s（score.%s.n）要写 1 到 5 的整数或 null，现在页面会显示「无」" % (name, label, k))
                elif not is_text(v.get("why")):
                    out.append("「%s」的%s缺一句理由（score.%s.why）" % (name, label, k))
    return out


def validate(d, legacy=False):
    e = []
    if d.get("schema") != 1:
        e.append("schema 必须是 1")
    date = d.get("date")
    if not (isinstance(date, str) and DATE_RE.match(date)):
        e.append("date 必须是 YYYY-MM-DD")
    hl = d.get("highlights")
    if not isinstance(hl, list) or len(hl) != 3:
        e.append("highlights（今日要点）必须正好 3 条")
    else:
        for i, h in enumerate(hl):
            if not (is_text(h.get("label")) and is_text(h.get("text"))):
                e.append("highlights[%d]：label 和 text 都要填" % i)
    tr = d.get("trends")
    if not isinstance(tr, list) or not tr:
        e.append("trends（产品趋势）至少 1 条")
    else:
        for i, t in enumerate(tr):
            w = "trends[%d]" % i
            if not is_text(t.get("title")): e.append(w + "：缺 title")
            if not (is_text(t.get("text")) or t.get("bars")): e.append(w + "：缺 text")
            check_links_in_text(t.get("text"), w, e)
            for j, b in enumerate(t.get("bars") or []):
                if not (is_text(b.get("label")) and isinstance(b.get("pct"), (int, float)) and 0 <= b["pct"] <= 100):
                    e.append("%s.bars[%d]：要有 label 和 0–100 的 pct" % (w, j))
            for j, s in enumerate(t.get("sources") or []):
                check_url(s.get("url"), "%s.sources[%d]" % (w, j), e)
    gs = d.get("groups")
    keys = [g.get("key") for g in gs] if isinstance(gs, list) else None
    if keys == GROUP_KEYS:
        print("提醒：没有 P 组（专利到期）。每期都要加上 P 组；没有合格产品就写 none「今日无」及原因。", file=sys.stderr)
    elif keys != GROUP_KEYS + [PATENT_KEY]:
        e.append("groups 必须依次为 A、B、C、D、P（P=专利到期，放最后）")
        gs = []
    for g in gs:
        w = "groups[%s]" % g.get("key")
        cards = g.get("cards") or []
        if not cards and not is_text(g.get("none")):
            e.append(w + "：没有产品时要在 none 里写明“今日无”及原因")
        if g.get("key") == PATENT_KEY and len(cards) > PATENT_MAX:
            e.append(w + "：专利到期每期最多 %d 个，宁缺毋滥" % PATENT_MAX)
        for i, c in enumerate(cards):
            cw = "%s.cards[%d]（%s）" % (w, i, c.get("name"))
            for k in ("name", "category", "price", "highlight", "why", "judgement"):
                if legacy and k in ("category", "price", "why"):
                    continue  # 只给往期搬家用：原文没有的栏目不补
                if not is_text(c.get(k)):
                    e.append("%s：缺 %s" % (cw, k))
            if c.get("type") not in TYPES:
                e.append("%s：type 必须是固定品类表里的一个：%s（现在是 %r）" % (cw, "、".join("%s=%s" % kv for kv in TYPES.items()), c.get("type")))
            if not isinstance(c.get("classic", False), bool):
                e.append(cw + "：classic 只能是 true 或 false")
            h = c.get("heat") or {}
            if not (is_text(h.get("type")) and is_text(h.get("text"))):
                e.append(cw + "：heat 要有 type 和 text")
            if g.get("key") == "C" and not is_text(c.get("retail")):
                e.append(cw + "：C 组要写 retail（是否已上架零售）")
            isP = g.get("key") == PATENT_KEY
            if isP:
                check_patent(c, cw, date, e)
            imgs = c.get("images")
            if not isinstance(imgs, list) or not imgs:
                e.append(cw + "：至少 1 张真实产品图（拿不到图就换产品，不能发布无图卡）"
                         + ("；P 组找不到商品图时可用专利附图，via 写「专利附图」" if isP else ""))
            for j, im in enumerate(imgs or []):
                check_image(im, "%s.images[%d]" % (cw, j), e, True, isP)
            srcs = c.get("sources")
            if not isinstance(srcs, list) or not srcs:
                e.append(cw + "：至少 1 个来源链接 sources")
            for j, s in enumerate(srcs or []):
                if not is_text(s.get("name")): e.append("%s.sources[%d]：缺 name" % (cw, j))
                check_url(s.get("url"), "%s.sources[%d]" % (cw, j), e)
            for k in ("highlight", "why", "judgement", "risk", "note"):
                check_links_in_text(c.get(k), cw + "." + k, e)
            br = c.get("brand")
            if not isinstance(br, dict) or not is_text(br.get("intro")) or not is_text(br.get("lines")):
                e.append(cw + "：缺 brand.intro（品牌简介）或 brand.lines（品牌在卖的产品）")
            elif br.get("url"):
                check_url(br.get("url"), cw + ".brand.url", e)
            check_links_in_text(h.get("text"), cw + ".heat", e)
    for i, t in enumerate(d.get("design_trends") or []):
        w = "design_trends[%d]" % i
        if not is_text(t.get("title")): e.append(w + "：缺 title")
        for j, im in enumerate(t.get("images") or []):
            check_image(im, "%s.images[%d]" % (w, j), e, True)
    for i, f in enumerate(d.get("follow_up") or []):
        if not is_text(f.get("text")): e.append("follow_up[%d]：缺 text" % i)
    s = d.get("sources")
    if not isinstance(s, dict) or not s.get("distribution"):
        e.append("sources.distribution（本期来源分布）必填")
    else:
        for i, r in enumerate(s.get("distribution") or []):
            w = "sources.distribution[%d]" % i
            if not isinstance(r, dict) or not is_text(r.get("label")):
                e.append(w + "：缺 label（来源类别，如「A 电商热卖」）")
            if not isinstance(r, dict) or not isinstance(r.get("count"), int):
                e.append(w + "：缺 count（条数，整数，不要写进 text）")
    return e


def process_image(src, out_dir, done):
    """缩放到宽 ≤600、JPEG q75；同一源文件只处理一次。返回相对站点的文件名。"""
    from PIL import Image
    raw = open(src, "rb").read()
    h = hashlib.sha256(raw).hexdigest()[:12]
    if h in done:
        return done[h]
    name = h + ".jpg"
    dst = os.path.join(out_dir, name)
    im = Image.open(io.BytesIO(raw))
    if im.format == "JPEG" and im.width <= MAX_W + 40 and len(raw) < 250_000:
        shutil.copyfile(src, dst)  # 已经是合适的 JPEG，原样保留
    else:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if im.width > MAX_W:
            im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
        im.save(dst, "JPEG", quality=75, optimize=True)
    done[h] = "img/" + name
    return done[h]


def inline_of(path):
    """给页面用的内嵌备份图（宽 ≤480、JPEG q62、base64）。文件加载失败时页面直接显示它。"""
    import base64
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im.thumbnail((480, 1440))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=62, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def place_images(lst, out_dir, done):
    out = []
    for im in lst or []:
        im = dict(im)
        src = im.pop("src", None)
        if not im.get("missing") and src:
            im["file"] = process_image(src, out_dir, done)
            im["inline"] = inline_of(os.path.join(os.path.dirname(out_dir), im["file"]))
        out.append(im)
    return out


def load_index(site):
    p = os.path.join(site, "issues.json")
    if os.path.isfile(p):
        return json.load(open(p, encoding="utf-8"))
    return {"title": "欧美产品日报", "issues": [], "archives": []}


def list_all(site):
    files = []
    for root, _, names in os.walk(site):
        for n in sorted(names):
            p = os.path.join(root, n)
            files.append({"as": os.path.relpath(p, site).replace(os.sep, "/"), "path": os.path.abspath(p)})
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--draft")
    ap.add_argument("--list-all", action="store_true")
    ap.add_argument("--legacy", action="store_true", help="仅用于搬运往期：允许缺 category/price/why")
    a = ap.parse_args()
    if a.list_all:
        print(json.dumps(list_all(a.site), ensure_ascii=False, indent=1)); return
    d = json.load(open(a.draft, encoding="utf-8"))
    errors = validate(d, a.legacy)
    if errors:
        fail(errors)
    for n in score_notes(d):
        print("提醒（不影响发布）：" + n, file=sys.stderr)
    date = d["date"]
    issue_dir = os.path.join(a.site, "issues", date)
    img_dir = os.path.join(issue_dir, "img")
    if os.path.isdir(img_dir):
        shutil.rmtree(img_dir)
    os.makedirs(img_dir, exist_ok=True)
    done = {}
    for g in d["groups"]:
        for c in g.get("cards") or []:
            c["images"] = place_images(c.get("images"), img_dir, done)
    for t in d.get("design_trends") or []:
        t["images"] = place_images(t.get("images"), img_dir, done)
    # 发布前闸门：每张卡都必须有能显示的图（文件 + 内嵌备份）
    gate = []
    for g in d["groups"]:
        for c in g.get("cards") or []:
            ok = [i for i in c["images"] if i.get("file") and i.get("inline")
                  and os.path.isfile(os.path.join(issue_dir, i["file"]))]
            if not ok:
                gate.append("%s 组「%s」没有可显示的图" % (g["key"], c.get("name")))
    if gate:
        fail(gate)
    json.dump(d, open(os.path.join(issue_dir, "data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    idx = load_index(a.site)
    cards = [c for g in d["groups"] for c in (g.get("cards") or [])]
    thumb = next((c["images"][0]["file"] for c in cards if c["images"] and c["images"][0].get("file")), None)
    entry = {"date": date, "headline": d.get("headline") or "",
             "labels": [h["label"] for h in d["highlights"]], "products": len(cards),
             "thumb": ("issues/%s/%s" % (date, thumb)) if thumb else None}
    idx["issues"] = [i for i in idx.get("issues", []) if i.get("date") != date] + [entry]
    idx["issues"].sort(key=lambda i: i["date"], reverse=True)
    json.dump(idx, open(os.path.join(a.site, "issues.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    files = [{"as": "issues.json", "path": os.path.abspath(os.path.join(a.site, "issues.json"))},
             {"as": "issues/%s/data.json" % date, "path": os.path.abspath(os.path.join(issue_dir, "data.json"))}]
    for n in sorted(os.listdir(img_dir)):
        files.append({"as": "issues/%s/img/%s" % (date, n), "path": os.path.abspath(os.path.join(img_dir, n))})
    total = sum(os.path.getsize(f["path"]) for f in files)
    print("OK：%s 共 %d 个产品、%d 张图，%.1f MB。发布清单：" % (date, len(cards), len(done), total / 1e6), file=sys.stderr)
    print(json.dumps(files, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
