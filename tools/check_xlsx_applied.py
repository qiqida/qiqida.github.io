# -*- coding: utf-8 -*-
"""
check_xlsx_applied.py —— 对照 Excel 清单，检查每条待办在内容里的现状。

对每个条目：
  · 找到对应页面（按 zone-anchor 匹配）
  · 在该页里找「缺什么」里提到的关键短语
  · 报告：已解决 / 仍有占位 / 未提及

用法：
    python tools/check_xlsx_applied.py tasks.json green
"""
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CONTENT = os.path.join(ROOT, "网站改版2", "内容")

FM = re.compile(r"^---\r?\n(.*?)\r?\n---", re.S)
PH = re.compile(r"【\s*】")


def scan(base):
    out = {}
    for dp, dn, fns in os.walk(base):
        dn[:] = [d for d in dn if d not in ("_备份", "附件")]
        for fn in fns:
            if not fn.endswith(".md"):
                continue
            full = os.path.join(dp, fn)
            m = FM.match(io.open(full, encoding="utf-8").read())
            fm = {}
            if m:
                for ln in m.group(1).splitlines():
                    if ":" in ln:
                        k, v = ln.split(":", 1)
                        fm[k.strip()] = v.strip()
            url = "pages/%s-%s.html" % (fm.get("zone"), fm.get("anchor"))
            out[url] = (full, fm, io.open(full, encoding="utf-8").read())
    return out


def keyphrase(desc):
    """从「缺什么」描述里抽出可用于搜索的关键短语（书名号/引号里的部分优先）"""
    m = re.findall(r"[「『\"]([^」』\"]{3,40})[」』\"]", desc or "")
    if m:
        return m[0]
    # 否则取「」XX」仍是【待填写】里的 XX
    m = re.findall(r"[「『\"]([^」』\"]{2,40})[」』\"]\s*仍?是?\s*【", desc or "")
    if m:
        return m[0]
    return None


def main():
    tasks = json.load(io.open(sys.argv[1], encoding="utf-8"))
    want = sys.argv[2] if len(sys.argv) > 2 else "green"
    pages = scan(CONTENT)

    sel = [t for t in tasks["tasks"] if t["color"] == want]
    if not sel:
        print("没有 %s 条目" % want)
        return

    stats = {"solved": 0, "still": 0, "unknown": 0}
    cur = None
    for t in sel:
        url = "pages/%s-%s.html" % (
            _anchor_from_page(t["page"]), _anchor_from_page(t["page"]))
        # 从页面字段里拿 URL
        m = re.search(r"https://qiqida\.github\.io/(pages/[\w\-]+\.html)", t["page"] or "")
        if m:
            url = m.group(1)

        if url != cur:
            cur = url
            print("\n" + "=" * 88)
            print("### %s" % (t["page"] or url))
            print("=" * 88)

        if url not in pages:
            print("  #%-4s [页面不存在] %s" % (t["no"], (t["desc"] or "")[:60]))
            stats["unknown"] += 1
            continue

        _full, _fm, body = pages[url]
        phrase = keyphrase(t["desc"])

        if phrase:
            hit = phrase in body
            # 命中且附近没有占位符 → 已解决
            idx = body.find(phrase)
            window = body[max(0, idx - 120):idx + len(phrase) + 120]
            if hit and not PH.search(window):
                status = "已解决"
                stats["solved"] += 1
            elif hit:
                status = "附近仍有占位"
                stats["still"] += 1
            else:
                status = "该短语已删/改名"
                stats["unknown"] += 1
        else:
            # 没有可搜的短语，就看这一页还有没有占位符
            n_ph = len(PH.findall(body))
            status = "本页剩 %d 处占位" % n_ph
            stats["unknown"] += 1

        req = (t["req"] or "").strip()
        req_s = ("  ← 要求：%s" % req[:50]) if req else ""
        print("  #%-4s %-14s %s%s" % (t["no"], status, (t["desc"] or "")[:52], req_s))

    print("\n" + "=" * 88)
    print("已解决 %d / 仍有占位 %d / 无法判定 %d （共 %d）"
          % (stats["solved"], stats["still"], stats["unknown"], len(sel)))


def _anchor_from_page(s):
    return ""


if __name__ == "__main__":
    main()
