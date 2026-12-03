# -*- coding: utf-8 -*-
"""按颜色分组读取修订清单 Excel，输出可执行的修改任务。

颜色含义（按用户说明）：
  绿 = 已修改完成（E 列有确定内容）
  黄/紫 = 存疑
  白 = 需要进一步确定
  灰 = 现在搞不了，需继续确认

用法：
    python tools/xlsx_tasks.py "内容【20261203】/xxx.xlsx"
"""
import io
import os
import re
import sys

import openpyxl

# 颜色归类
DONE = {"FF92D050", "FF00B050", "FF00FF00"}      # 绿
UNSURE = {"FFFFFF00", "FF7030A0", "FFFF00FF"}      # 黄、紫
TODO = {"FFFFFFFF"}                                # 白
BLOCKED = {"FFBFBFBF", "FF808080", "FFD9D9D9"}      # 灰

NAME_MAP = {
    "FF1D1D1F": "表头深灰",
    "FFF2F2F7": "合计浅灰",
}


def classify(rgb):
    if not isinstance(rgb, str):
        return None
    k = rgb.upper()
    if k in DONE:
        return "green"
    if k in UNSURE:
        return "unsure"
    if k in TODO:
        return "white"
    if k in BLOCKED:
        return "grey"
    return None


def row_color(ws, row_idx):
    """取一行的代表颜色（优先看 A 列，其次 B、C……）"""
    for col in range(1, ws.max_column + 1):
        cell = ws.cell(row=row_idx, column=col)
        f = cell.fill
        if f is None or f.patternType is None:
            continue
        rgb = getattr(f.fgColor, "rgb", None)
        c = classify(rgb)
        if c:
            return c
    return None


def main():
    path = sys.argv[1]
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    wb = openpyxl.load_workbook(path, data_only=False)
    ws = wb["待填写清单"]

    groups = {"green": [], "unsure": [], "white": [], "grey": []}

    for r in range(2, ws.max_row + 1):
        a = ws.cell(row=r, column=1).value
        if a is None:
            continue
        c = row_color(ws, r)
        if c is None:
            c = "white"
        row = {
            "no": a,
            "module": ws.cell(row=r, column=2).value or "",
            "page": ws.cell(row=r, column=3).value or "",
            "ctx": ws.cell(row=r, column=4).value or "",
            "req": ws.cell(row=r, column=5).value or "",
            "desc": ws.cell(row=r, column=6).value or "",
            "sug": ws.cell(row=r, column=7).value or "",
            "row": r,
        }
        groups[c].append(row)

    print("=== 颜色分布 ===")
    for k, label in [("green", "绿=已完成"), ("unsure", "黄/紫=存疑"),
                     ("white", "白=待确定"), ("grey", "灰=暂时搞不了")]:
        print("%-22s %d 条" % (label, len(groups[k])))

    # 按页面聚合绿色条目
    print("\n=== 绿色（已完成）条目按页面聚合 ===")
    pages = {}
    for it in groups["green"]:
        pages.setdefault(it["page"], []).append(it)
    for page, items in pages.items():
        print("\n--- %s （%d 条）" % (page, len(items)))
        for it in items:
            print("  #%s [%s] %s" % (it["no"], it["ctx"], it["req"]))
            if it["desc"]:
                print("       缺什么: %s" % str(it["desc"])[:100])

    for key, label in [("unsure", "黄/紫 存疑"), ("grey", "灰 搞不了"), ("white", "白 待确定")]:
        print("\n\n=== %s ===" % label)
        by_page = {}
        for it in groups[key]:
            by_page.setdefault(it["page"], []).append(it)
        for page, items in by_page.items():
            print("--- %s （%d 条）" % (page, len(items)))
            for it in items:
                extra = it["req"] if it["req"] else ""
                print("  #%s [%s] %s" % (it["no"], it["ctx"], str(extra)[:80]))


if __name__ == "__main__":
    main()
