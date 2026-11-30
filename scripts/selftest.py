#!/usr/bin/env python3
"""改了程序或数据后跑一遍：python3 selftest.py   全过才算没改坏。不联网、不调模型（盲读不在这里测）。"""
import json, subprocess, sys, tempfile, pathlib, copy
for _流 in (sys.stdout, sys.stderr):
    try: _流.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError): pass
此 = pathlib.Path(__file__).parent; 坏 = []
import os
净 = {**{k: v for k, v in os.environ.items() if not k.startswith("PLOTREEL_")}, "PLOTREEL_NO_LOCAL": "1"}      # 自测不读本机私有配置、不调外部模型
def 跑(*参): return subprocess.run([sys.executable, *map(str, 参)], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=此, env=净)
def 查(名, 好, 话=""):
    print(("  过　" if 好 else "  不过　") + 名 + ("" if 好 else f"：{话}"))
    if not 好: 坏.append(名)
def 选(*参): return [l.split()[0].split("】")[1] for l in 跑("pick.py", *参).stdout.splitlines() if l.startswith("【")]
# 选型
for 参, 要有, 不能有 in [
    (["--秒", "90", "--类型", "短剧"], ["F2"], ["A2"]),
    (["--秒", "90", "--类型", "短剧,戏"], ["F2"], ["A2"]),
    (["--秒", "90", "--类型", "戏,短剧"], ["F2"], []),
    (["--秒", "60", "--类型", "无台词", "--要意识流"], ["C2"], ["A2", "A3"]),
    (["--秒", "15", "--类型", "喜剧"], ["G1"], ["A1"]),
    (["--秒", "5400", "--类型", "戏"], ["A2"], ["F1", "G1"]),
    (["--秒", "45", "--类型", "无台词", "--限制", "写实"], ["C1"], ["D9"]),
    (["--秒", "30", "--类型", "广告"], ["F6"], ["A3"])]:
    得 = 选(*参)
    查(f"选型 {' '.join(参)} → {' '.join(得)}", len(得) == 3 and all(x in 得 for x in 要有) and not any(x in 得 for x in 不能有), f"应有 {要有}、不应有 {不能有}")
