#!/usr/bin/env python3
"""拆片：给一条参考视频，拆出它的骨架——切点、每个镜头多长、最贴库里哪个骨架、每一拍落在几秒、靠什么留人。
拆出来的可以直接套到自己的想法上：beats.py <骨架> --秒 60 --照 拆片.json

  teardown.py 参考.mp4 --出 拆片.json                 量切点、抽帧、出题
      配了「模型命令」：自动让模型看图作答，一步拆完
      没配（默认）：把抽出来的图和题交给能看图的代理，答案存成 答.json，再跑下面这条
  teardown.py 参考.mp4 --出 拆片.json --答 答.json     把答案并进去
  可选：--只切（只要切点数据） --骨架 C2（指定按哪个骨架拆） --字幕 片.srt（带上台词，靠台词推进的片要给）"""
import argparse, json, pathlib, re, shlex, shutil, subprocess, sys
from common import 读库, 片长, 找切点, 找静音, 问模型, 取json, 读答, 要ffmpeg
def 抽帧(视频, 段, 长, 目, 最多=28):
    """取样时刻：开头 0.5、2.5 秒必取（看钩子）；每个镜头取正中；长镜头里每隔约 4 秒再取。"""
    刻 = {0.5, min(2.5, 长 / 2)}
    for a, b in 段:
        刻.add((a + b) / 2); n = int((b - a) // 4)
        for k in range(1, n + 1): 刻.add(a + (b - a) * k / (n + 1))
    稀 = []
    for x in sorted(x for x in 刻 if 0 <= x < 长):
        if not 稀 or x - 稀[-1] >= 0.8: 稀.append(x)
    if len(稀) > 最多: 稀 = [稀[round(i * (len(稀) - 1) / (最多 - 1))] for i in range(最多)]
    目 = pathlib.Path(目); 目.mkdir(parents=True, exist_ok=True); 图 = []
    for f in 目.glob("[0-9][0-9]_*s.jpg"): f.unlink()      # 先清掉上次自己抽的图，免得新旧编号混在一起；目录里别的东西不动
    for i, x in enumerate(稀):
        f = 目 / f"{i+1:02d}_{x:.1f}s.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{x:.2f}", "-i", str(视频), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "5", "-y", str(f)], capture_output=True)
        if f.exists(): 图.append((i + 1, round(x, 1), str(f)))
    return 图
def 读字幕(f):
    出 = []
    try: 原 = pathlib.Path(f).read_bytes()
    except OSError: sys.exit(f"读不到字幕 {f}")
    码们 = ["utf-16"] if 原[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030"]      # 中文字幕常见 UTF-8、带 BOM 的 UTF-16、GBK
    for 码 in 码们:
        try: 文 = 原.decode(码); break
        except UnicodeDecodeError: continue
    else: 文 = 原.decode("utf-8", errors="replace")
    for 块 in re.split(r"\n\s*\n", 文.replace("\r\n", "\n")):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->", 块)
        if m:
            字 = " ".join(l.strip() for l in 块.split("\n")[块.split("\n").index(next(l for l in 块.split("\n") if "-->" in l)) + 1:] if l.strip())
            if 字: 出.append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), 字))
    if not 出: print(f"字幕 {f} 里一句台词也没读出来（要 .srt 格式：序号、00:00:01,000 --> 00:00:03,000、台词）。这次按没有台词出题。", file=sys.stderr)
    return 出
