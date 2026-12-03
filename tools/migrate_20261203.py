# -*- coding: utf-8 -*-
"""
migrate_20261203.py —— 把「内容【20261203】」合并进网站内容目录

为什么要这个脚本
----------------
用户交来一份新版内容包（`内容【20261203】/`），里面有：
  1. 已经填好的 md（占位符从 230 降到 60 左右）
  2. 一个带颜色标注的 Excel，绿色 = 已完成，黄色/紫 = 存疑，白 = 待确定，灰 = 搞不了

新版和网站现有内容的关系：
  · anchor（URL）**全部没变** —— 不会产生死链
  · 文件名变了（拆分/合并/改名）—— 要按 anchor 匹配，不能按文件名
  · 附件链接写法变了：新版用 `../08_文件专区/附件/...` 相对路径，
    网站用的是**纯文件名**（构建时按文件名在 files/ 里自动匹配）
    → 必须转换，否则生成的 HTML 里全是死链

这个脚本做四件事：
  1. 按 anchor 把新版 md 写到网站内容目录（文件名沿用新版的）
  2. 删掉网站里新版已不存在、且 anchor 也没被复用的文件
  3. 转换附件链接：`../08_文件专区/附件/<类>/<文件名>` → `<文件名>`
  4. 同步附件实体文件（新版附件目录里的文件）

用法：
    python tools/migrate_20261203.py            # 预览（不改任何文件）
    python tools/migrate_20261203.py --apply    # 实际执行
"""
import io
import os
import re
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NEW = os.path.join(ROOT, "内容【20261203】")
OLD = os.path.join(ROOT, "网站改版2", "内容")

SKIP_DIRS = {"_备份", "附件"}

# 附件链接：新版写法 → 网站写法（纯文件名）
#
# 新版有两种写法，都要转：
#   a) 正文页：](../08_文件专区/附件/02_申请表与审批表/退宿申请表（2020年起） 交后勤处.pdf)
#   b) 文件专区索引页：](<附件/02_申请表与审批表/校外社会实践审批表 电院.doc>)
#
# 网站统一用**纯文件名**，构建时 md2html.py 按文件名在 files/ 里自动匹配，
# 找不到会在构建日志里报警告。带路径的写法不会被重写，直接变成死链。
ATT_LINK = re.compile(
    r"(<|\()(?:\.\./08_文件专区/)?附件/[^/>]+/([^<>()]+)(>|\))"
)

# front-matter
FM = re.compile(r"^---\r?\n(.*?)\r?\n---", re.S)


def read(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def front_matter(text):
    m = FM.match(text)
    d = {}
    if m:
        for ln in m.group(1).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                d[k.strip()] = v.strip()
    return d


def scan(base):
    """{(zone, anchor): (relpath, abspath, fm)}

    注意：必须用 **(zone, anchor)** 做键，不能只用 anchor。

    因为站点里有 4 组 anchor 重名（不同专区用了同一个词）：
        leave     → 03_在校学习专区/01_请假与考勤
                    08_文件专区/01_请假条与报备单
        course    → 02_新生专区/04_培养方案与选课
                    03_在校学习专区/02_选课与退课
        archive   → 07_实习就业与毕业专区/06_毕业材料与档案
                    08_文件专区/05_附件与截图归档
        contact   → 09_问题专区/04_找谁问与反馈
                    10_关于与联系/02_咨询方式与办公时间

    实际 URL 是 pages/<zone>-<anchor>.html（见 build.py），
    所以这两位合起来才是页面的唯一标识。
    """
    out = {}
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, base).replace("\\", "/")
            fm = front_matter(read(full))
            anchor = fm.get("anchor")
            zone = fm.get("zone")
            if anchor and zone:
                key = (zone, anchor)
                if key in out:
                    print("  !! 警告：%s 与 %s 的 zone+anchor 相同（%s-%s）"
                          % (out[key][0], rel, zone, anchor))
                out[key] = (rel, full, fm)
    return out


def convert_links(text):
    """把新版附件相对路径转成纯文件名"""
    def repl(m):
        open_ch, filename, close_ch = m.group(1), m.group(2), m.group(3)
        # 保持原来的尖括号包裹（文件名里有空格和中文括号，需要 < >）
        return "%s%s%s" % (open_ch, filename, close_ch)
    return ATT_LINK.sub(repl, text)


