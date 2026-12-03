# -*- coding: utf-8 -*-
"""导出 Excel 待填写清单为 JSON，方便程序处理。

用法：
    python tools/xlsx_export.py "内容【20261203】/xxx.xlsx" > tasks.json
"""
import io
import json
import os
import sys

import openpyxl

DONE = {"FF92D050", "FF00B050", "FF00FF00"}
UNSURE = {"FFFFFF00", "FF7030A0", "FFFF00FF"}
TODO = {"FFFFFFFF"}
BLOCKED = {"FFBFBFBF", "FF808080", "FFD9D9D9"}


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


def row_color(ws, r):
    for col in range(1, ws.max_column + 1):
        cell = ws.cell(row=r, column=col)
        f = cell.fill
        if f is None or f.patternType is None:
            continue
        c = classify(getattr(f.fgColor, "rgb", None))
        if c:
            return c
    return None


def main():
    path = sys.argv[1]
    wb = openpyxl.load_workbook(path, data_only=False)

    out = {"sheets": {}, "tasks": [], "issues": []}

    # 输出文件：直接写，不用 shell 重定向 ——
    # PowerShell 的 > 会把内容转成 UTF-16，中文 JSON 读回来会炸。
    out_path = sys.argv[2] if len(sys.argv) > 2 else None

    for ws in wb.worksheets:
        rows = []
        for r in range(1, ws.max_row + 1):
            vals = [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
            rows.append(vals)
        out["sheets"][ws.title] = rows

    ws = wb["待填写清单"]
    for r in range(2, ws.max_row + 1):
        no = ws.cell(row=r, column=1).value
        if no is None:
            continue
        out["tasks"].append({
            "no": no,
            "color": row_color(ws, r) or "white",
            "module": ws.cell(row=r, column=2).value or "",
            "page": ws.cell(row=r, column=3).value or "",
            "ctx": ws.cell(row=r, column=4).value or "",
            "req": ws.cell(row=r, column=5).value or "",
            "desc": ws.cell(row=r, column=6).value or "",
            "sug": ws.cell(row=r, column=7).value or "",
        })

    if "异常页面清单" in wb.sheetnames:
        ws2 = wb["异常页面清单"]
        for r in range(2, ws2.max_row + 1):
            no = ws2.cell(row=r, column=1).value
            if no is None:
                continue
            out["issues"].append({
                "no": no,
                "color": row_color(ws2, r) or "white",
                "module": ws2.cell(row=r, column=2).value or "",
                "page": ws2.cell(row=r, column=3).value or "",
                "problem": ws2.cell(row=r, column=4).value or "",
                "req": ws2.cell(row=r, column=5).value or "",
            })

    text = json.dumps(out, ensure_ascii=False, indent=1)
    if out_path:
        with io.open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        print("已写入 %s（%d 任务）" % (out_path, len(out["tasks"])))
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
