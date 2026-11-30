#!/usr/bin/env python3
"""检查一份填好的节拍稿。不过的项不许往下走，改到过为止。
用法：check.py 节拍稿.json [--aigc]   退出码 0=全过，1=有不过的"""
import argparse, json, pathlib, re, sys
from common import 读库, 读高危, 读json, 靠节奏 as 是靠节奏
空话 = ["他心里", "她心里", "心里想", "心里明白", "心里五味", "心里很", "心里一", "想起", "觉得", "回忆起", "后悔", "五味杂陈", "点点滴滴", "释然", "顿悟", "下定决心", "成长", "蜕变", "意识到", "感受到", "明白了", "内心", "升华", "命运", "经历了", "陷入沉思", "百感交集", "复杂的情绪", "若有所思"]
硬接 = {"但是", "所以"}
软接 = 硬接 | {"变奏", "加快", "放慢", "停"}
def 去台词(画): return re.sub(r"[「『“\"][^」』”\"]*[」』”\"]", "", 画)
def 找空话(画):
    净 = 去台词(画); return [w for w in 空话 if w in 净]
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("稿"); p.add_argument("--aigc", action="store_true")
    a = p.parse_args()
    稿 = 读json(a.稿, "节拍稿")
    库 = {x["编号"]: x for x in 读库()}
    s = 库.get(稿.get("骨架"))
    不过, 提醒, 过 = [], [], []
    def 记(好, 名, 话=""):
        (过 if 好 else 不过).append(名 + ("" if 好 else f"：{话}"))
    if not s: sys.exit(f"稿里的骨架 {稿.get('骨架')} 库里没有")
    拍 = 稿.get("节拍") or []
    总 = 稿.get("秒")
    # 1 秒数
    坏 = []
    if not 拍: 坏.append("没有节拍")
    else:
        if 拍[0].get("起") != 0: 坏.append("第一拍不是从 0 秒开始")
        if 拍[-1].get("止") != 总: 坏.append(f"最后一拍停在 {拍[-1].get('止')} 秒，总长是 {总} 秒")
        for x, y in zip(拍, 拍[1:]):
            if x.get("止") != y.get("起"): 坏.append(f"「{x['名']}」到「{y['名']}」秒数没接上")
        for x in 拍:
            if not isinstance(x.get("起"), int) or not isinstance(x.get("止"), int) or x["止"] <= x["起"]: 坏.append(f"「{x['名']}」秒数不对")
    记(not 坏, "秒数连着、加起来等于总长", "；".join(坏))
    # 2 骨架的拍都在
    稿里 = " ".join((x.get("名") or "") for x in 拍)
    删 = {(d.get("拍") or ""): (d.get("理由") or "") for d in 稿.get("合并或删掉") or []}
    def 在删里(名): return any(名 in k or k in 名 for k in 删 if k)
    稿名 = [(x.get("名") or "") for x in 拍]
    骨名 = [b["名"] for b in s.get("节拍") or []]
    def 短(名): return re.split(r"[（(]", 名)[0]
    缺 = [n for n in 骨名 if not any(短(n) in m for m in 稿名) and not 在删里(短(n)) and not 在删里(n)]
    并 = [m for m in 稿名 if sum(短(n) in m for n in 骨名) > 1 and not any(在删里(短(n)) for n in 骨名 if 短(n) in m)]
    没理由 = [k for k, v in 删.items() if len(v) < 6]
    硬删 = [n for n in s.get("不能删") or [] if 在删里(n) or not any(n in m for m in 稿名)]
    话 = []
    if 缺: 话.append(f"少了：{'、'.join(缺)}")
    if 并: 话.append(f"「{'、'.join(并)}」把两拍并成了一拍，要在「合并或删掉」里登记")
    if 没理由: 话.append(f"删了没写理由：{'、'.join(没理由)}")
    if 硬删: 话.append(f"这个骨架不能删的拍被删了或没了：{'、'.join(硬删)}（没有它这个骨架就不成立，换骨架或把它排回来）")
    记(not 话, "骨架的每一拍都在，合并删掉的都登记了，不能删的没删", "；".join(话))
    # 3 画面具体
    坏 = []
    for x in 拍:
        画 = 去台词((x.get("画面") or ""))
        if len((x.get("画面") or "")) < 12: 坏.append(f"「{x['名']}」画面太短或没写")
        中 = [w for w in 空话 if w in 画]
        if 中: 坏.append(f"「{x['名']}」写了看不见的东西（{'、'.join(中)}），改成观众能看到的动作或画面")
    记(not 坏, "每一拍都是看得见的画面", "；".join(坏))
    # 4 开头钩子
    坏 = []
    欠 = (稿.get("开头欠着") or "")
    if len(欠) < 6 or "前三秒观众欠着" in 欠: 坏.append("没写开头欠着什么")
    if 拍 and isinstance(拍[0].get("止"), int) and 总 and 总 <= 180 and 拍[0]["止"] > max(10, 总 * 0.25):
        提醒.append(f"第一拍有 {拍[0]['止']} 秒，前三秒具体放什么要在画面里写在最前面")
    记(not 坏, "开头有钩子", "；".join(坏))
    # 5 拍与拍之间
    靠节奏 = 是靠节奏(s)
    许 = 软接 if 靠节奏 else 硬接
    坏 = [f"「{x['名']}」接上一拍写的是「{x.get('接上一拍','')}」" for x in 拍[1:] if x.get("接上一拍") not in 许]
    记(not 坏, "拍与拍之间是" + ("变化（变奏、加快、放慢、停）或但是、所以" if 靠节奏 else "但是或所以，没有「然后」"),
      "；".join(坏) + f"。只能填：{'、'.join(sorted(许))}")
    # 6 种与收
    for x in 拍:
        for k in ("种", "收"):
            if isinstance(x.get(k), str): x[k] = [x[k]] if x[k].strip() else []      # 写成了一个字符串：当成一样东西，别逐字拆开
    种过, 坏 = [], []
    for x in 拍:
        for 物 in x.get("收") or []:
            if 物 not in 种过: 坏.append(f"「{x['名']}」用上了「{物}」，前面没埋过")
        种过 += x.get("种") or []
    全收 = [物 for x in 拍 for 物 in x.get("收") or []]
    留 = 稿.get("留给下一集") or []
    没收 = [物 for 物 in 种过 if 物 not in 全收 and 物 not in 留]
    if 留 and not s.get("连载") and "短剧" not in (稿.get("类型") or []): 提醒.append(f"写了留给下一集的东西（{'、'.join(留)}），但这不是连载骨架，确认真有下一集")
    if 没收: 坏.append(f"埋了没用上：{'、'.join(没收)}")
    记(not 坏, "埋下的都用上了，用上的都埋过", "；".join(坏))
    # 7 结尾
    记(len((稿.get("结尾还了") or "")) >= 6, "结尾还了开头欠的", "没写结尾怎么还开头欠的那个问题")
    # 加料
    料 = [k for k in 稿.get("加料") or [] if 库.get(k, {}).get("种类") != "加料"]
    if 料: 不过.append(f"「加料」里的 {'、'.join(料)} 不是库里的加料编号")
    # 8 偏离
    记(bool(稿.get("偏离原想法")), "写明了偏没偏离原想法", "填「没有」或写偏在哪")
    # AIGC
    if a.aigc:
        高 = 读高危()
        for x in 拍:
            if isinstance(x.get("止"), int) and x["止"] - x["起"] > 15:
                提醒.append(f"「{x['名']}」有 {x['止']-x['起']} 秒：一条生成片通常最长 15 秒，这一拍要拆成几条，接头怎么接要先想好")
            for 式, 话 in 高:
                if re.search(式, (x.get("画面") or "")): 提醒.append(f"「{x['名']}」—{话}")
        if s.get("AI视频要注意"): 提醒.append(f"这个骨架本身（里面提到的片是调研时举的例子，不是你这条）：{s['AI视频要注意']}")
    print(f"骨架：{s['编号']} {s['名']} · {总} 秒\n")
    for x in 过: print(f"  过　{x}")
    for x in 不过: print(f"  不过　{x}")
    if 提醒:
        print("\n提醒（不拦，自己看）：")
        for x in 提醒: print(f"  · {x}")
    print(f"\n{'全过' if not 不过 else f'有 {len(不过)} 项不过，改完重跑'}（程序只查得了形式；好不好看还要人看）")
    sys.exit(1 if 不过 else 0)
if __name__ == "__main__": main()