def main():
    apply = "--apply" in sys.argv

    new = scan(NEW)
    old = scan(OLD)

    print("=" * 78)
    print("迁移预览（%s）" % ("实际执行" if apply else "只预览，加 --apply 才改文件"))
    print("=" * 78)

    # ---- 1. 按 anchor 决定新文件名 ----
    # 新版文件名更合理（拆分后名字更准），所以用新版的文件名。
    # 旧文件要先删掉，否则同一 anchor 会留两份。
    renamed = []
    written = []
    deleted = []

    # 旧文件按 anchor 索引
    old_by_anchor = old
    new_by_anchor = new

    # 先算「哪些旧文件要删」
    for anchor, (rel, full, fm) in old_by_anchor.items():
        if anchor not in new_by_anchor:
            deleted.append((rel, full, fm.get("title")))
        else:
            new_rel = new_by_anchor[anchor][0]
            if new_rel != rel:
                renamed.append((rel, new_rel))

    print("\n【1】文件名变化（按 anchor 匹配，URL 不变）")
    for o, n in renamed:
        print("   %s  ->  %s" % (o, n))

    print("\n【2】删除旧文件（新版已无对应 anchor）")
    for rel, _full, title in deleted:
        print("   %s" % rel)
    if not deleted:
        print("   （无）")

    # ---- 3. 附件链接转换统计 ----
    print("\n【3】附件链接转换")
    total_links = 0
    for anchor, (rel, full, fm) in new_by_anchor.items():
        text = read(full)
        n = len(ATT_LINK.findall(text))
        if n:
            total_links += n
            print("   %-46s %d 条" % (rel, n))
    print("   合计 %d 条" % total_links)

    # ---- 4. 附件实体文件差异 ----
    print("\n【4】附件实体文件")
    new_att = os.path.join(NEW, "08_文件专区", "附件")
    old_att = os.path.join(OLD, "08_文件专区", "附件")
    added, removed = [], []
    new_files = set()
    if os.path.isdir(new_att):
        for dp, _dn, fns in os.walk(new_att):
            for fn in fns:
                rel = os.path.relpath(os.path.join(dp, fn), new_att).replace("\\", "/")
                new_files.add(rel)
    old_files = set()
    if os.path.isdir(old_att):
        for dp, _dn, fns in os.walk(old_att):
            for fn in fns:
                rel = os.path.relpath(os.path.join(dp, fn), old_att).replace("\\", "/")
                old_files.add(rel)
    for f in sorted(new_files - old_files):
        added.append(f)
    for f in sorted(old_files - new_files):
        removed.append(f)
    for f in added:
        print("   + %s" % f)
    for f in removed:
        print("   - %s" % f)
    if not added and not removed:
        print("   （无差异）")

    # ---- 5. 占位符变化 ----
    print("\n【5】占位符变化")
    PH = re.compile(r"【\s*】")
    old_n = len(PH.findall("\n".join(read(f) for _r, f, _fm in old.values())))
    new_n = len(PH.findall("\n".join(read(f) for _r, f, _fm in new.values())))
    print("   现有内容 %d 处  ->  新版内容 %d 处" % (old_n, new_n))

    if not apply:
        print("\n（预览结束，未改动任何文件。加 --apply 执行）")
        return

    # ==========================================================
    # 实际执行
    # ==========================================================
    print("\n" + "=" * 78)
    print("开始执行")
    print("=" * 78)

    # 5.1 先删旧文件（按 anchor 匹配到的旧文件全删，改用新文件名）
    print("\n[1] 删除将被替换的旧文件")
    n_del = 0
    for rel, full, _t in deleted:
        os.remove(full)
        n_del += 1
    for o_rel, _n_rel in renamed:
        full = os.path.join(OLD, o_rel.replace("/", os.sep))
        if os.path.exists(full):
            os.remove(full)
            n_del += 1
    print("    删除 %d 个" % n_del)

    # 5.2 写入新版文件
    print("\n[2] 写入新版 md")
    n_write = 0
    for anchor, (rel, full, fm) in new_by_anchor.items():
        text = read(full)
        text = convert_links(text)
        dst = os.path.join(OLD, rel.replace("/", os.sep))
        d = os.path.dirname(dst)
        if not os.path.isdir(d):
            os.makedirs(d)
        write(dst, text)
        n_write += 1
    print("    写入 %d 个" % n_write)

    # 5.3 同步附件
    print("\n[3] 同步附件实体文件")
    if os.path.isdir(new_att):
        # 先删旧附件目录里新版没有的
        if os.path.isdir(old_att):
            for rel in sorted(old_files - new_files):
                p = os.path.join(old_att, rel.replace("/", os.sep))
                if os.path.isfile(p):
                    os.remove(p)
        # 再拷新的
        for rel in sorted(new_files):
            src = os.path.join(new_att, rel.replace("/", os.sep))
            dst = os.path.join(old_att, rel.replace("/", os.sep))
            d = os.path.dirname(dst)
            if not os.path.isdir(d):
                os.makedirs(d)
            shutil.copy2(src, dst)
    print("    完成")

    # 5.4 清掉空目录
    for dp, dn, fn in os.walk(OLD, topdown=False):
        for d in dn:
            p = os.path.join(dp, d)
            try:
                if not os.listdir(p):
                    os.rmdir(p)
            except OSError:
                pass

    print("\n完成。")


if __name__ == "__main__":
    main()