def 出题(图, 长, 切, 骨, 定, 词):
    目录 = "\n".join(f"{s['编号']} {s['名']}：{s['一句话']}｜拍：{' → '.join(b['名'] for b in s['节拍'])}" for s in 骨)
    帧 = "、".join(f"图{n}=第{x}秒" for n, x, _ in 图)
    台 = ("\n这条片的台词（秒数：内容）：\n" + "\n".join(f"{t} 秒：{w}" for t, w in 词[:120]) + "\n") if 词 else ""
    挑 = f'这条片按 {定} 这个骨架来拆，写 "骨架": "{定}"、"为什么是它"（它贴不贴，一句话）、"备选骨架"（你觉得更贴的编号，没有就写空串）' if 定 else '从下面的骨架目录里挑最贴这条片的一个，写 "骨架"（编号）、"为什么是它"（一句话）、"备选骨架"（编号）'
    return f'''这些图是一条 {长:.1f} 秒视频里按时间顺序取的画面：{帧}。
程序量到的硬切点在这些秒数（可能有漏的，以你看到的画面为准）：{切 or "没有量到"}。{台}
请根据画面{"和台词" if 词 else ""}做三件事，只输出一个 JSON 对象：
1. "每图"：数组，每项 {{"图": 编号, "看到什么": "这一刻观众看到什么，20 字以内"}}。
2. {挑}；再把这条片按这个骨架的拍切开，写 "节拍"：数组，每项 {{"名": "骨架里的拍名，逐字照抄", "起": 秒, "止": 秒, "这片里是什么": "这一拍在这条片里具体是哪段，25 字以内"}}，从 0 排到 {长:.1f}，中间连着；这条片没有的拍不写。拍的分界按内容的变化定，不必落在硬切点上。
3. "钩子"：前三秒（图1、图2）靠什么让人不划走；"留人靠什么"：全片最主要靠什么让人看完；"拿不准"：判断不了的地方{"" if 词 else "（比如明显靠台词推进，而你没有台词）"}，没有就写空串。
不要输出别的。

骨架目录：
{目录}'''
def 并(果, 读, 库, 段, 长):
    s = next((x for x in 库 if x["编号"] == 读.get("骨架")), None)
    if not s: print("答案里的骨架编号库里没有，只留了切点数据。"); return
    名 = [b["名"] for b in s["节拍"]]
    拍 = sorted((x for x in 读.get("节拍") or [] if x.get("名") in 名 and isinstance(x.get("起"), (int, float)) and isinstance(x.get("止"), (int, float)) and x["止"] > x["起"]), key=lambda x: x["起"])
    if not 拍: print(f"答案里的拍名和 {s['编号']} 的拍名一拍也对不上（要逐字照抄），只留了切点数据。让作答的人照题里的拍名重答。"); return
    for x in 拍:
        里 = [d for d in 段 if d[0] < x["止"] - 0.2 and d[1] > x["起"] + 0.2]
        x["各镜秒"] = [round(min(d[1], x["止"]) - max(d[0], x["起"]), 2) for d in 里]; x["镜头数"] = len(里)
        x["平均单镜秒"] = round((x["止"] - x["起"]) / max(len(里), 1), 2); x["占比"] = [round(x["起"] / 长 * 100, 1), round(x["止"] / 长 * 100, 1)]
    果.update(骨架=s["编号"], 骨架名=s["名"], 为什么是它=读.get("为什么是它", ""), 备选骨架=读.get("备选骨架"), 节拍=拍, 钩子=读.get("钩子", ""), 留人靠什么=读.get("留人靠什么", ""), 拿不准=读.get("拿不准", ""), 每图=读.get("每图") or [])
    print(f"骨架：{s['编号']} {s['名']}——{果['为什么是它']}" + (f"（备选 {果['备选骨架']}）" if 果["备选骨架"] else ""))
    for x in 拍: print(f"  {x['名'][:10]:<10} {x['起']:>5.1f}–{x['止']:<5.1f} 秒（{x['占比'][0]}–{x['占比'][1]}%）{x['镜头数']} 个镜头、均 {x['平均单镜秒']} 秒：{x.get('这片里是什么','')}")
    print(f"钩子：{果['钩子']}\n留人靠什么：{果['留人靠什么']}" + (f"\n拿不准：{果['拿不准']}" if 果["拿不准"] else ""))
    print(f"\n套到自己的想法上（借骨架和节奏，画面和故事要是你自己的）：python3 beats.py {s['编号']} --秒 <你的片长> --照 <这份拆片.json>")
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("视频"); p.add_argument("--出", "--out", dest="出", required=True); p.add_argument("--只切", "--cuts-only", dest="只切", action="store_true")
    p.add_argument("--答", "--answer", dest="答"); p.add_argument("--骨架", "--skeleton", dest="骨架"); p.add_argument("--字幕", "--subs", dest="字幕"); p.add_argument("--阈值", "--threshold", dest="阈值", type=float, default=0.08)
    a = p.parse_args(); 要ffmpeg()
    长 = 片长(a.视频) or sys.exit("读不出这条片的时长")
    出 = pathlib.Path(a.出); 旧 = {}
    if a.答 and 出.exists():
        try: 旧 = json.loads(出.read_text(encoding="utf-8"))
        except ValueError: 旧 = {}
    切 = 旧["切点"] if 旧.get("切点") is not None and abs(旧.get("秒", 0) - 长) < 0.1 else 找切点(a.视频, a.阈值)      # 并答案时沿用出题那次量的切点
    界 = [0.0] + 切 + [round(长, 2)]; 段 = [(界[i], 界[i + 1]) for i in range(len(界) - 1)]
    果 = {"来自": pathlib.Path(a.视频).name, "秒": round(长, 2), "切点": 切, "镜头数": len(段), "平均单镜秒": round(长 / len(段), 2), "第一次切": 切[0] if 切 else None,
         "最长不切": round(max(b - x for x, b in 段), 2), "各镜长度": [round(b - x, 2) for x, b in 段], "静音": 找静音(a.视频)}
    print(f"{果['来自']}：{长:.1f} 秒、{len(段)} 个镜头、平均 {果['平均单镜秒']} 秒一个、第一次切在 {果['第一次切']} 秒、最长一段不切 {果['最长不切']} 秒")
    出.parent.mkdir(parents=True, exist_ok=True); 库 = 读库()
    if len(段) <= 长 / 12: print("量到的镜头很少。要是抽出来的图里明显不止这几个镜头，加 --阈值 0.04 重拆（偏暗、同色调的片容易漏）。")
    if a.答: 并(果, 读答(a.答, dict, ["骨架", "节拍"]), 库, 段, 长)
    elif not a.只切:
        if a.骨架 and not any(s["编号"] == a.骨架 and s["种类"] == "骨架" for s in 库): sys.exit(f"{a.骨架} 不是库里的骨架")
        骨 = [s for s in 库 if s["种类"] == "骨架" and (s["编号"] == a.骨架 if a.骨架 else not s["编号"].startswith("N"))]
        图 = 抽帧(a.视频, 段, 长, 出.with_suffix(".frames")); 题 = 出题(图, 长, 切, 骨, a.骨架, 读字幕(a.字幕) if a.字幕 else [])
        读 = 取json(问模型(题, [f for *_, f in 图]), dict)
        if isinstance(读, dict): 并(果, 读, 库, 段, 长)
        else:
            题f = 出.with_suffix(".题.txt"); 题f.write_text(题, encoding="utf-8")
            print(f"\n没配外部模型（或它没答出来）。{len(图)} 张图在 {出.with_suffix('.frames')}/，题在 {题f}。\n让一个能看图的代理按题目看这些图作答，答案存成 答.json，再跑：python3 teardown.py {shlex.quote(a.视频)} --出 {shlex.quote(a.出)} --答 答.json")
    json.dump(果, open(出, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main()
