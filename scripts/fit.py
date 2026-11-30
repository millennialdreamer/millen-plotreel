#!/usr/bin/env python3
"""适配：不管手里是一句想法、一份剧本，还是一堆拍好的素材，都替它找最贴的骨架，并把内容对进每一拍。

  fit.py --想法 "……" [--秒 60] [--类型 无台词] --出 目录
  fit.py --剧本 剧本.txt [--秒 90] --出 目录
  fit.py --素材 片段目录 [--秒 60] --出 目录          （要 ffmpeg）

没配外部模型时（默认）：它在「目录」里写好 题.txt（素材还会抽帧到 frames/），把题交给一个没有上下文的子代理
（素材要能看图的），答案存成 答.json，再把同一条命令加上 --答 答.json 重跑。
产出：目录/适配.json（每个候选骨架贴不贴、每拍对上了什么、要补什么、什么用不上）；预填好的节拍稿 版A.json、版B.json…；
素材入口另出 制作单A.json…（每个镜头用哪条素材的第几秒到第几秒），可以直接交给 roughcut.py 剪出粗剪。"""
import argparse, json, pathlib, re, subprocess, sys
from common import 读库, 类型词表, 景别词, 拆, 主推动, 问模型, 取json, 读答, 短名
此 = pathlib.Path(__file__).resolve().parent
视频尾 = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
def 候选(库, 秒, 类型, 最多=14):
    """按片长和类型先筛一批骨架给模型去对；不知道片长就只按类型和常用程度筛。"""
    出 = []
    for s in 库:
        if s["种类"] != "骨架" or (s["编号"].startswith("N") and not s.get("类型已校")): continue
        段 = s.get("适合片长秒") or [0, 10 ** 6]
        if 秒 and not 段[0] / 2 <= 秒 <= 段[1] * 2: continue
        if 秒 and 秒 / len(s["节拍"]) < 2: continue
        中 = len(set(类型) & set(s.get("类型标签") or []))
        if 类型 and not 中 and not s.get("常用"): continue
        出.append((中 * 2 + (2 if s.get("常用") else 0) + (1 if 秒 and 段[0] <= 秒 <= 段[1] else 0), s))
    出.sort(key=lambda x: -x[0])
    return [s for _, s in 出[:最多]]
def 目录文(骨): return "\n".join(f"{s['编号']} {s['名']}（靠{'、'.join(s.get('推动') or [])}推动）：{s['一句话']}\n   拍（方括号里是拍名）：" + "；".join(f"[{b['名']}] {b.get('作用','')}" for b in s["节拍"]) for s in 骨)
def 文字题(什么, 文, 骨, 秒, 类型):
    return f'''下面是{什么}。请把它和后面每个候选的叙事骨架对一对，挑出最贴的三个（推动方式尽量不同；真贴的不够三个就少给），把内容对进每一拍。

【{什么}】
{文}

只输出一个 JSON 对象：
{{"类型": [从 {'、'.join(类型词表)} 里选一到两个{'；用户已说是 ' + '、'.join(类型) if 类型 else ''}],
 "秒": 片长的秒数{'（用户已定 ' + str(秒) + '，照抄）' if 秒 else '（按内容多少估一个合适的）'},
 "感觉": "观众看完该有的感觉", "一句话故事": "用一句话讲它到底在讲什么",
 "候选": [{{"骨架": "编号", "贴合": 1到5的整数, "为什么": "一句话",
   "节拍": [{{"名": "只写方括号里的拍名，逐字照抄", "内容": "这一拍里观众看到、听到什么", "来源": "原文里有 或 要补"}}],
   "开头欠着": "前三秒观众欠着什么问题", "结尾还了": "结尾怎么还", "原文里用不上的": ["为了套这个骨架得删掉的原内容，没有就空"]}}]}}
规矩：
- 每个候选都要把它的每一拍按顺序写全，一拍不少。
- 只有原文真写了的才标「原文里有」；原文没有、为了凑这个骨架要新编的标「要补」，内容写你建议补什么。
- 贴合度：要补的越少、用不上的越少、关键的那一拍越是原文里本来就有的，分越高。不要因为骨架有名就给高分。
- 不要输出别的。

候选骨架：
{目录文(骨)}'''
def 量素材(路, 目):
    from common import 片长, 找切点, 要ffmpeg
    要ffmpeg(); 路 = pathlib.Path(路)
    片 = sorted(p for p in (路.iterdir() if 路.is_dir() else [路]) if p.suffix.lower() in 视频尾)
    if not 片: sys.exit(f"{路} 里没有视频文件（认 {'、'.join(sorted(视频尾))}）")
    if len(片) > 40: sys.exit(f"素材有 {len(片)} 条，一次最多 40 条。先分批，或把明显不用的挪走。")
    帧目 = 目 / "frames"; 帧目.mkdir(parents=True, exist_ok=True)
    for f in 帧目.glob("*_素材*_*s.jpg"): f.unlink()      # 只清上次自己抽的图，目录里别的东西不动
    出, 图 = [], []
    for i, p in enumerate(片, 1):
        长 = 片长(p)
        if 长 <= 0: continue
        刻 = [长 / 2] if 长 < 4 else [长 * 0.2, 长 * 0.8]
        if len(片) <= 12 and 长 >= 8: 刻 = [长 * 0.15, 长 * 0.5, 长 * 0.85]
        号 = []
        for t in 刻:
            f = 帧目 / f"{len(图)+1:02d}_素材{i}_{t:.1f}s.jpg"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "5", "-y", str(f)], capture_output=True)
            if f.exists(): 图.append(str(f)); 号.append((len(图), round(t, 1)))
        出.append({"号": i, "文件": str(p.resolve()), "名": p.name, "秒": round(长, 2), "里面的切点": 找切点(p), "图": 号})
    if not 出: sys.exit(f"{路} 里的 {len(片)} 个视频都量不出时长（坏了，或者只有声音）：{'、'.join(p.name for p in 片[:5])}")
    if len(出) < len(片): print(f"提醒：这几条量不出时长，跳过了：{'、'.join(p.name for p in 片 if p.name not in {c['名'] for c in 出})}", file=sys.stderr)
    return 出, 图
