#!/usr/bin/env python3
"""检查结构库每一条合不合格式，并由它生成给人看的 docs/STRUCTURES.md。改了 data/ 以后跑。
用法：build.py            检查 + 生成；退出码 0=全部合格
      build.py --links    另外逐个试出处网址还能不能打开（慢，要联网）"""
import json, os, re, shutil, subprocess, sys
from common import 根, 库目录, 读库, 序键, 种类词, 推动词表, 类型词表, 景别词, 运镜词, 切法词, 音乐词, 走势词
接法词 = ["新起首帧", "接上一条末帧", "视频续写"]
def 查一条(f, 错):
    try: s = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e: 错.append(f"{f.name}：不是合法 JSON（{e}）"); return
    号 = s.get("编号", "?")
    def 坏(话): 错.append(f"{号} {s.get('名','')}：{话}")
    if 号 != f.stem: 坏(f"编号和文件名 {f.name} 对不上")
    for k in ("名", "一句话"):
        if not s.get(k): 坏(f"缺「{k}」")
    if s.get("种类") not in 种类词: 坏(f"种类只能是 {'、'.join(种类词)}")
    if not s.get("推动") or [x for x in s["推动"] if x not in 推动词表]: 坏(f"推动要从 {'、'.join(推动词表)} 里选一到两个")
    if [x for x in s.get("类型标签") or [] if x not in 类型词表]: 坏(f"类型标签只能用 {'、'.join(类型词表)}")
    if s.get("节奏走势") and s["节奏走势"] not in 走势词: 坏("节奏走势不在词表里")
    for o in (s.get("出处") or []) + (s.get("制作依据") or []):
        if not o.get("标题"): 坏("出处要有标题")
        if o.get("网址") and not str(o["网址"]).startswith(("http://", "https://")): 坏(f"出处的网址要是 http(s) 链接；书名章节写进标题：{str(o['网址'])[:30]}")
        if "核对过" in o and not isinstance(o["核对过"], bool): 坏("出处的「核对过」只能是 true 或 false")
    if s.get("种类") != "骨架": return
    拍 = s.get("节拍") or []; 段 = s.get("适合片长秒")
    if len(拍) < 2: 坏("骨架至少要两拍")
    if not (isinstance(段, list) and len(段) == 2 and all(isinstance(x, (int, float)) for x in 段) and 段[0] <= 段[1]): 坏("骨架要写适合片长秒 [最短, 最长]")
    名 = [b.get("名") for b in 拍]
    if len(set(名)) != len(名) or not all(名): 坏("拍名不能空、不能重")
    for n in s.get("不能删") or []:
        if not any(n in m for m in 名 if m): 坏(f"不能删里的「{n}」不是这个骨架的拍")
    if 拍 and (拍[0].get("制作") or {}).get("音乐") in ("骤停", "收"): 坏("第一拍的音乐不能是骤停或收（前面还没进过音乐）")
    for b in 拍:
        if not b.get("作用"): 坏(f"「{b.get('名')}」缺作用")
        位 = b.get("位置")
        if 位 is not None and not (isinstance(位, list) and len(位) == 2 and 0 <= 位[0] < 位[1] <= 100): 坏(f"「{b.get('名')}」位置要是 [起%, 止%] 或 null")
        制 = b.get("制作") or {}
        for k, 表 in (("运镜", 运镜词), ("进切法", 切法词), ("音乐", 音乐词), ("AI怎么接", 接法词)):
            if k in 制 and 制[k] not in 表: 坏(f"「{b.get('名')}」制作里的{k}不在词表里")
        if [v for v in 制.get("景别") or [] if v not in 景别词]: 坏(f"「{b.get('名')}」制作里的景别不在词表里")
