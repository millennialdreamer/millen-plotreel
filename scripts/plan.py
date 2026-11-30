#!/usr/bin/env python3
"""节拍稿 → 制作单：镜头表、剪辑切法和节奏、声音音乐、（AIGC 片）主图清单、方位、分条和每条怎么接。再查排得对不对。
用法：plan.py 稿.json --出 制作单.json [--aigc]     从过了体检的稿生成制作单草稿
      plan.py 制作单.json --重分条                  镜头改过以后，重新把镜头并成一条条生成片（已填的落幅等按镜号保留）
      plan.py 制作单.json --查 [--aigc]            检查并打印；退出码 0=全过"""
import argparse, json, os, pathlib, re, subprocess, sys
from common import 读库, 读高危, 读json, 景别词, 运镜词, 切法词, 音乐词, 首帧词, 走势判, 靠节奏, 短名 as 短
from check import 找空话
首帧对接法 = {"新出主图": "新起首帧", "从主图派生": "新起首帧", "从上一条真帧派生": "新起首帧", "上一条末帧": "接上一条末帧", "视频续写": "视频续写"}
默认制作 = {"景别": ["中景"], "运镜": "固定", "单镜秒": [3, 6], "进切法": "硬切", "停顿": False, "音乐": "铺", "音效": "", "AI怎么接": "接上一条末帧", "AI易错": "", "AI绕法": "", "为什么": ""}
def 切整(长, 个):
    个 = max(1, min(个, 长)); 底, 余 = divmod(长, 个)
    return [底 + (1 if i < 余 else 0) for i in range(个)]
def 按比例(长, 列, 最短):
    """把参考片这一拍里各镜头的长度按比例搬到「长」秒上，凑成整数，太短的并掉。"""
    列 = [x for x in 列 if x > 0] or [1]
    while len(列) > 1 and 长 / len(列) < 最短: 列.pop(列.index(min(列)))
    和 = sum(列); 生 = [x / 和 * 长 for x in 列]; 整 = [max(1, int(x)) for x in 生]
    while sum(整) < 长: 整[max(range(len(整)), key=lambda i: 生[i] - 整[i])] += 1
    while sum(整) > 长: 整[max(range(len(整)), key=lambda i: 整[i])] -= 1
    return 整
