#!/usr/bin/env python3
"""给一个骨架和片长，出一份带秒数的空节拍稿（JSON），填完交给 check.py。
用法：beats.py C1 --秒 60 [--出 节拍稿.json]"""
import argparse, json, os, sys
from common import 读库, 读json
def 分秒(拍们, 总):
    """按库里的位置百分比切秒；库里没写位置的拍平分剩下的。保证整数、连续、加起来等于总秒。"""
    n = len(拍们)
    有 = all(b.get("位置") and None not in b["位置"] for b in 拍们)
    if 有:
        边 = [round(b["位置"][0] / 100 * 总) for b in 拍们] + [总]
        边[0] = 0
    else:
        边 = [round(i * 总 / n) for i in range(n)] + [总]
    for i in range(1, n + 1):                       # 每拍至少 1 秒
        if 边[i] <= 边[i - 1]: 边[i] = 边[i - 1] + 1
    if 边[-1] != 总:
        return None
    return [(边[i], 边[i + 1]) for i in range(n)]
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("编号"); p.add_argument("--秒", "--seconds", dest="秒", type=int, required=True); p.add_argument("--出", "--out", dest="出")
    p.add_argument("--照", "--like", dest="照", help="teardown.py 拆出来的参考片：照它每一拍的占比和镜头节奏排")
    a = p.parse_args(); a.编号 = a.编号.upper()
    if a.秒 < 3: sys.exit("片长至少 3 秒")
    s = next((x for x in 读库() if x["编号"] == a.编号), None)
    if not s: sys.exit(f"库里没有 {a.编号}")
    if s.get("种类") != "骨架" or not s.get("节拍"):
        sys.exit(f"{a.编号} {s['名']} 是{s.get('种类')}，排不出节拍，只能叠在骨架上。用法：{s.get('一句话','')}")
    拍们 = s["节拍"]
    提醒, 照, 参镜头 = [], None, {}
    if a.照:
        照 = 读json(a.照, "拆片")
        if not 照.get("骨架"): sys.exit("这份拆片还没并进答案（里面只有切点数据）。先让能看图的代理按题作答，再跑：python3 teardown.py 参考片 --出 拆片.json --答 答.json")
        if 照.get("骨架") != s["编号"]: sys.exit(f"参考片拆出来的是 {照.get('骨架')} {照.get('骨架名','')}，和你要排的 {s['编号']} 不是一个骨架。改排 {照.get('骨架')}，或不带 --照。")
        参 = {x["名"]: x for x in 照.get("节拍") or []}
        def 长(x):
            比 = x.get("占比")
            ok = isinstance(比, list) and len(比) == 2 and all(isinstance(v, (int, float)) for v in 比)
            return max(0.0, 比[1] - 比[0]) if ok else None
        拍们 = [dict(b, 参考片=参[b["名"]].get("这片里是什么", ""), 参长=长(参[b["名"]])) for b in 拍们 if b["名"] in 参]
        拍们 = [b for b in 拍们 if b["参长"]]
        if not 拍们: sys.exit(f"参考片的拍名和 {s['编号']} 的拍名一拍也对不上（或者都没有占比），没法照它排。重拆时让作答的人照题里给的拍名写，或不带 --照。")
        if len(拍们) < len(s["节拍"]): 提醒.append("参考片里没有这几拍，没排进来：" + "、".join(b["名"] for b in s["节拍"] if b["名"] not in {x["名"] for x in 拍们}) + "。要的话自己加回去。")
        序 = [x["名"] for x in sorted((x for x in 照.get("节拍") or [] if 长(x)), key=lambda x: x["占比"][0])]
        if [x for x in 序 if x in {b["名"] for b in 拍们}] != [b["名"] for b in 拍们]: 提醒.append(f"参考片里这几拍的先后是 {'→'.join(序)}，和骨架的顺序不一样（比如倒叙开场）。这里按骨架的顺序排，每拍只借它的长短占比。")
        总 = sum(b["参长"] for b in 拍们); 起 = 0.0
        for b in 拍们: b["位置"] = [起 / 总 * 100, (起 + b["参长"]) / 总 * 100]; 起 += b["参长"]
        参镜头 = {x["名"]: x["各镜秒"] for x in 照.get("节拍") or [] if x.get("各镜秒")}
        提醒.append(f"秒数和镜头节奏是照参考片「{照.get('来自','')}」（{照['秒']} 秒）按比例排的。它的钩子：{照.get('钩子','').rstrip('。；; ')}；留人靠：{照.get('留人靠什么','').rstrip('。；; ')}。借的是骨架和节奏，画面和故事要是你自己的。")
    秒 = 分秒(拍们, a.秒)
    if 秒 is None:
        提醒.append(f"这个骨架有 {len(拍们)} 拍，{a.秒} 秒排不下一拍一秒。照「短片怎么压」先合并：{s.get('短片怎么压','库里没写')}")
        秒 = [(None, None)] * len(拍们)
    if not 照 and not all(b.get("位置") and None not in b["位置"] for b in 拍们):
        提醒.append("这个骨架出处没给每拍的位置，下面的秒数是平分的，照每拍的「该做到」和「短片怎么压」自己调。")
    if 秒[0][0] is not None and a.秒 / len(拍们) < 3:
        提醒.append(f"平均每拍不到 3 秒，太挤。照「短片怎么压」合并几拍：{s.get('短片怎么压','库里没写')}")
    if s.get("不能删"): 提醒.append(f"不能删的拍：{'、'.join(s['不能删'])}")
    稿 = {"想法": "", "秒": a.秒, "类型": [], "感觉": "观众看完该有什么感觉（盲读会拿它对）",
         "骨架": s["编号"], "骨架名": s["名"], "加料": [],
         "开头欠着": "前三秒观众欠着什么问题（节奏情绪类写：前三秒靠什么留人）", "结尾还了": "",
         "节拍": [{"名": b["名"], "起": x, "止": y, "该做到": b.get("作用", ""),
                 "参考": (f"参考片这一拍：{b['参考片']}" if b.get("参考片") else f"{b['例子']['片']}：{b['例子']['发生了什么']}" if b.get("例子") else ""),
                 "画面": "", "接上一拍": "开头" if i == 0 else "", "种": [], "收": []}
                for i, (b, (x, y)) in enumerate(zip(拍们, 秒))],
         "合并或删掉": [], "留给下一集": [], "偏离原想法": "",
         "参考镜头": 参镜头,
         "填法": "画面写观众真能看到听到的；接上一拍只填 但是/所以（节奏情绪、母题类可填 变奏/加快/放慢/停）；种=这一拍埋下的东西，收=这一拍用上的前面埋的东西；故意留到下一集才收的，写进「留给下一集」；合并或删掉的拍写 {\"拍\": 拍名, \"理由\": …}，两拍并成一拍也要登记被并掉的那拍；秒数可以改，但要连着、加起来等于总秒。「该做到」「参考」「填法」是提示，不用改。",
         "提醒": 提醒 + ([f"常见用错：{'；'.join(s['常见用错'])}"] if s.get("常见用错") else [])}
    文 = json.dumps(稿, ensure_ascii=False, indent=1)
    if a.出:
        os.makedirs(os.path.dirname(os.path.abspath(a.出)), exist_ok=True)
        open(a.出, "w", encoding="utf-8").write(文); print(f"空稿已写到 {a.出}，填完跑：check.py {a.出}")
    else: print(文)
if __name__ == "__main__": main()