查("选型 认不出的类型要报错", 跑("pick.py", "--秒", "60", "--类型", "乱写").returncode != 0)
# 排拍
with tempfile.TemporaryDirectory() as 目:
    f = pathlib.Path(目) / "子" / "稿.json"
    r = 跑("beats.py", "C1", "--秒", "60", "--出", f)
    稿 = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    拍 = 稿.get("节拍") or []
    查("排拍 C1 60 秒：四拍、秒数连着、到 60", len(拍) == 4 and 拍[0]["起"] == 0 and 拍[-1]["止"] == 60 and all(a["止"] == b["起"] for a, b in zip(拍, 拍[1:])), r.stderr[-200:])
    查("排拍 F2 第一拍是 0–5 秒左右的钩子", json.loads(跑("beats.py", "F2", "--秒", "90").stdout)["节拍"][0]["止"] <= 8)
    查("排拍 加料排不出节拍要说人话", 跑("beats.py", "E6", "--秒", "60").returncode != 0)
    查("排拍 没位置的骨架要提醒秒数是平分的", "平分" in 跑("beats.py", "A4", "--秒", "90").stdout)
    # 体检
    稿.update(想法="小女孩等雷阵雨过去", 开头欠着="她带着捕虫网，雨要来了，还出不出得去", 结尾还了="雨停了她出去了，但没带网", 偏离原想法="没有")
    画 = ["檐廊上女孩抱膝坐着，脚边一双凉鞋和一支捕虫网，天色发暗", "暴雨砸在踏脚石上，外婆收被单，女孩捂住耳朵，她说「我明白了」",
         "一只淋湿的蜻蜓停在捕虫网的杆上，女孩屏住气看，手没有去碰网", "雨小了，蜻蜓飞走，女孩光脚踩进水洼，网留在檐廊上"]
    for b, h, c in zip(拍, 画, ["开头", "但是", "但是", "所以"]): b.update(画面=h, 接上一拍=c)
    拍[0]["种"] = ["捕虫网"]; 拍[2]["收"] = ["捕虫网"]
    def 检(改, *旗):
        d = copy.deepcopy(稿); 改(d); g = pathlib.Path(目) / "检.json"; g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return 跑("check.py", g, *旗)
    查("体检 好稿全过（台词里的「明白了」不算空话）", 检(lambda d: None).returncode == 0, 检(lambda d: None).stdout[-300:])
    def 断秒(d): d["节拍"][1]["止"] = 30
    def 空话(d): d["节拍"][2]["画面"] = "女孩心里五味杂陈，意识到自己不再害怕雷声了"
    def 然后(d): d["节拍"][3]["接上一拍"] = "然后"
    def 没埋(d): d["节拍"][3]["收"] = ["草帽"]
    def 没收(d): d["节拍"][0]["种"] = ["捕虫网", "风铃"]
    def 删转(d): del d["节拍"][2]; d["节拍"][1]["止"] = 45; d["节拍"][0]["种"] = []; d["合并或删掉"] = [{"拍": "转", "理由": "时间不够所以删掉了"}]
    def 偷并(d): del d["节拍"][2]; d["节拍"][1]["止"] = 45; d["节拍"][1]["名"] = "承转"; d["节拍"][0]["种"] = []
    def 没钩(d): d["开头欠着"] = ""
    for 名, 改, 字 in [("秒数断了", 断秒, "秒数"), ("写看不见的心理", 空话, "看不见"), ("用「然后」接", 然后, "然后"), ("没埋就用", 没埋, "没埋过"),
                     ("埋了没用", 没收, "没用上"), ("删掉不能删的拍", 删转, "不能删"), ("两拍偷偷并成一拍", 偷并, "并成"), ("没写开头钩子", 没钩, "开头")]:
        r = 检(改); 查(f"体检 拦得住：{名}", r.returncode == 1 and 字 in r.stdout, r.stdout[-200:])
    def 留扣(d): d["节拍"][3]["种"] = ["下一集的扣"]; d["留给下一集"] = ["下一集的扣"]
    查("体检 留给下一集的扣不算埋了没用", 检(留扣).returncode == 0)
    def 高危(d): d["节拍"][1]["画面"] = "一镜到底的长镜头，延时加速，八个渔夫和岸上几十个村民，最后定格成那幅画"
    出 = 检(高危, "--aigc").stdout
    查("体检 --aigc 认得出长镜头、加速、人多、成画", all(k in 出 for k in ["长镜头", "加速", "同框人数", "成画"]), 出[-300:])
