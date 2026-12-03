# -*- coding: utf-8 -*-
"""读取修订清单 Excel，输出每个单元格的颜色标注。

用法：
    python tools/read_xlsx.py "内容【20261203】/工学部研究生事务网站_待填写清单_修订.xlsx"
"""
import io
import os
import sys

import openpyxl

ARGB = {
    "00000000": "无色",
    "FFFFFFFF": "白",
    "FF00B050": "绿",
    "FFFFFF00": "黄",
    "FF7030A0": "紫",
    "FFBFBFBF": "灰",
    "FFFFC000": "橙",
    "FF00B0F0": "蓝青",
    "FFFF0000": "红",
    "FF00FF00": "纯绿",
    "FFFFFF33": "浅黄",
    "FFCCFFFF": "浅青",
    "FF99CCFF": "浅蓝",
}


def color_name(cell):
    f = cell.fill
    if f is None or f.patternType is None:
        return "无色"
    fg = f.fgColor
    rgb = getattr(fg, "rgb", None)
    if isinstance(rgb, str) and len(rgb) == 8:
        key = rgb.upper()
        if key in ARGB:
            return ARGB[key]
        # 非标准色但有明确 rgb 就报告出来
        if key != "00000000":
            return "rgb:" + key
    theme = getattr(fg, "theme", None)
    if theme is not None:
        return "theme:%s" % theme
    indexed = getattr(fg, "indexed", None)
    if indexed is not None:
        return "indexed:%s" % indexed
    return "无色"


def main():
    path = sys.argv[1]
    wb = openpyxl.load_workbook(path, data_only=False)

    # Windows 控制台默认不是 UTF-8，强制一下，不然中文全是乱码
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("工作表：%s" % " | ".join(wb.sheetnames))
    print("=" * 100)

    for ws in wb.worksheets:
        print("\n### 工作表：%s （%d 行 × %d 列）" % (ws.title, ws.max_row, ws.max_column))
        print("-" * 100)

        for row in ws.iter_rows():
            cells = []
            for c in row:
                if c.value is None:
                    continue
                cells.append((c.coordinate, c.value, color_name(c)))
            if not cells:
                continue
            # 颜色分布
            colors = {}
            for _co, _v, col in cells:
                colors[col] = colors.get(col, 0) + 1
            color_summary = " ".join("%s×%d" % (k, v) for k, v in colors.items())
            print("[%s]  %s" % (color_summary, " | ".join(
                "%s=%s" % (co, str(v).replace("\n", "\\n")[:120]) for co, v, _c in cells)))
            for co, v, col in cells:
                if col not in ("白", "无色"):
                    print("      ^ %s [%s] %s" % (co, col, str(v).replace("\n", "\\n")[:200]))


if __name__ == "__main__":
    main()
