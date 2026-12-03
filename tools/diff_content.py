# -*- coding: utf-8 -*-
"""对比「内容【20261203】」和网站现有 内容/ 的 md 差异。

输出：
  · 只在一边存在的文件
  · 内容有差异的文件（按差异行数排序）
  · 占位符数量变化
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

SKIP_DIRS = {"_备份", "附件"}
PH = re.compile(r"【\s*】")


def read(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def collect_md(base):
    """返回 {相对路径: 绝对路径}，跳过 _备份 和 附件"""
    out = {}
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, base).replace("\\", "/")
            out[rel] = full
    return out


def ph_count(text):
    return len(PH.findall(text))


def main():
    new_md = collect_md(NEW)
    old_md = collect_md(OLD)

    only_new = sorted(set(new_md) - set(old_md))
    only_old = sorted(set(old_md) - set(new_md))
    common = sorted(set(new_md) & set(old_md))

    print("新文件夹 md：%d 个" % len(new_md))
    print("网站现有 md：%d 个" % len(old_md))
    print()

    if only_new:
        print("=== 只在新文件夹有（网站缺）===")
        for p in only_new:
            print("  + %s" % p)
        print()

    if only_old:
        print("=== 只在网站有（新文件夹删了）===")
        for p in only_old:
            print("  - %s" % p)
        print()

    print("=== 内容有差异的（差异行数降序）===")
    diffs = []
    for rel in common:
        a = read(old_md[rel])
        b = read(new_md[rel])
        if a == b:
            continue
        al, bl = a.splitlines(), b.splitlines()
        # 粗略统计差异行数
        import difflib
        sm = difflib.SequenceMatcher(None, al, bl)
        changed = sum(
            max(i2 - i1, j2 - j1)
            for tag, i1, i2, j1, j2 in sm.get_opcodes()
            if tag != "equal"
        )
        diffs.append((changed, rel, ph_count(a), ph_count(b)))

    diffs.sort(reverse=True)
    print("%-52s %6s %8s %8s" % ("文件", "差异行", "原占位", "新占位"))
    for changed, rel, pa, pb in diffs:
        mark = "  <-- 占位减少" if pb < pa else ("  <-- 占位增加" if pb > pa else "")
        print("%-52s %6d %8d %8d%s" % (rel, changed, pa, pb, mark))

    print()
    print("有差异的文件：%d / %d" % (len(diffs), len(common)))


if __name__ == "__main__":
    main()