def 写清单(列):
    出 = ["# 结构库", "", f"由 `scripts/build.py` 从 `data/structures/` 生成，不要手改。共 {len(列)} 条：骨架 {sum(s['种类']=='骨架' for s in 列)}、加料 {sum(s['种类']=='加料' for s in 列)}、原型 {sum(s['种类']=='原型' for s in 列)}。", "",
         "- **骨架**：能从头排到尾，出一版节拍。", "- **加料**：只能叠在骨架上的手法。", "- **原型**：挑方向用。", "", "## 目录", "", "| 编号 | 名 | 种类 | 一句话 |", "|---|---|---|---|"]
    出 += [f"| [{s['编号']}](#{s['编号'].lower()}) | {s['名']} | {s['种类']} | {s.get('一句话','')} |" for s in 列]
    for s in 列:
        出 += ["", f"## {s['编号']}", "", f"**{s['名']}**（{s['种类']}）", "",
              f"- 推动：{'、'.join(s.get('推动') or [])}　片长：{s.get('适合片长秒', '—')} 秒　类型：{'、'.join(s.get('类型标签') or s.get('适合类型') or []) or '—'}",
              f"- 提出：{s.get('提出者','')}", f"- 是什么：{s.get('一句话','')}"]
        if s.get("不适合"): 出.append(f"- 别用：{s['不适合']}")
        if s.get("节奏走势"): 出.append(f"- 剪辑节奏：单个镜头的长度「{s['节奏走势']}」" + (f"；第一个镜头不超过 {s['首镜最长秒']} 秒" if s.get("首镜最长秒") else ""))
        if s.get("节拍"):
            出.append("- 节拍" + ("（人工归纳或位置是经验值）" if s.get("位置来源") or s.get("节拍来源") else "") + "：")
            for b in s["节拍"]:
                位 = f"{b['位置'][0]}–{b['位置'][1]}%" if b.get("位置") else "位置出处没给"
                例 = b.get("例子")
                出.append(f"  - **{b['名']}**（{位}）：{b.get('作用','')}" + (f" 例：{例['片']}——{例['发生了什么']}" if 例 else ""))
                制 = b.get("制作")
                if 制: 出.append(f"    - 通行做法：{'、'.join(制.get('景别') or [])} {制.get('运镜','')}，单镜 {制.get('单镜秒')} 秒，{制.get('进切法','')}进{'（先停半拍）' if 制.get('停顿') else ''}；音乐{制.get('音乐','')}。{制.get('为什么','')}｜AI：{制.get('AI怎么接','')}，易错：{制.get('AI易错','')}，绕法：{制.get('AI绕法','')}（依据：{制.get('依据','经验')}）")
        for 键 in ["短片怎么压", "全剧怎么排", "AI视频要注意", "和谁像"]:
            if s.get(键): 出.append(f"- {键}：{s[键]}")
        if s.get("常见用错"): 出.append("- 常见用错：" + "；".join(s["常见用错"]))
        for o in (s.get("出处") or []) + (s.get("制作依据") or []):
            出.append(f"- 出处：{o.get('标题','')} {o.get('网址','')}" + ("" if o.get("核对过", True) else "（调研时没打开核对）"))
        if not s.get("出处"): 出.append("- 出处：未查到，按通行说法")
    f = 根 / "docs" / "STRUCTURES.md"; 新 = "\n".join(出) + "\n"
    if not f.exists() or f.read_text(encoding="utf-8") != 新:      # 内容没变就不动文件
        with open(f, "w", encoding="utf-8", newline="\n") as h: h.write(新)
def main():
    错 = []
    for f in sorted(库目录.glob("*.json")):
        try: 查一条(f, 错)
        except Exception as e: 错.append(f"{f.name}：检查时出错（{type(e).__name__}: {e}），多半是某一格的值类型不对，比如该写数字的写成了空值")
    try:
        for x in json.loads((根 / "data" / "risks.json").read_text(encoding="utf-8")): re.compile(x["认"]); x["类"]; x["说"]
    except Exception as e: 错.append(f"data/risks.json 有问题：{e}")
    if 错:      # 有不合格的就先报出来，不生成文档（坏数据也生成不出来）
        for x in 错: print("不合格：" + x)
        print(f"{len(错)} 处不合格，docs/STRUCTURES.md 没有更新"); sys.exit(1)
    列 = 读库(); 写清单(列); 骨 = [s for s in 列 if s["种类"] == "骨架"]; 拍 = [b for s in 骨 for b in s["节拍"]]
    print(f"{len(列)} 条：骨架 {len(骨)}、加料 {sum(s['种类']=='加料' for s in 列)}、原型 {sum(s['种类']=='原型' for s in 列)}；有出处 {sum(bool(s.get('出处')) for s in 列)} 条")
    print(f"骨架共 {len(拍)} 拍：带真片例子 {sum(bool(b.get('例子')) for b in 拍)}、带位置 {sum(bool(b.get('位置')) for b in 拍)}、带通行做法 {sum(bool(b.get('制作')) for b in 拍)}")
    if "--links" in sys.argv and not shutil.which("curl"): print("没找到 curl，跳过网址检查")
    elif "--links" in sys.argv:
        网 = sorted({o["网址"] for s in 列 for o in (s.get("出处") or []) + (s.get("制作依据") or []) if str(o.get("网址", "")).startswith("http")} | {b["例子"]["出处网址"] for b in 拍 if b.get("例子") and str(b["例子"].get("出处网址", "")).startswith("http")})
        死 = [u for u in 网 if subprocess.run(["curl", "-sL", "-o", os.devnull, "-m", "15", "-A", "Mozilla/5.0", "-w", "%{http_code}", u], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout not in ("200", "403", "429")]
        print(f"网址 {len(网)} 个，打不开 {len(死)} 个" + ("：" if 死 else "")); [print("  " + u) for u in 死]
    for x in 错: print("不合格：" + x)
    print("全部合格，docs/STRUCTURES.md 已更新" if not 错 else f"{len(错)} 处不合格")
    sys.exit(1 if 错 else 0)
if __name__ == "__main__": main()