def 素材题(素, 骨, 秒, 类型):
    单 = "\n".join(f"素材{c['号']}「{c['名']}」{c['秒']} 秒" + (f"（里面有切点：{c['里面的切点']}）" if c["里面的切点"] else "") + "：" + "、".join(f"图{n}=第{t}秒" for n, t in c["图"]) for c in 素)
    总 = sum(c["秒"] for c in 素)
    return f'''附上的图取自 {len(素)} 条拍好的视频素材（共 {总:.0f} 秒）。请先看懂每条素材拍了什么，再把它们和后面每个候选的叙事骨架对一对，挑出最贴的两个，用这些素材把片子排出来。

{单}

只输出一个 JSON 对象：
{{"素材": [{{"号": 1, "看到什么": "这条素材里观众看到什么，25 字以内", "景别": "从 {'、'.join(景别词)} 里选一个"}}],
 "类型": [从 {'、'.join(类型词表)} 里选一到两个{'；用户已说是 ' + '、'.join(类型) if 类型 else ''}],
 "秒": 成片的秒数{'（用户已定 ' + str(秒) + '，排出来的总长尽量贴近）' if 秒 else '（按素材能撑起来的长度定，不必把素材用完）'},
 "感觉": "", "一句话故事": "这些素材最能讲成什么故事",
 "候选": [{{"骨架": "编号", "贴合": 1到5的整数, "为什么": "一句话",
   "节拍": [{{"名": "只写方括号里的拍名，逐字照抄", "用": [{{"素材": 号, "入": 从第几秒, "出": 到第几秒}}], "内容": "这一拍讲什么", "来源": "素材里有 或 要补"}}],
   "开头欠着": "", "结尾还了": "", "用不上的素材": [号]}}]}}
规矩：
- 每个候选都要把它的每一拍按顺序写全。某一拍没有合适的素材，"用" 写空数组、来源写「要补」、内容写建议补拍什么。
- 入、出不能超过那条素材的长度；一段至少 1 秒；同一段素材不要在两拍里重复用。
- 贴合度：要补的拍越少、关键的那一拍越有素材撑着，分越高。
- 不要输出别的。

候选骨架：
{目录文(骨)}'''
def 出稿(s, 秒, 出文件, 照=None):
    r = subprocess.run([sys.executable, str(此 / "beats.py"), s["编号"], "--秒", str(秒), "--出", str(出文件)] + (["--照", str(照)] if 照 else []), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit(f"排 {s['编号']} 的空稿出错：{r.stderr[-300:]}")
    return json.loads(pathlib.Path(出文件).read_text(encoding="utf-8"))
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--想法", "--idea", dest="想法"); g.add_argument("--剧本", "--script", dest="剧本"); g.add_argument("--素材", "--footage", dest="素材")
    p.add_argument("--秒", "--seconds", dest="秒", type=int); p.add_argument("--类型", "--type", dest="类型", action="extend", nargs="+", default=[], help="只能用：" + "、".join(类型词表) + "（drama, voiceover, no-dialogue, stream-of-consciousness, comedy, ad, suspense, short-drama, MV, documentary）")
    p.add_argument("--出", "--out", dest="出", required=True); p.add_argument("--答", "--answer", dest="答")
    p.add_argument("--照", "--like", dest="照", help="teardown.py 拆出来的参考片：只按它的骨架对，秒数和镜头节奏照它排（想法、剧本入口用）")
    a = p.parse_args(); a.类型 = 拆(a.类型)
    if a.照 and a.素材: sys.exit("--照 只用于想法和剧本入口；素材入口按素材本身排，不能同时照参考片。去掉其中一个。")
    if a.秒 is not None and a.秒 < 3: sys.exit("片长至少 3 秒")
    错 = [x for x in a.类型 if x not in 类型词表]
    if 错: sys.exit(f"类型不认识：{'、'.join(错)}。只能用：{'、'.join(类型词表)}")
    目 = pathlib.Path(a.出); 目.mkdir(parents=True, exist_ok=True); 库 = 读库(); 表 = {s["编号"]: s for s in 库}
    素, 图 = None, []
    if a.素材:
        缓 = 目 / "素材.json"
        if a.答 and 缓.exists(): 素 = json.loads(缓.read_text(encoding="utf-8"))      # 并答案时沿用出题那次量的
        else: 素, 图 = 量素材(a.素材, 目); 缓.write_text(json.dumps(素, ensure_ascii=False, indent=1), encoding="utf-8")
        秒参 = a.秒 or int(sum(c["秒"] for c in 素) * 0.7); 骨 = 候选(库, 秒参, a.类型); 题 = 素材题(素, 骨, a.秒, a.类型)
    else:
        if a.剧本:
            try: 文 = pathlib.Path(a.剧本).read_text(encoding="utf-8")
            except OSError: sys.exit(f"读不到 {a.剧本}")
            if len(文) > 30000: sys.exit("剧本超过三万字。按集或按场拆开，一次适配一段。")
            估 = max(10, int(len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", 文)) / 5 + len(re.findall(r"[A-Za-z0-9']+", 文)) / 2.5))      # 很粗：中日文一秒五个字，英文一秒两三个词
        else: 文, 估 = a.想法, None
        骨 = 候选(库, a.秒 or 估, a.类型); 题 = 文字题("一份剧本" if a.剧本 else "一句想法", 文, 骨, a.秒, a.类型)
    if a.照 and not a.素材:
        try: 参 = json.loads(pathlib.Path(a.照).read_text(encoding="utf-8"))
        except (OSError, ValueError): sys.exit(f"读不了 {a.照}")
        if 参.get("骨架") not in 表: sys.exit("这份拆片还没并进答案（里面没有骨架）。先跑 teardown.py … --答 答.json")
        骨 = [表[参["骨架"]]]; 题 = 文字题("一份剧本" if a.剧本 else "一句想法", 文, 骨, a.秒, a.类型).replace("挑出最贴的三个（推动方式尽量不同；真贴的不够三个就少给）", "按这一个骨架")
    if not 骨: sys.exit("这个片长和类型下，库里没有合适的骨架可对。放宽类型或改片长。")
    if a.答: 读 = 读答(a.答, dict, ["候选"])
    else:
        原答 = 问模型(题, 图); 读 = 取json(原答, dict)
        if 原答: (目 / "模型原答.txt").write_text(原答, encoding="utf-8")
        if not isinstance(读, dict) or "候选" not in 读:
            (目 / "题.txt").write_text(题, encoding="utf-8")
            原 = " ".join(__import__("shlex").quote(x) for x in sys.argv[1:])
            print(f"题写在 {目 / '题.txt'}" + (f"，{len(图)} 张图在 {目 / 'frames'}/" if 图 else "") + f"。\n把它交给一个没有上下文的子代理{'（要能看图）' if 图 else ''}作答，只把 JSON 本体存成 答.json，再跑：\n  python3 fit.py {原} --答 答.json"); sys.exit(2)
    秒 = a.秒 or 读.get("秒"); 类型 = a.类型 or [x for x in 读.get("类型") or [] if x in 类型词表]
    if not isinstance(秒, (int, float)) or 秒 < 3: sys.exit("答案里没有合适的片长（秒）。加 --秒 指定，或让子代理重答。")
    秒 = int(round(秒)); 素表 = {c["号"]: c for c in 素 or []}; 看 = {x.get("号"): x for x in 读.get("素材") or [] if isinstance(x, dict)}
    结 = []
    for c in 读["候选"]:
        s = 表.get(c.get("骨架"))
        if not s or s not in 骨: print(f"跳过：答案里的骨架 {c.get('骨架')} 不在这次的候选里"); continue
        名 = [b["名"] for b in s["节拍"]]; 拍 = {}
        for x in c.get("节拍") or []:
            if not isinstance(x, dict): continue
            写 = str(x.get("名", "")).strip().strip("[]【】")
            对 = next((n for n in 名 if 写 == n), None) or next((n for n in 名 if re.split(r"[＝=：:\]］]", 写)[0].strip("[]【】 ") == n), None)
            if 对 and 对 not in 拍: 拍[对] = x
        if [n for n in 名 if n not in 拍]: print(f"跳过 {s['编号']} {s['名']}：答案没把每一拍写全（缺 {'、'.join(n for n in 名 if n not in 拍)}）"); continue
        补 = [n for n in 名 if "补" in str(拍[n].get("来源", ""))]; 关 = [n for n in s.get("不能删") or [] if any(n in m for m in 补)]
        弃 = c.get("原文里用不上的") or c.get("用不上的素材") or []
        贴 = c.get("贴合") if isinstance(c.get("贴合"), (int, float)) else 3
        分 = 贴 if a.想法 else 贴 + 2 * (1 - len(补) / len(名)) - 0.3 * len(弃) - 1.5 * len(关)      # 一句想法本来就要补，不拿「要补」扣分
        结.append({"骨架": s, "分": round(分, 2), "贴合": 贴, "为什么": c.get("为什么", ""), "拍": 拍, "补": 补, "关键拍要补": 关, "弃": 弃, "c": c})
    if not 结: sys.exit("答案里没有一个能用的候选。让子代理照题目重答（骨架编号要从候选里选，每一拍都要写全）。")
    结.sort(key=lambda x: -x["分"])
    报 = {"入口": "素材" if a.素材 else "剧本" if a.剧本 else "想法", "秒": 秒, "类型": 类型, "感觉": 读.get("感觉", ""), "一句话故事": 读.get("一句话故事", ""), "排名": []}
    print(f"一句话故事：{报['一句话故事']}\n片长 {秒} 秒 · 类型 {'、'.join(类型) or '没定'}\n")
    for i, r in enumerate(结[:3]):
        字 = "ABC"[i]; s = r["骨架"]; c = r["c"]; 稿f = 目 / f"版{字}.json"
        镜 = []
        if 素 is not None:      # 素材：每拍的秒数照实际用上的素材算
            t = 0
            for n in [b["名"] for b in s["节拍"]]:
                for u in r["拍"][n].get("用") or []:
                    k = 素表.get(u.get("素材")); 入, 出点 = u.get("入"), u.get("出")
                    if not k or not isinstance(入, (int, float)) or not isinstance(出点, (int, float)): continue
                    入 = max(0.0, min(float(入), k["秒"] - 1)); 长 = max(1, int(round(min(float(出点), k["秒"]) - 入)))
                    if 入 + 长 > k["秒"]: 长 = max(1, int(k["秒"] - 入))
                    景 = (看.get(k["号"]) or {}).get("景别"); 景 = 景 if 景 in 景别词 else "中景"
                    镜.append({"镜号": len(镜) + 1, "拍": n, "起": t, "止": t + 长, "景别": 景, "运镜": "固定", "进切法": "开场" if not 镜 else "硬切",
                              "画面": (看.get(k["号"]) or {}).get("看到什么", ""), "音效": "", "长镜理由": "", "素材": k["文件"], "入点": round(入, 2), "出点": round(入 + 长, 2)})
                    t += 长
            实长 = 镜[-1]["止"] if 镜 else 0
            if 实长 < 3: print(f"跳过 {s['编号']}：答案没给出能用的素材段"); continue
        稿 = 出稿(s, (镜[-1]["止"] if 镜 else 秒), 稿f, None if 镜 else a.照)
        有拍 = [n for n in [b["名"] for b in s["节拍"]] if not 镜 or any(m["拍"] == n for m in 镜)]
        稿["节拍"] = [x for x in 稿["节拍"] if x["名"] in 有拍 and x["名"] in r["拍"]]
        for x in 稿["节拍"]:
            x["画面"] = str(r["拍"][x["名"]].get("内容", ""))
            if 镜: 我 = [m for m in 镜 if m["拍"] == x["名"]]; x["起"], x["止"] = 我[0]["起"], 我[-1]["止"]
        没 = [n for n in [b["名"] for b in s["节拍"]] if n not in 有拍]
        稿.update(想法=读.get("一句话故事", "") or (a.想法 or ""), 类型=类型, 感觉=读.get("感觉", ""), 开头欠着=c.get("开头欠着", ""), 结尾还了=c.get("结尾还了", ""),
                 合并或删掉=[{"拍": n, "理由": "手头的素材里没有这一拍，要补拍或换骨架"} for n in 没], 要补的拍=r["补"])
        稿["提醒"] = [("这份稿是照一句想法展开的：每一拍的画面是模型的建议，不是定稿，照你的意思改。" if a.想法 else f"这份稿是照{报['入口']}自动对出来的。要补的拍：{'、'.join(r['补']) or '没有'}。「要补」的拍里写的是建议，定了再改成画面。") + "「接上一拍」还没填。"] + 稿.get("提醒", [])
        稿f.write_text(json.dumps(稿, ensure_ascii=False, indent=1), encoding="utf-8")
        行 = {"版": 字, "骨架": s["编号"], "名": s["名"], "贴合": r["贴合"], "为什么": r["为什么"], "对上": len(s["节拍"]) - len(r["补"]), "共": len(s["节拍"]), "要补": r["补"], "关键拍要补": r["关键拍要补"], "用不上": r["弃"], "节拍稿": str(稿f)}
        if 镜:
            单 = {"想法": 稿["想法"], "秒": 镜[-1]["止"], "骨架": s["编号"], "骨架名": s["名"], "类型": 类型, "节奏走势": s.get("节奏走势"), "首镜最长秒": s.get("首镜最长秒"), "照了参考片": False, "首镜理由": "", "节奏理由": "", "镜头": 镜, "声音": [],
                 "填法": "这份制作单是照素材自动排的：每个镜头的「素材、入点、出点」是用哪条素材的第几秒到第几秒。可以调顺序和入出点（秒数要连着），再跑 plan.py --查；roughcut.py 照它剪出粗剪。"}
            单f = 目 / f"制作单{字}.json"; 单f.write_text(json.dumps(单, ensure_ascii=False, indent=1), encoding="utf-8"); 行["制作单"] = str(单f); 行["成片秒"] = 镜[-1]["止"]; 行["镜头数"] = len(镜)
        报["排名"].append(行)
        print(f"【版{字}】{s['编号']} {s['名']}（靠{'、'.join(s.get('推动') or [])}推动）· 贴合 {r['贴合']}/5" + ("" if a.想法 else f" · 对上 {行['对上']}/{行['共']} 拍") + (f" · {行['镜头数']} 个镜头、{行['成片秒']} 秒" if 镜 else ""))
        print(f"  为什么：{r['为什么']}")
        if a.想法:
            for x in 稿["节拍"]: print(f"    {x['名']}（{x['起']}–{x['止']} 秒）：{x['画面']}")
        elif r["补"]: print(f"  要补的拍：{'、'.join(r['补'])}" + (f"（其中 {'、'.join(r['关键拍要补'])} 是这个骨架最要紧的一拍，原来没有——这个骨架其实不太贴）" if r["关键拍要补"] else ""))
        if r["弃"]: print(f"  用不上的：{'；'.join(map(str, r['弃']))[:120]}")
        print(f"  节拍稿：{稿f}" + (f"\n  制作单：{行['制作单']}　→ 粗剪：python3 roughcut.py {行['制作单']} --出 粗剪{字}.mp4" if 镜 else "") + "\n")
    (目 / "适配.json").write_text(json.dumps(报, ensure_ascii=False, indent=1), encoding="utf-8")
    if not 报["排名"]: sys.exit("没有排出能用的版本。")
    print("下一步：挑一版，把「要补」的拍定下来、填好「接上一拍」，跑 check.py 和盲读。" + ("想比几版的不同讲法，三版都可以往下走。" if len(报["排名"]) > 1 else ""))
if __name__ == "__main__": main()
