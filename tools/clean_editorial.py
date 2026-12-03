# -*- coding: utf-8 -*-
"""
clean_editorial.py —— 清理正文里外露的「编辑说明」

要解决什么
----------
审核清单 A6：「编辑说明外露」。

有些页面页首写着：

    > 本页按学院现行做法整理；线上网站若与本页不一致，以本页为准。`【　】` 为待填写项。

`【　】` 是**写给编辑的话**（「这地方还没填」），学生看到只会困惑：
「所以这个到底在哪里办？」

同样要清理的还有：
  · 「本页为占位骨架，流程细节待补充」
  · 「办理流程（待填写）」这种标题
  · 「线上请假的内容先留空：……」
  · 「具体内容待填写」这类句子

处理原则
--------
**只删编辑说明，不删内容。**
「`【　】` 为待填写项」整句删掉，但同一行里其它有用的内容保留。
「办理流程（待填写）」→ 「办理流程」（标题还是要留的，只是去掉「待填写」三个字）

用法：
    python tools/clean_editorial.py            # 预览
    python tools/clean_editorial.py --apply    # 执行
"""
import io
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

SKIP_DIRS = {"_备份", "附件", "00_网站说明", "01_首页", "11_全局功能与维护"}

# 整句删掉：整行就是这些内容，没有别的信息
DROP_LINE = [
    # 「xxx：线上请假的系统 / 入口……：【　】」这种，正文里是空占位，
    # 但「需要你填写」区块里的条目保留 —— 那个区块本身就是给编辑看的清单
    re.compile(r"^>\s*线上请假的内容先留空.*$"),
    re.compile(r"^>\s*本页为占位骨架.*$"),
    re.compile(r"^>\s*`?【\s*】`?\s*为待填写项.*$"),
    re.compile(r"^`?【\s*】`?\s*为待填写项.*$"),
]

# 行内替换：把编辑说明从句子里摘掉，保留其余内容
INLINE = [
    # 「……以本页为准。`【　】` 为待填写项，填完删掉括号即可上线。」
    # → 「……以本页为准。」
    re.compile(r"\s*`?【\s*】`?\s*为待填写项[，,]?\s*填完(?:把)?(?:括号)?(?:删掉|删除)(?:即可)?(?:上线)?[。.]?"),
    re.compile(r"\s*`?【\s*】`?\s*为待填写项[。.]?"),
    # 「（本站用 `【　】` 留空，去官网核对）」这类括号说明
    re.compile(r"\s*（?本站用\s*`?【\s*】`?\s*留空[^）]*）?"),
]

# 标题：去掉「（待填写）」这类后缀，但标题本身要留
HEADING = [
    (re.compile(r"^(#{1,6}\s+.*?)\s*[（(]\s*待填写\s*[）)]\s*$"), r"\1"),
    (re.compile(r"^(#{1,6}\s+.*?)\s*[（(]\s*内容待补充\s*[）)]\s*$"), r"\1"),
    (re.compile(r"^(#{1,6}\s+.*?)\s*[（(]\s*待补充\s*[）)]\s*$"), r"\1"),
]


def clean(text):
    """返回 (清理后的文本, 改动条数)"""
    lines = text.splitlines()
    out = []
    changes = 0

    for ln in lines:
        orig = ln

        # 1) 整行删
        if any(p.search(ln) for p in DROP_LINE):
            changes += 1
            continue

        # 2) 行内摘掉编辑说明
        for p in INLINE:
            ln = p.sub("", ln)

        # 3) 标题去掉「（待填写）」
        for pat, repl in HEADING:
            ln = pat.sub(repl, ln)

        # 4) 收拾空行：连续多个空行压成一个
        if ln != orig:
            changes += 1
        out.append(ln)

    # 压缩连续空行
    final = []
    blank = 0
    for ln in out:
        if ln.strip() == "":
            blank += 1
            if blank > 1:
                continue
        else:
            blank = 0
        final.append(ln)

    return "\n".join(final), changes


def main():
    apply = "--apply" in sys.argv

    print("=" * 70)
    print("清理编辑说明（%s）" % ("执行" if apply else "预览"))
    print("=" * 70)

    total = 0
    for dirpath, dirnames, filenames in os.walk(CONTENT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in sorted(filenames):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(dirpath, fn)
            with io.open(path, "r", encoding="utf-8") as f:
                text = f.read()

            new_text, n = clean(text)
            if n == 0:
                continue
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            total += n
            print("  %-56s %d 处" % (rel, n))

            if apply:
                with io.open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(new_text)

    print("\n合计 %d 处%s" % (total, "（已写入）" if apply else "（预览，加 --apply 执行）"))


if __name__ == "__main__":
    main()