def 生成(稿, s, aigc, 条限=(5, 15)):
    库拍 = {短(b["名"]): b for b in s["节拍"]}; 镜, 声, 号 = [], [], 0
    参镜头 = 稿.get("参考镜头") or {}
    for i, x in enumerate(稿["节拍"]):
        b = next((v for k, v in 库拍.items() if k in x["名"]), {})
        制 = {**默认制作, **(b.get("制作") or {})}
        长 = x["止"] - x["起"]; a, c = 制["单镜秒"]
        if 参镜头.get(x["名"]): 各 = 按比例(长, 参镜头[x["名"]], 3 if aigc else 2)
        else:
            目标 = max((a + c) / 2, 3 if aigc else 2)
            个 = max(1, round(长 / 目标)); 个 = min(个, 6) if aigc else min(个, max(1, 长 // 2))      # AI 片一拍先排最多 6 个镜头；实拍的照通行的单镜长度排
            while 长 / 个 > 条限[1]: 个 += 1
            各 = 切整(长, 个)
        首 = s.get("首镜最长秒")
        if i == 0 and 首 and not 参镜头.get(x["名"]) and 各[0] > 首 and 长 > int(首):      # 草稿的第一个镜头不超过这个骨架要求的开头长度
            多 = 各[0] - max(1, int(首)); 各[0] = max(1, int(首))
            if len(各) > 1: 各[1] += 多
            else: 各.append(多)
        t = x["起"]
        for k, d in enumerate(各):
            号 += 1
            配 = k == 0 and d <= c * 2      # 库里的运镜是给这一拍的短镜头配的；镜头长出一倍以上就不套
            镜.append({"镜号": 号, "拍": x["名"], "起": t, "止": t + d, "景别": 制["景别"][k % len(制["景别"])], "运镜": 制["运镜"] if 配 else "固定",
                      "进切法": ("开场" if 号 == 1 else 制["进切法"]) if k == 0 else "硬切",
                      "画面": "", "音效": "", "长镜理由": "", "这一拍的画面": x["画面"] if k == 0 else "（同上一镜那一拍）"})
            t += d
        声.append({"秒": x["起"], "拍": x["名"], "音乐": "无" if i == 0 and 制["音乐"] in ("骤停", "收") else 制["音乐"], "先停半拍": bool(制["停顿"]) and i > 0,
                  "库里的通行做法": f"{制['为什么']}（通行做法，音效常用「{制['音效']}」这一类——那是例子，换成你这条片里的声音）"})
    单 = {"想法": (稿.get("想法") or ""), "秒": 稿["秒"], "骨架": s["编号"], "骨架名": s["名"], "类型": 稿.get("类型") or [], "节奏走势": s.get("节奏走势"), "首镜最长秒": s.get("首镜最长秒"),
         "照了参考片": bool(参镜头), "首镜理由": "", "节奏理由": "", "镜头": 镜, "声音": 声,
         "填法": "景别、运镜、切法、秒数、音乐进出是照这个骨架每一拍的通行做法先摆的，只是起点：不合这个故事的全部改掉。每个镜头自己写「画面」（一个镜头一件事）和「音效」（这条片里真有的声音）。「声音」每条的秒数可以挪到真正该进、该停的那一刻。景别只能用：" + "、".join(景别词) + "；运镜：" + "、".join(运镜词) + "；进切法：" + "、".join(切法词) + "；音乐：" + "、".join(音乐词) + "。单镜超过 8 秒写「长镜理由」；第一个镜头超过上限写「首镜理由」；镜头长度不照「节奏走势」走写「节奏理由」。"}
    if aigc:
        单["主图"] = [{"名": "", "是什么": "全片的人、地方、光都以哪张图为准（先出最全的那张，别的从它派生）", "用在哪几条": []}]
        单["方位"] = ""
        单["条限"] = list(条限); 单["AI分条"] = 分条(单, s)
        单["填法"] += " AIGC：「主图」列出要出的图；「方位」写死左右和光从哪来（哪边是什么、不能反）。镜头改完跑 --重分条，再把每条的「落幅」（这条结束时画面停成什么样，下一条靠它接）、「易错」「绕法」写成这条片自己的。首帧类别只能用：" + "、".join(首帧词) + "。"
    return 单
def 分条(单, s, 旧=()):
    """把镜头并成一条条生成片：一条不超过模型单条上限（默认 15 秒，--条秒 改）；同一拍里连着切的短镜头并成一条分镜（2–6 镜、每镜≥2 秒）；「不切」的另起一条去接。"""
    镜 = 单["镜头"]; 条, 当 = [], []; 顶 = (单.get("条限") or [5, 15])[1]
    def 收():
        if 当: 条.append(list(当)); 当.clear()
    for m in 镜:
        长 = m["止"] - m["起"]
        if 当 and (m["拍"] != 当[-1]["拍"] or m["进切法"] == "不切" or sum(v["止"] - v["起"] for v in 当) + 长 > 顶 or len(当) >= 6 or 长 < 2 or any(v["止"] - v["起"] < 2 for v in 当)): 收()
        当.append(m)
    收()
    库拍 = {短(b["名"]): b for b in s["节拍"]}; 留 = {tuple(c["镜号"]): c for c in 旧}; 出 = []
    for i, g in enumerate(条):
        b = next((v for k, v in 库拍.items() if k in g[0]["拍"]), {}); 制 = {**默认制作, **(b.get("制作") or {})}
        前动 = bool(i) and 条[i - 1][-1]["运镜"] != "固定"; 切进 = g[0]["进切法"]
        if i == 0: 类, 说 = "新出主图", "全片第一条。它要是特写、局部，就先出最全的那张主图，这条从主图派生"
        elif 切进 != "不切": 类, 说 = "从上一条真帧派生", f"剪了一刀进来的新画面。同一个地方：等第 {i} 条拍出来，从它的真帧派生（人、地方、光照它的）；真换了地方或时间：改成「新出主图」或「从主图派生」"
        elif 前动: 类, 说 = "视频续写", f"不切，上一条镜头在动：等第 {i} 条拍出来，用视频续写接着拍（保住镜头速度和环境声）"
        else: 类, 说 = "上一条末帧", f"不切，上一条落幅是静的：等第 {i} 条拍出来，取它真实的最后一帧当首帧"
        新 = {"条号": i + 1, "拍摄顺序": i + 1, "起": g[0]["起"], "止": g[-1]["止"], "秒": g[-1]["止"] - g[0]["起"], "镜号": [v["镜号"] for v in g], "拍法": "一镜" if len(g) == 1 else "分镜",
             "首帧类别": 类, "接法": 首帧对接法[类], "首帧来源": 说, "落幅": "", "易错": "", "绕法": "",
             "库里这一拍的通行提醒": f"易错：{制['AI易错']}；绕法：{制['AI绕法']}（例子，换成你这条片里的东西）"}
        老 = 留.get(tuple(新["镜号"]))
        if 老:
            for k in ("首帧类别", "首帧来源", "落幅", "易错", "绕法"):
                if 老.get(k): 新[k] = 老[k]
            新["接法"] = 首帧对接法.get(新["首帧类别"], 新["接法"])
        出.append(新)
    return 出
def 查(单, s, aigc):
    不过, 提醒, 过 = [], [], []
    def 记(好, 名, 话=""): (过 if 好 else 不过).append(名 + ("" if 好 else f"：{话}"))
    镜 = 单.get("镜头") or []; 总 = 单["秒"]
    坏 = []
    if not 镜 or 镜[0]["起"] != 0 or 镜[-1]["止"] != 总: 坏.append("镜头没有从 0 排到总长")
    坏 += [f"第 {a['镜号']} 镜到第 {b['镜号']} 镜秒数没接上" for a, b in zip(镜, 镜[1:]) if a["止"] != b["起"]]
    坏 += [f"第 {m['镜号']} 镜 {m['止']-m['起']} 秒，单镜至少 1 秒" for m in 镜 if m["止"] - m["起"] < 1]
    记(not 坏, "镜头秒数连着、加起来等于总长", "；".join(坏))
    坏 = [f"第 {m['镜号']} 镜{k}「{m.get(k)}」不在词表里" for m in 镜 for k, 表 in (("景别", 景别词), ("运镜", 运镜词), ("进切法", 切法词)) if m.get(k) not in 表]
    坏 += [f"{c['秒']} 秒处音乐「{c.get('音乐')}」不在词表里" for c in 单.get("声音") or [] if c.get("音乐") not in 音乐词]
    记(not 坏, "景别、运镜、切法、音乐用的都是词表里的", "；".join(坏[:6]))
    坏 = []
    for m in 镜:
        if len((m.get("画面") or "")) < 8: 坏.append(f"第 {m['镜号']} 镜画面没写")
        elif 找空话(m["画面"]): 坏.append(f"第 {m['镜号']} 镜写了看不见的东西（{'、'.join(找空话(m['画面']))}）")
    记(not 坏, "每个镜头都写了看得见的画面", "；".join(坏[:8]) + ("……" if len(坏) > 8 else ""))
    没声 = [m["镜号"] for m in 镜 if len((m.get("音效") or "")) < 2]
    if aigc: 记(not 没声, "每个镜头都写了音效（生成时声音没写满，模型会自己补背景音乐）", "第 " + "、".join(map(str, 没声[:10])) + " 镜没写")
    elif 没声: 提醒.append("没写音效的镜头：第 " + "、".join(map(str, 没声[:10])) + " 镜")
    首 = 单.get("首镜最长秒")
    if 首 and 镜:
        超 = 镜[0]["止"] - 镜[0]["起"] > 首; 理 = len((单.get("首镜理由") or "")) >= 6
        if 超 and not 理 and 靠节奏(s): 提醒.append(f"第一个镜头 {镜[0]['止']-镜[0]['起']} 秒。这个骨架开头本来就慢，但前三秒画面里得有东西留人")
        elif 超 and 单.get("照了参考片") and not 理: 提醒.append(f"第一个镜头 {镜[0]['止']-镜[0]['起']} 秒，这个骨架通常 {首} 秒内就要抓人。这是照参考片的节奏排的；参考片能这么长是因为它前三秒画面里有东西，你的前三秒有什么要写进画面")
        else: 记(not 超 or 理, f"第一个镜头不超过 {首} 秒，或写了首镜理由", f"现在是 {镜[0]['止']-镜[0]['起']} 秒，开头抓不住人")
    长镜 = [m for m in 镜 if m["止"] - m["起"] > 8 and 总 <= 180 and len((m.get("长镜理由") or "")) < 6]
    if 长镜 and 靠节奏(s): 提醒.append("超过 8 秒没写长镜理由的镜头：" + "、".join(f"第 {m['镜号']} 镜" for m in 长镜) + "（这个骨架靠节奏和气氛，没拦；自己确认每个长镜头里一直有变化）")
    else: 记(not 长镜, "超过 8 秒的镜头都写了长镜理由", "、".join(f"第 {m['镜号']} 镜（{m['止']-m['起']} 秒）" for m in 长镜) + "：这么久不切，观众凭什么不走")
    拍序 = list(dict.fromkeys(m["拍"] for m in 镜))
    均 = [sum(m["止"] - m["起"] for m in 镜 if m["拍"] == p) / max(1, sum(m["拍"] == p for m in 镜)) for p in 拍序]
    好, 话 = 走势判(均, 单.get("节奏走势"))
    记(好 or len((单.get("节奏理由") or "")) >= 6 or bool(单.get("照了参考片")), "镜头长度的走势对得上这个骨架，或写了节奏理由", 话)
    if not 好 and 单.get("照了参考片") and len((单.get("节奏理由") or "")) < 6: 提醒.append(话 + "（照参考片排的，没拦）")
    进过, 坏 = False, []
    for c in sorted(单.get("声音") or [], key=lambda c: c["秒"]):
        if c["音乐"] == "骤停" and not 进过: 坏.append(f"{c['秒']} 秒处音乐骤停，但前面没有进过音乐")
        if c["音乐"] in ("进", "铺", "推高"): 进过 = True
        if not 0 <= c["秒"] <= 总: 坏.append(f"声音里有一条在 {c['秒']} 秒，超出片长")
    记(not 坏, "音乐先进才能停", "；".join(坏))
    for a, b in zip(镜, 镜[1:]):
        if a["拍"] == b["拍"] and b["进切法"] == "硬切" and a["景别"] == b["景别"] and a["运镜"] == b["运镜"]:
            提醒.append(f"第 {a['镜号']}、{b['镜号']} 镜景别和运镜都一样又是硬切，会像跳了一下：换个景别，或并成一镜")
    if aigc:
        条 = 单.get("AI分条") or []; 坏 = []; 镜表 = {m["镜号"]: m for m in 镜}; 底, 顶 = 单.get("条限") or [5, 15]
        if not 条: 坏.append("没有 AI 分条（生成时加 --aigc）")
        elif [n for c in 条 for n in c["镜号"]] != [m["镜号"] for m in 镜] or any(c["起"] != 镜表[c["镜号"][0]]["起"] or c["止"] != 镜表[c["镜号"][-1]]["止"] for c in 条 if c["镜号"] and c["镜号"][0] in 镜表 and c["镜号"][-1] in 镜表):
            坏.append("镜头改过了，分条没跟上：跑 plan.py 制作单.json --重分条")
        else:
            for i, c in enumerate(条):
                长 = c["止"] - c["起"]; 头 = 镜表[c["镜号"][0]]
                if 长 > 顶: 坏.append(f"第 {c['条号']} 条 {长} 秒，超过一条 {顶} 秒")
                if len(c["镜号"]) > 1 and (len(c["镜号"]) > 6 or any(镜表[n]["止"] - 镜表[n]["起"] < 2 for n in c["镜号"])): 坏.append(f"第 {c['条号']} 条是分镜，要 2–6 镜、每镜至少 2 秒")
                if len(c["镜号"]) > 1 and any(镜表[n]["进切法"] == "不切" for n in c["镜号"][1:]): 坏.append(f"第 {c['条号']} 条里有「不切」的镜头，却和前一镜排成了分镜：不切就是同一镜，并成一镜或跑 --重分条")
                if 长 < 底: 提醒.append(f"第 {c['条号']} 条只有 {长} 秒：最短生成 {底} 秒，要多拍一点再剪掉，或并进相邻的条")
                类 = c.get("首帧类别")
                if 类 not in 首帧词: 坏.append(f"第 {c['条号']} 条首帧类别「{类}」不在词表里"); continue
                if c.get("接法") != 首帧对接法[类]: c["接法"] = 首帧对接法[类]
                if i == 0 and 类 not in ("新出主图", "从主图派生"): 坏.append("第 1 条前面没有片子可接，首帧只能是新出主图或从主图派生")
                if i and 头["进切法"] == "不切" and 类 not in ("上一条末帧", "视频续写"): 坏.append(f"第 {c['条号']} 条是不切接进来的，首帧只能取上一条末帧或视频续写，现在写的是「{类}」")
                if i and 头["进切法"] != "不切" and 类 in ("上一条末帧", "视频续写"): 坏.append(f"第 {c['条号']} 条是{头['进切法']}进来的新画面，不能直接接上一条的末帧或续写，要有自己的首帧")
                if i and 类 == "上一条末帧" and 镜表[条[i - 1]["镜号"][-1]]["运镜"] != "固定": 提醒.append(f"第 {c['条号']} 条取上一条末帧，但上一条镜头在动：这样接镜头速度和环境声会断，改用视频续写，或让上一条落幅停稳")
                if i and 类 in ("上一条末帧", "视频续写", "从上一条真帧派生") and c.get("拍摄顺序", 0) <= 条[i - 1].get("拍摄顺序", 0): 坏.append(f"第 {c['条号']} 条要用第 {c['条号']-1} 条拍出来的东西，却排在它前面拍：只能顺着拍")
                if len((c.get("落幅") or "")) < 6: 坏.append(f"第 {c['条号']} 条没写落幅")
        记(not 坏, "AI 分条：每条不超过上限、分镜合规、接法和切法对得上、顺着拍、每条有落幅", "；".join(坏[:8]) + ("……" if len(坏) > 8 else ""))
        图 = [g for g in 单.get("主图") or [] if len((g.get("名") or "")) >= 1 and len((g.get("是什么") or "")) >= 4 and "以哪张图为准" not in (g.get("是什么") or "")]
        记(bool(图) and len((单.get("方位") or "")) >= 8, "列了主图、写死了方位", ("没列主图；" if not 图 else "") + ("没写方位（哪边是什么、光从哪来，左右一反后面全对不上）" if len((单.get("方位") or "")) < 8 else ""))
        高 = 读高危()
        for c in 条:
            文 = " ".join(镜表[n].get("画面", "") for n in c["镜号"] if n in 镜表)
            for h in sorted({话 for 式, 话 in 高 if 话 and re.search(式, 文)}): 提醒.append(f"第 {c['条号']} 条—{h}")
        if 条: 提醒.append(f"共 {len(条)} 条生成片、主图 {len(图)} 张；从主图派生首帧的 {sum(c.get('首帧类别') in ('新出主图', '从主图派生') for c in 条)} 条，从上一条真帧派生的 {sum(c.get('首帧类别')=='从上一条真帧派生' for c in 条)} 条。条数是成本的大头：先试拍最没把握的那一条，看过再拍其余")
    return 过, 不过, 提醒
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("文件"); p.add_argument("--出", "--out", dest="出"); p.add_argument("--查", "--check", dest="查", action="store_true"); p.add_argument("--重分条", "--resplit", dest="重分条", action="store_true"); p.add_argument("--aigc", "--ai", dest="aigc", action="store_true")
    p.add_argument("--条秒", "--clip", dest="条秒", default="5,15", help="你用的视频模型一条能生成几秒到几秒，默认 5,15")
    a = p.parse_args()
    d = 读json(a.文件, "稿或制作单"); 库 = {x["编号"]: x for x in 读库()}
    s = 库.get(d.get("骨架")) or sys.exit("文件里的骨架库里没有")
    if (a.查 or a.重分条) and "镜头" not in d:
        sys.exit("这是节拍稿，不是制作单。先生成制作单：python3 plan.py 稿.json --出 制作单.json")
    if a.重分条:
        for i, m in enumerate(d["镜头"], 1): m["镜号"] = m.get("镜号") or i
        d["AI分条"] = 分条(d, s, d.get("AI分条") or ())
        临 = pathlib.Path(a.文件).with_suffix(".json.tmp"); 临.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); os.replace(临, a.文件)      # 先写临时文件再换，写到一半出错也不会毁掉手填的内容
        print(f"重新分成 {len(d['AI分条'])} 条，拍摄顺序按先后重排了。镜号没变的条，已填的落幅、易错、绕法、首帧类别留着；新的条要补。"); return
    if not a.查:
        if "节拍" not in d: sys.exit("这不是节拍稿。已经是制作单的话用 --查")
        if not a.出: sys.exit("要写 --出 制作单.json")
        if subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("check.py")), a.文件], capture_output=True).returncode != 0:
            sys.exit(f"这份稿体检没过，先改到过：python3 check.py {a.文件}")
        try: 条限 = [int(v) for v in re.split(r"[,，\-–]", a.条秒)]; assert len(条限) == 2 and 0 < 条限[0] <= 条限[1]
        except (ValueError, AssertionError): sys.exit("--条秒 要写成「最短,最长」，比如 5,15")
        单 = 生成(d, s, a.aigc, 条限)
        pathlib.Path(a.出).parent.mkdir(parents=True, exist_ok=True)
        json.dump(单, open(a.出, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"制作单草稿已写到 {a.出}：{len(单['镜头'])} 个镜头" + (f"、{len(单['AI分条'])} 条生成片" if a.aigc else "") + "。照里面的「填法」改和填，再跑：plan.py " + a.出 + " --查" + (" --aigc" if a.aigc else "")); return
    过, 不过, 提醒 = 查(d, s, a.aigc)
    print(f"{d['骨架']} {d['骨架名']} · {d['秒']} 秒 · {len(d['镜头'])} 个镜头\n")
    if a.aigc:
        print("主图：" + ("；".join(f"{g.get('名','')}＝{g.get('是什么','')}（用在第 {'、'.join(map(str, g.get('用在哪几条') or []))} 条）" for g in d.get("主图") or []) or "没列"))
        print(f"方位：{d.get('方位') or '没写'}\n")
    for m in d["镜头"]:
        print(f"  {m['镜号']:>2}｜{m['起']}–{m['止']} 秒｜{m['拍']}｜{m['进切法']}｜{m['景别']}·{m['运镜']}｜{m.get('画面','')}" + (f"｜声：{m['音效']}" if m.get("音效") else ""))
    print()
    for c in sorted(d.get("声音") or [], key=lambda c: c["秒"]):
        print(f"  ♪ {c['秒']} 秒 音乐{c['音乐']}" + ("（先停半拍）" if c.get("先停半拍") else ""))
    if d.get("AI分条"): print()
    for c in d.get("AI分条") or []:
        print(f"  条{c['条号']}｜{c['起']}–{c['止']} 秒｜{c['拍法']} 镜{c['镜号']}｜首帧：{c.get('首帧类别','')}，{c.get('首帧来源','')}｜落幅：{c.get('落幅','')}" + (f"｜易错：{c['易错']}" if c.get("易错") else "") + (f"｜绕法：{c['绕法']}" if c.get("绕法") else ""))
    print()
    for x in 过: print(f"  过　{x}")
    for x in 不过: print(f"  不过　{x}")
    if 提醒:
        print("\n提醒（不拦，自己看）：")
        for x in 提醒: print(f"  · {x}")
    print(f"\n{'全过' if not 不过 else f'有 {len(不过)} 项不过，改完重跑'}（程序只查得了排得合不合规矩；好不好看还要人看）")
    sys.exit(1 if 不过 else 0)
if __name__ == "__main__": main()
