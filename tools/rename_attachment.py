# -*- coding: utf-8 -*-
"""
rename_attachment.py —— 把下载时留下的数字文件名改成中文全称

审核清单 A8：「文件名不规范」
    页面挂的文件仍是下载时的数字名 1781749528833903.docx

为什么要保留旧名副本
--------------------
这个文件已经部署到线上了，改名会让别人手里的旧链接失效。
所以做法是：**新增中文名副本，正文指向中文名，旧文件留着**。
旧文件进「归档」目录，不再出现在页面里。

用法：
    python tools/rename_attachment.py            # 预览
    python tools/rename_attachment.py --apply    # 执行
"""
import io
import os
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CONTENT = os.path.join(ROOT, "网站改版2", "内容")
ATT = os.path.join(CONTENT, "08_文件专区", "附件")

# 数字名 -> (中文全称, 该文件是什么)
RENAMES = {
    "1781749528833903.docx": (
        "2026级硕士研究生组织关系转接事宜通知.docx",
        "2026 级新生党员党组织关系转接 + 新生团员团组织关系转接的通知",
    ),
}


def main():
    apply = "--apply" in sys.argv
    print("=" * 70)
    print("附件改名（%s）" % ("执行" if apply else "预览"))
    print("=" * 70)

    # 1) 复制成中文名
    for old_name, (new_name, what) in RENAMES.items():
        src = os.path.join(ATT, "05_说明与截图归档", old_name)
        dst = os.path.join(ATT, "05_说明与截图归档", new_name)
        if not os.path.exists(src):
            print("  跳过：源文件不存在 %s" % old_name)
            continue
        print("  %s" % old_name)
        print("    -> %s" % new_name)
        print("       （%s）" % what)
        if apply and not os.path.exists(dst):
            shutil.copy2(src, dst)
            print("       已复制")

    # 2) 更新引用
    print("\n更新 md 里的引用")
    n_ref = 0
    for dirpath, dirnames, filenames in os.walk(CONTENT):
        dirnames[:] = [d for d in dirnames if d not in ("_备份",)]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            path = os.path.join(dirpath, fn)
            text = io.open(path, "r", encoding="utf-8").read()
            orig = text
            for old_name, (new_name, _w) in RENAMES.items():
                # [xxx](<1781749528833903.docx>) 和 [xxx](1781749528833903.docx)
                text = text.replace(old_name, new_name)
                # 显示名也一起换
                text = text.replace(
                    "1781749528833903.docx（新生党团转接附件）",
                    "2026级硕士研究生组织关系转接事宜通知.docx")
            if text != orig:
                rel = os.path.relpath(path, ROOT).replace("\\", "/")
                print("  %s" % rel)
                n_ref += 1
                if apply:
                    io.open(path, "w", encoding="utf-8", newline="\n").write(text)

    print("\n共更新 %d 个 md 文件%s"
          % (n_ref, "（已写入）" if apply else "（预览，加 --apply 执行）"))


if __name__ == "__main__":
    main()
