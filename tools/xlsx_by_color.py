# -*- coding: utf-8 -*-
"""按颜色分类打印 Excel 任务，便于逐条处理。

用法：
    python tools/xlsx_by_color.py tasks.json green
"""
import json
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    want = sys.argv[2] if len(sys.argv) > 2 else "green"

    lines = []

    def p(s=""):
        lines.append(s)

    tasks = [t for t in data["tasks"] if t["color"] == want]
    if not tasks:
        p("没有 %s 的任务" % want)
    else:
        cur_page = None
        for t in tasks:
            if t["page"] != cur_page:
                cur_page = t["page"]
                p("")
                p("=" * 90)
                p("### %s" % cur_page)
                p("=" * 90)
            p("")
            p("#%s [%s]" % (t["no"], t["ctx"]))
            if t["req"]:
                p("  【要求】%s" % t["req"])
            if t["desc"]:
                p("  【缺什么】%s" % t["desc"])
            if t["sug"]:
                p("  【建议】%s" % t["sug"])

    text = "\n".join(lines)
    # 直接写文件，避免 PowerShell 重定向改成 UTF-16
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            f.write(text)
        print("已写入 %s（%d 行）" % (sys.argv[3], len(lines)))
    else:
        print(text)


if __name__ == "__main__":
    main()
