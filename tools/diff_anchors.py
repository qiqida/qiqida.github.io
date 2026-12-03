# -*- coding: utf-8 -*-
"""按 anchor 对比新旧内容目录，确认 URL 层面的变化。

anchor 决定 URL（pages/<anchor>.html），所以：
  · anchor 不变 → URL 不变 → 只需要替换文件内容
  · anchor 变了 → URL 变了 → 需要处理旧链接/重定向
"""
import io
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.path.join(ROOT, "内容【20261203】")
OLD = os.path.join(ROOT, "网站改版2", "内容")

SKIP = {"_备份", "附件"}


def front_matter(path):
    with io.open(path, "r", encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    d = {}
    if m:
        for ln in m.group(1).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                d[k.strip()] = v.strip()
    return d


def scan(base):
    out = {}
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, base).replace("\\", "/")
            out[rel] = front_matter(full)
    return out


def main():
    new = scan(NEW)
    old = scan(OLD)

    by_anchor_new = {v.get("anchor"): (k, v) for k, v in new.items() if v.get("anchor")}
    by_anchor_old = {v.get("anchor"): (k, v) for k, v in old.items() if v.get("anchor")}

    print("=== URL（anchor）层面的变化 ===")
    changed = []
    for a in sorted(set(by_anchor_new) | set(by_anchor_old)):
        in_new = a in by_anchor_new
        in_old = a in by_anchor_old
        if in_new and in_old:
            if by_anchor_new[a][0] != by_anchor_old[a][0]:
                print("  改名  %-16s %s  ->  %s" % (
                    a, by_anchor_old[a][0], by_anchor_new[a][0]))
                changed.append(a)
        elif in_new:
            print("  新增  %-16s %s" % (a, by_anchor_new[a][0]))
        else:
            print("  删除  %-16s %s" % (a, by_anchor_old[a][0]))

    print()
    print("=== title 变化（URL 不变但标题变了）===")
    for a in sorted(set(by_anchor_new) & set(by_anchor_old)):
        t_old = by_anchor_old[a][1].get("title")
        t_new = by_anchor_new[a][1].get("title")
        if t_old != t_new:
            print("  %-16s %s  ->  %s" % (a, t_old, t_new))

    print()
    print("=== order 变化 ===")
    for a in sorted(set(by_anchor_new) & set(by_anchor_old)):
        o_old = by_anchor_old[a][1].get("order")
        o_new = by_anchor_new[a][1].get("order")
        if o_old != o_new:
            print("  %-16s %s -> %s  (%s)" % (
                a, o_old, o_new, by_anchor_new[a][0]))


if __name__ == "__main__":
    main()