# 落地、对片（要 ffmpeg；没有就跳过对片）
import shutil
with tempfile.TemporaryDirectory() as 目:
    目 = pathlib.Path(目); f = 目 / "稿.json"; 跑("beats.py", "C1", "--秒", "60", "--出", f)
    稿 = json.loads(f.read_text(encoding="utf-8"))
    稿.update(想法="小女孩等雷阵雨过去", 开头欠着="她带着捕虫网，雨要来了，还出不出得去", 结尾还了="雨停了她出去了，但没带网", 偏离原想法="没有")
    for b, c in zip(稿["节拍"], ["开头", "但是", "但是", "所以"]): b.update(画面="檐廊上女孩抱膝坐着，脚边一支捕虫网，天色发暗，远处有雷", 接上一拍=c)
    f.write_text(json.dumps(稿, ensure_ascii=False), encoding="utf-8")
    单f = 目 / "单.json"; r = 跑("plan.py", f, "--出", 单f, "--aigc")
    单 = json.loads(单f.read_text(encoding="utf-8")) if 单f.exists() else {}
    镜, 条 = 单.get("镜头") or [], 单.get("AI分条") or []
    查("落地 出镜头表和 AI 分条：秒数连着到 60、每条不超过 15 秒、第一条新起首帧",
       bool(镜) and 镜[0]["起"] == 0 and 镜[-1]["止"] == 60 and all(a["止"] == b["起"] for a, b in zip(镜, 镜[1:])) and bool(条) and all(c["秒"] <= 15 for c in 条) and 条[0]["接法"] == "新起首帧", r.stdout[-200:] + r.stderr[-200:])
    查("落地 画面没写要拦", 跑("plan.py", 单f, "--查", "--aigc").returncode == 1)
    for m in 镜: m["画面"] = f"第{m['镜号']}镜：女孩在檐廊上做一个看得见的动作"; m["长镜理由"] = "测试"; m["音效"] = "雨声"
    for c in 条: c["落幅"] = "女孩停在檐廊边不动"
    单["主图"] = [{"名": "檐廊全景", "是什么": "女孩、檐廊、院子、天光都以它为准", "用在哪几条": [1]}]; 单["方位"] = "院子在画面左边，屋里在右边，光从左上来"
    单f.write_text(json.dumps(单, ensure_ascii=False), encoding="utf-8")
    r = 跑("plan.py", 单f, "--查", "--aigc"); 查("落地 写了画面全过", r.returncode == 0, r.stdout[-300:])
    def 改单(改):
        d = copy.deepcopy(单); 改(d); g = 目 / "改.json"; g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); return 跑("plan.py", g, "--查", "--aigc")
    def 词外(d): d["镜头"][1]["景别"] = "超级特写"
    def 断(d): d["镜头"][1]["起"] += 1
    def 倒拍(d): d["AI分条"][1]["拍摄顺序"] = 0
    def 先停(d): d["声音"][0]["音乐"] = "骤停"
    def 没落幅(d): d["AI分条"][0]["落幅"] = ""
    def 没方位(d): d["方位"] = ""
    def 没音效(d): d["镜头"][0]["音效"] = ""
    def 切了还接末帧(d): d["AI分条"][1]["首帧类别"] = "上一条末帧"
    def 改了镜头没重分(d): i = len(d["AI分条"][0]["镜号"]) - 1; d["镜头"][i]["止"] += 1; d["镜头"][i + 1]["起"] += 1      # 挪的是两条之间的分界
    for 名, 改, 字 in [("景别不在词表", 词外, "词表"), ("镜头秒数断了", 断, "没接上"), ("没顺着拍", 倒拍, "顺着拍"), ("音乐没进就停", 先停, "骤停"), ("没写落幅", 没落幅, "落幅"), ("没写方位", 没方位, "方位"), ("AI 片没写音效", 没音效, "音效"),
                     ("剪了一刀还直接接末帧", 切了还接末帧, "自己的首帧"), ("改了镜头没重分条", 改了镜头没重分, "重分条")]:
        r = 改单(改); 查(f"落地 拦得住：{名}", r.returncode == 1 and 字 in r.stdout, r.stdout[-200:])
    d = copy.deepcopy(单); d["镜头"][1]["进切法"] = "不切"; g = 目 / "重.json"; g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    跑("plan.py", g, "--重分条"); 新 = json.loads(g.read_text(encoding="utf-8"))["AI分条"]
    查("落地 --重分条：改成不切的镜头另起一条去接末帧，没变的条落幅留着", len(新) == len(条) + 1 and 新[1]["首帧类别"] in ("上一条末帧", "视频续写") and 新[-1]["落幅"] == "女孩停在檐廊边不动", str([(c["镜号"], c["首帧类别"]) for c in 新]))
    if shutil.which("ffmpeg"):
        片 = 目 / "假.mp4"; 长 = [3, 5, 7, 10, 8, 7, 5, 7, 8]; 源 = ["testsrc2", "mandelbrot", "smptebars", "rgbtestsrc", "testsrc", "color=c=darkblue", "yuvtestsrc", "color=c=orange", "pal75bars"]
        令 = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        for d, s in zip(长, 源): 令 += ["-f", "lavfi", "-t", str(d), "-i", s + (":" if "=" in s else "=") + "s=320x240:r=24"]
        令 += ["-f", "lavfi", "-t", "60", "-i", "sine=frequency=330", "-filter_complex", "".join(f"[{i}:v]" for i in range(9)) + "concat=n=9:v=1:a=0[v];[9:a]volume=enable='between(t,20,21.2)':volume=0[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(片)]
        subprocess.run(令, capture_output=True)
        sys.path.insert(0, str(此)); from common import 找切点, 找静音
        切 = 找切点(str(片)); 静 = 找静音(str(片)) or []
        查(f"对片 量切点：{切}", [round(x) for x in 切] == [3, 8, 15, 25, 33, 40, 45, 52])
        查(f"对片 量静音：{静}", len(静) == 1 and abs(静[0][0] - 20) < 0.3)
        界 = [0, 3, 8, 15, 25, 33, 40, 45, 52, 60]; 拍 = ["起", "起", "承", "承", "转", "转", "转", "合", "合"]
        对 = {"秒": 60, "骨架": "C1", "骨架名": "起承转合", "节奏走势": "无固定", "首镜最长秒": 4, "镜头": [{"镜号": i + 1, "拍": 拍[i], "起": 界[i], "止": 界[i + 1], "进切法": "开场" if i == 0 else "硬切"} for i in range(9)],
             "声音": [{"秒": 20, "拍": "承", "音乐": "骤停", "先停半拍": True}]}
        g = 目 / "对.json"; g.write_text(json.dumps(对, ensure_ascii=False), encoding="utf-8")
        r = 跑("verify.py", 片, g); 查("对片 计划和片一致时对得上", r.returncode == 0, r.stdout[-300:])
        对["声音"] = []; g.write_text(json.dumps(对, ensure_ascii=False), encoding="utf-8")
        r = 跑("verify.py", 片, g); 查("对片 计划外的静音要报", r.returncode == 1 and "没有声音" in r.stdout, r.stdout[-300:])
        对["镜头"][3]["止"] = 29; 对["镜头"][4]["起"] = 29; g.write_text(json.dumps(对, ensure_ascii=False), encoding="utf-8")
        r = 跑("verify.py", 片, g); 查("对片 该切没切要报", r.returncode == 1 and "没有切点" in r.stdout, r.stdout[-300:])
        对["镜头"][3]["止"] = 25; 对["镜头"][4]["起"] = 25; 对["镜头"][4]["进切法"] = "不切"; 对["声音"] = [{"秒": 20, "拍": "承", "音乐": "骤停", "先停半拍": True}, {"秒": 50, "拍": "合", "音乐": "骤停", "先停半拍": False}]
        g.write_text(json.dumps(对, ensure_ascii=False), encoding="utf-8"); r = 跑("verify.py", 片, g)
        查("对片 计划不切的地方片里有一刀要报「接头露了」", r.returncode == 1 and "接头露了" in r.stdout, r.stdout[-300:])
        查("对片 计划停的地方没停要提醒", "没停" in r.stdout, r.stdout[-300:])
        拆 = {"骨架": "C1", "骨架名": "起承转合", "秒": 85.5, "来自": "参考", "钩子": "x", "留人靠什么": "y", "节拍": [{"名": n, "占比": z, "平均单镜秒": 12, "各镜秒": [10, 20], "这片里是什么": "某段"} for n, z in zip(["起", "承", "转", "合"], [[0, 20], [20, 60], [60, 85], [85, 100]])]}
        h = 目 / "拆.json"; h.write_text(json.dumps(拆, ensure_ascii=False), encoding="utf-8")
        照 = json.loads(跑("beats.py", "C1", "--秒", "60", "--照", h).stdout)
        查("排拍 --照：按参考片的占比排秒数", [b["止"] for b in 照["节拍"]] == [12, 36, 51, 60] and 照["参考镜头"]["承"] == [10, 20])
        查("排拍 --照：骨架不一样要拒绝", 跑("beats.py", "F1", "--秒", "60", "--照", h).returncode != 0)
        h2 = 目 / "拆2.json"; h2.write_text(json.dumps(dict(拆, 节拍=[dict(x, 名="开端") for x in 拆["节拍"]]), ensure_ascii=False), encoding="utf-8")
        r = 跑("beats.py", "C1", "--秒", "60", "--照", h2); 查("排拍 --照：参考片的拍名一拍都对不上要说人话", r.returncode != 0 and "Traceback" not in r.stderr and "对不上" in r.stderr, r.stderr[-200:])
        节 = {x["名"]: x for x in 拆["节拍"]}; 倒 = [dict(节["转"], 占比=[0, 25]), dict(节["起"], 占比=[25, 45]), dict(节["承"], 占比=[45, 85]), dict(节["合"], 占比=[85, 100])]
        h3 = 目 / "拆3.json"; h3.write_text(json.dumps(dict(拆, 节拍=倒), ensure_ascii=False), encoding="utf-8"); 照 = json.loads(跑("beats.py", "C1", "--秒", "60", "--照", h3).stdout)
        查("排拍 --照：参考片倒叙开场时按骨架顺序排、只借每拍长短，并提醒", [b["止"] for b in 照["节拍"]] == [12, 36, 51, 60] and any("顺序不一样" in x for x in 照["提醒"]), str(照["节拍"])[:200])
        t = 目 / "拆片.json"; r = 跑("teardown.py", 片, "--出", t)
        查("拆片 没配模型时抽帧、出题、告诉人下一步", t.with_suffix(".题.txt").exists() and len(list(t.with_suffix(".frames").glob("*.jpg"))) >= 6 and "--答" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        拆答 = 目 / "拆答.json"; 拆答.write_text(json.dumps({"每图": [], "骨架": "C1", "为什么是它": "测试", "备选骨架": "", "钩子": "x", "留人靠什么": "y", "拿不准": "",
            "节拍": [{"名": "合", "起": 45, "止": 60, "这片里是什么": "d"}, {"名": "起", "起": 0, "止": 8, "这片里是什么": "a"}, {"名": "承", "起": 8, "止": 25, "这片里是什么": "b"}, {"名": "转", "起": 25, "止": 45, "这片里是什么": "c"}]}, ensure_ascii=False), encoding="utf-8")
        r = 跑("teardown.py", 片, "--出", t, "--答", 拆答); 拆果 = json.loads(t.read_text(encoding="utf-8")) if t.exists() else {}
        查("拆片 并答案：拍按时间排好，每拍数出镜头", r.returncode == 0 and 拆果.get("骨架") == "C1" and [x["名"] for x in 拆果.get("节拍", [])] == ["起", "承", "转", "合"] and [x["镜头数"] for x in 拆果["节拍"]] == [2, 2, 3, 2], r.stdout[-300:] + r.stderr[-300:])
        拆答.write_text(json.dumps({"骨架": "C1", "节拍": [{"名": "开端", "起": 0, "止": 60}]}, ensure_ascii=False), encoding="utf-8"); t2 = 目 / "拆片2.json"
        r = 跑("teardown.py", 片, "--出", t2, "--答", 拆答); 拆果 = json.loads(t2.read_text(encoding="utf-8")) if t2.exists() else {}
        查("拆片 答案的拍名一拍都对不上：说清楚，不写半成品的骨架", r.returncode == 0 and "骨架" not in 拆果 and "对不上" in r.stdout, r.stdout[-300:])
    else: print("  跳过　对片（没有 ffmpeg）")
# 盲读、拆片：不配外部模型时走「出题 → 答卷」的路
with tempfile.TemporaryDirectory() as 目:
    import os
    目 = pathlib.Path(目); f = 目 / "稿.json"; 跑("beats.py", "C1", "--秒", "60", "--出", f)
    稿 = json.loads(f.read_text(encoding="utf-8")); 稿.update(想法="小女孩等雷阵雨过去", 开头欠着="她还出不出得去", 结尾还了="雨停了她出去了", 感觉="安静")
    for b in 稿["节拍"]: b["画面"] = "檐廊上女孩抱膝坐着，脚边一支捕虫网，天色发暗"
    f.write_text(json.dumps(稿, ensure_ascii=False), encoding="utf-8")
    def 裸(*参): return subprocess.run([sys.executable, *map(str, 参)], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=此, env={**净, "PLOTREEL_LLM_CMD": ""})
    r = 跑("blindread.py", f, "--题"); 查("盲读 --题 出给读者的题，里面没有作者的意图", "檐廊" in r.stdout and "出不出得去" not in r.stdout)
    全答 = {"前三秒看到什么": "女孩坐着", "看完前三秒最想知道什么": "她在等什么", "局面在哪里翻过来（不止一次就都写，并说哪一次最要紧）": "读不出", "哪里最快、哪里停下来": "读不出", "结尾停在什么画面、交代了什么": "她坐着", "一句话讲这个故事": "女孩坐着", "看完是什么感觉": "安静", "看不懂或接不上的地方": ["第二段和第三段一样"]}
    答 = 目 / "答.json"; 答.write_text("好的，答案如下：\n```json\n" + json.dumps(全答, ensure_ascii=False) + "\n```", encoding="utf-8")
    def 判词(*好): return json.dumps([{"项": n, "对得上": v, "差在哪": "" if v else "读不出"} for n, v in zip(["开头的钩子", "翻转", "结尾", "整个故事", "感觉"], 好)], ensure_ascii=False)
    判 = 目 / "判.json"; 判.write_text(判词(False, True, True, True, True), encoding="utf-8")
    r = 跑("blindread.py", f, "--答", 答, "--判", 判); 查("盲读 有一项对不上就不放行", r.returncode == 1 and "对不上" in r.stdout, r.stdout[-200:])
    判.write_text(判词(True, True, True, True, True), encoding="utf-8"); r = 跑("blindread.py", f, "--答", 答, "--判", 判)
    查("盲读 五项都对得上就放行；读者挑的小毛病只提醒不拦；答案包着代码框也认", r.returncode == 0 and "不拦" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    判.write_text("[]", encoding="utf-8"); r = 跑("blindread.py", f, "--答", 答, "--判", 判)
    查("盲读 空判词不能放行", r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-200:])
    缺 = 目 / "缺.json"; 缺.write_text(json.dumps({"前三秒看到什么": "x"}, ensure_ascii=False), encoding="utf-8"); r = 跑("blindread.py", f, "--答", 缺)
    查("盲读 答案缺项要说人话", r.returncode != 0 and "缺这几项" in r.stderr and "Traceback" not in r.stderr, r.stderr[-200:])
    r = 跑("plan.py", f, "--查"); 查("制作单 拿节拍稿去查要说人话", r.returncode != 0 and "Traceback" not in r.stderr and "节拍稿" in r.stderr, r.stderr[-200:])
    r = 跑("beats.py", "c1", "--秒", "60"); 查("排拍 编号不分大小写", r.returncode == 0)
    for k in ("F2", "F1", "A4", "C2"):
        g = 目 / f"{k}.json"; 跑("beats.py", k, "--秒", "90", "--出", g); d = json.loads(g.read_text(encoding="utf-8"))
        for b in d["节拍"]: b["画面"] = "一个人站在门口看着屋里的桌子，手里拎着袋子"; b["接上一拍"] = b["接上一拍"] or "但是"
        d.update(开头欠着="他进不进得去这扇门", 结尾还了="他把袋子放下走了", 偏离原想法="没有"); g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        h = 目 / f"{k}单.json"; 跑("plan.py", g, "--出", h); r = 跑("plan.py", h, "--查")
        查(f"制作单 {k} 的程序草稿只差画面没写，没有别的不过", r.stdout.count("不过　") == 1 and "画面没写" in r.stdout, r.stdout[-400:])
    d = copy.deepcopy(稿); d["加料"] = ["A1"]; g = 目 / "料.json"; g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    查("体检 加料填了不是加料的编号要拦", "不是库里的加料" in 跑("check.py", g).stdout)
# 适配：想法、剧本走「出题 → 答卷」；素材还要剪出粗剪再对片
with tempfile.TemporaryDirectory() as 目:
    目 = pathlib.Path(目); 出 = 目 / "想法"
    r = 跑("fit.py", "--想法", "小女孩等雷阵雨过去", "--秒", "60", "--类型", "无台词", "--出", 出)
    题 = (出 / "题.txt").read_text(encoding="utf-8") if (出 / "题.txt").exists() else ""
    查("适配 没配模型时写好题、告诉人下一步", r.returncode == 2 and "[起]" in 题 and "--答" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    def 候(号, 拍, 贴=5): return {"骨架": 号, "贴合": 贴, "为什么": "贴", "节拍": 拍, "开头欠着": "她出不出得去", "结尾还了": "她出去了"}
    答 = 目 / "答.json"; 答.write_text("```json\n" + json.dumps({"类型": ["无台词"], "秒": 60, "感觉": "安静", "一句话故事": "女孩等雨停", "候选": [
        候("C1", [{"名": "起", "内容": "女孩坐在檐廊边看天", "来源": "原文里有"}, {"名": "[承] 顺着发展", "内容": "暴雨落下", "来源": "要补"}, {"名": "转＝意外", "内容": "蜻蜓飞进来", "来源": "要补"}, {"名": "合", "内容": "雨停了", "来源": "原文里有"}]),
        候("C2", [{"名": "序", "内容": "闷热", "来源": "要补"}], 4), 候("ZZ", [])]}, ensure_ascii=False) + "\n```", encoding="utf-8")
    r = 跑("fit.py", "--想法", "小女孩等雷阵雨过去", "--秒", "60", "--类型", "无台词", "--出", 出, "--答", 答)
    稿 = json.loads((出 / "版A.json").read_text(encoding="utf-8")) if (出 / "版A.json").exists() else {}
    查("适配 并答案：拍名带了说明也认、每拍画面填进稿、拍没写全和不认识的骨架跳过", r.returncode == 0 and 稿.get("骨架") == "C1" and [b["画面"] for b in 稿["节拍"]][2] == "蜻蜓飞进来" and not (出 / "版B.json").exists() and "跳过" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
    本 = 目 / "本.txt"; 本.write_text("1. 夜 外卖站\n陈野接到最后一单。\n2. 夜 宴会厅\n他被当众羞辱。\n3. 夜 门口\n三辆黑车停下。", encoding="utf-8")
    r = 跑("fit.py", "--剧本", 本, "--出", 目 / "剧本"); 查("适配 剧本入口能出题、题里带着原文", r.returncode == 2 and "三辆黑车" in (目 / "剧本" / "题.txt").read_text(encoding="utf-8"))
    if shutil.which("ffmpeg"):
        素 = 目 / "素"; 素.mkdir()
        for i, (源, 长) in enumerate([("testsrc2", 6), ("mandelbrot", 5), ("smptebars", 7), ("rgbtestsrc", 4)], 1):
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(长), "-i", 源 + "=s=320x240:r=24", "-f", "lavfi", "-t", str(长), "-i", "sine=frequency=330", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(素 / f"c{i}.mp4")], capture_output=True)
        出 = 目 / "素出"; (出 / "frames").mkdir(parents=True); (出 / "frames" / "我自己的.txt").write_text("别删", encoding="utf-8")
        跑("fit.py", "--素材", 素, "--出", 出); r = 跑("fit.py", "--素材", 素, "--出", 出)
        查("适配 素材重跑只清自己上次抽的图，输出目录里别人的文件不动", (出 / "frames" / "我自己的.txt").exists() and len(list((出 / "frames").glob("*.jpg"))) == len({f.name for f in (出 / "frames").glob("*.jpg")}) <= 12)
        查("适配 素材入口：量每条素材、抽帧、出题", r.returncode == 2 and len(list((出 / "frames").glob("*.jpg"))) >= 4 and "素材4" in (出 / "题.txt").read_text(encoding="utf-8"), r.stdout[-200:] + r.stderr[-300:])
        答.write_text(json.dumps({"素材": [{"号": i, "看到什么": f"第{i}条里的测试图案在动", "景别": "全景"} for i in range(1, 5)], "类型": ["无台词"], "秒": 14, "感觉": "x", "一句话故事": "四段图案",
            "候选": [候("C1", [{"名": "起", "用": [{"素材": 3, "入": 0, "出": 3}], "内容": "彩条", "来源": "素材里有"}, {"名": "承", "用": [{"素材": 1, "入": 1, "出": 5}], "内容": "图案", "来源": "素材里有"},
                              {"名": "转", "用": [{"素材": 2, "入": 0, "出": 4}], "内容": "分形", "来源": "素材里有"}, {"名": "合", "用": [{"素材": 4, "入": 0, "出": 99}], "内容": "色块", "来源": "素材里有"}])]}, ensure_ascii=False), encoding="utf-8")
        r = 跑("fit.py", "--素材", 素, "--出", 出, "--答", 答); 单f = 出 / "制作单A.json"
        单 = json.loads(单f.read_text(encoding="utf-8")) if 单f.exists() else {"镜头": []}
        查("适配 素材并答案：出带入出点的制作单，出点超出素材长度的自动收回", r.returncode == 0 and [(m["起"], m["止"]) for m in 单["镜头"]] == [(0, 3), (3, 7), (7, 11), (11, 15)] and 单["镜头"][3]["出点"] <= 4, r.stdout[-300:] + r.stderr[-300:])
        粗 = 目 / "粗.mp4"; r = 跑("roughcut.py", 单f, "--出", 粗); 查("粗剪 照制作单把素材剪成一条片", r.returncode == 0 and 粗.exists(), r.stderr[-300:])
        r = 跑("verify.py", 粗, 单f); 查("粗剪出来的片和制作单对得上", r.returncode == 0 and "量到 4 个镜头" in r.stdout, r.stdout[-400:])
        r = 跑("roughcut.py", 目 / "想法" / "版A.json", "--出", 目 / "x.mp4"); 查("粗剪 拿没有素材的稿去剪要说人话", r.returncode != 0 and "Traceback" not in r.stderr)
r = 跑("build.py"); 查("结构库每一条都合格式", r.returncode == 0, r.stdout[-300:])
# 读坏文件、空值、模型答案里的杂字
with tempfile.TemporaryDirectory() as 目:
    目 = pathlib.Path(目); 坏f = 目 / "坏.json"; 坏f.write_text('{"秒": 60,}', encoding="utf-8")
    for 程 in ("check.py", "plan.py", "verify.py", "blindread.py"):
        r = 跑(程, 坏f) if 程 != "verify.py" else 跑(程, 目 / "没有.mp4", 坏f)
        if 程 != "verify.py" or shutil.which("ffmpeg"): 查(f"{程} 读到不合法的 JSON 说人话，不甩报错堆栈", r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-200:])
    稿f = 目 / "空.json"; 跑("beats.py", "C1", "--秒", "60", "--出", 稿f); 稿 = json.loads(稿f.read_text(encoding="utf-8"))
    for b in 稿["节拍"]: b["画面"] = None; b["种"] = "捕虫网"
    稿["开头欠着"] = None; 稿f.write_text(json.dumps(稿, ensure_ascii=False), encoding="utf-8"); r = 跑("check.py", 稿f)
    查("体检 格子写成 null、种写成一个字符串也不崩，种不会被逐字拆开", "Traceback" not in r.stderr and "「捕」" not in r.stdout, r.stderr[-300:])
    from common import 取json
    查("取模型答案：前面有方括号、包着代码框都认", 取json('说明[1]：{"a":1}') == {"a": 1} and 取json('```json\n{"候选": []}\n```', dict) == {"候选": []} and 取json("[1] 备注 {坏}", list) == [1])
    import build; 错 = []; 样 = 目 / "X1.json"; 样.write_text(json.dumps({"编号": "X1", "名": "样", "一句话": "样", "种类": "加料", "推动": ["冲突"], "出处": [{"标题": "某书", "网址": "某书第三章"}]}, ensure_ascii=False), encoding="utf-8")
    build.查一条(样, 错); 查("数据检查：出处的网址一栏写的不是链接要拦", any("http" in x for x in 错), str(错))
    from teardown import 读字幕
    for 码 in ("utf-8", "utf-16", "gbk"):
        f = 目 / f"字幕{码}.srt"; f.write_bytes("1\r\n00:00:01,000 --> 00:00:03,000\r\n她推开门\r\n".encode(码))
        查(f"拆片 读 {码} 编码的字幕", 读字幕(f) == [(1, "她推开门")], str(读字幕(f)))
# 数据
sys.path.insert(0, str(此)); from common import 读库; 库 = 读库(); 骨 = [s for s in 库 if s["种类"] == "骨架"]
查(f"数据 {len(库)} 条、骨架 {len(骨)} 个，每个骨架有节拍、片长、推动", len(库) >= 137 and all(s.get("节拍") and s.get("适合片长秒") and s.get("推动") for s in 骨))
查("自测 从头到尾没读本机配置、没带外部模型命令", 净.get("PLOTREEL_NO_LOCAL") == "1" and not any(k.startswith("PLOTREEL_") and k != "PLOTREEL_NO_LOCAL" for k in 净))
print(f"\n{'全过' if not 坏 else f'{len(坏)} 项不过'}"); sys.exit(1 if 坏 else 0)
