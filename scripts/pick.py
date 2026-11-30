#!/usr/bin/env python3
"""按片长、类型、限制，从结构库里挑三个推动方式不同的骨架，再配加料。
用法：pick.py --秒 60 --类型 无台词 [--类型 意识流] [--限制 写实] [--要意识流] [--几个 3] [--json]"""
import argparse, json, math, sys
from common import 读库, 类型词表, 限制词表, 拆, 主推动, 靠节奏
def 片长分(秒, 段):
    if not 段 or 段[0] is None or 段[1] is None: return 1, "库里没写片长"
    a, b = 段
    if a <= 秒 <= b:
        中 = math.sqrt(max(a, 1) * b); 宽 = math.log(max(b, 2) / max(a, 1)) or 1
        return 3 + max(0, 1 - abs(math.log(秒 / 中)) / 宽), f"片长正合适（{a}–{b} 秒）"
    if a / 2 <= 秒 <= b * 2: return 1, f"片长在边上（它本来是 {a}–{b} 秒），要压或要撑"
    return 0, ""
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--秒", "--seconds", dest="秒", type=int, required=True)
    p.add_argument("--类型", "--type", dest="类型", action="extend", nargs="+", default=[], help="可多个，最要紧的写第一个：" + "、".join(类型词表))
    p.add_argument("--限制", "--limit", dest="限制", action="extend", nargs="+", default=[], help="可多个：" + "、".join(限制词表))
    p.add_argument("--要意识流", "--need-mood", dest="要意识流", action="store_true", help="保证至少一个靠节奏情绪或母题推进的骨架")
    p.add_argument("--几个", "-n", dest="几个", type=int, default=3)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    a.类型, a.限制 = 拆(a.类型), 拆(a.限制)
    错 = [x for x in a.类型 if x not in 类型词表]
    if 错: sys.exit(f"类型不认识：{'、'.join(错)}。只能用：{'、'.join(类型词表)}")
    for x in a.限制:
        if x not in 限制词表: print(f"提醒：限制「{x}」程序不认识，没起作用，排的时候自己把住。程序认的：{'、'.join(限制词表)}", file=sys.stderr)
    库 = 读库()
    候选, 补位 = [], []
    for s in 库:
        if s.get("种类") != "骨架": continue
        分, 话 = 片长分(a.秒, s.get("适合片长秒"))
        if 分 == 0: continue
        if any(x in (s.get("限制冲突") or []) for x in a.限制): continue
        if "一个景" in a.限制 and s["编号"] in ("D3", "D9", "A3", "C8"): continue      # 这几个天生要换地方
        if "单人" in a.限制 and s["编号"] in ("D4", "G4", "F2"): continue
        中 = [t for t in a.类型 if t in (s.get("类型标签") or [])]
        理由 = [话] + ([f"类型对得上：{'、'.join(中)}"] if 中 else ["类型没写明对得上，是按片长补的"])
        if s["编号"].startswith("N") or not s.get("类型已校"): 分 -= 1.5; 理由.append("冷门或类型标签没人校过，用之前先读它那一条")
        每拍 = a.秒 / max(len(s.get("节拍") or [1]), 1)
        if 每拍 < 2: continue
        if 每拍 < 4: 分 -= 1.5; 理由.append(f"拍数多（{len(s['节拍'])} 拍），这个片长要合并几拍")
        (候选 if 中 or not a.类型 else 补位).append((分 + (2 + (1.5 if set(s.get('类型标签') or ['?']) <= set(a.类型) else 0.8 * len(中)) + (1 if (s.get('类型标签') or [''])[0] == a.类型[0] else 0) + (1 if s.get('常用') else 0) if 中 else 0) + (0.3 if s.get("出处") else 0), s, 理由))
    候选.sort(key=lambda x: -x[0]); 补位.sort(key=lambda x: -x[0])
    if len(候选) < a.几个: 候选 += 补位      # 类型对得上的不够，才拿只对得上片长的来补
    选, 用过 = [], set()
    if a.要意识流:
        for 项 in 候选:
            if 靠节奏(项[1]):
                选.append(项); 用过.add(主推动(项[1])); break
        else:
            print("提醒：这个片长和类型下，库里没有靠节奏情绪或母题的骨架，意识流讲法要自己补。", file=sys.stderr)
    for 项 in 候选:                      # 先挑推动方式不同的
        if len(选) >= a.几个: break
        专门 = bool(a.类型) and set(项[1].get('类型标签') or ['?']) <= set(a.类型)      # 专为这类片做的骨架，不因推动方式重复被跳过
        if 项 in 选 or (主推动(项[1]) in 用过 and not 专门): continue
        选.append(项); 用过.add(主推动(项[1]))
    for 项 in 候选:                      # 不够再补
        if len(选) >= a.几个: break
        if 项 not in 选: 选.append(项)
    def 料分(s):
        段 = s.get("适合片长秒"); 合 = bool(段 and 段[0] <= a.秒 <= 段[1])
        return (合, not s["编号"].startswith("N"), len(set(a.类型) & set(s.get("类型标签") or [])))
    加料 = [s for s in 库 if s.get("种类") == "加料" and s["编号"] not in ("A15", "A13") and (not a.类型 or set(a.类型) & set(s.get("类型标签") or []))]
    加料 = sorted([s for s in 加料 if 料分(s)[0]], key=料分, reverse=True)[:6]
    if a.json:
        print(json.dumps({"骨架": [dict(编号=s["编号"], 名=s["名"], 推动=s.get("推动"), 理由=r) for _, s, r in 选],
                          "加料": [dict(编号=s["编号"], 名=s["名"]) for s in 加料]}, ensure_ascii=False, indent=1)); return
    if not 选: sys.exit("库里没有合适的骨架：放宽类型或片长再试。")
    print(f"片长 {a.秒} 秒 · 类型 {'、'.join(a.类型) or '没说'} · 限制 {'、'.join(a.限制) or '无'}\n")
    for i, (分, s, 理由) in enumerate(选, 1):
        print(f"【{i}】{s['编号']} {s['名']}（靠{'、'.join(s.get('推动') or ['?'])}推动）")
        print(f"  是什么：{s.get('一句话','')}")
        print(f"  为什么挑它：{'；'.join(理由)}")
        if s.get("不适合"): print(f"  别用的情况：{s['不适合']}")
        if s.get("AI视频要注意"): print(f"  AI 视频要注意（里面提到的片是调研时举的例子）：{s['AI视频要注意']}")
        print(f"  下一步：beats.py {s['编号']} --秒 {a.秒}\n")
    if len({主推动(s) for _, s, _ in 选}) < len(选):
        print("提醒：这几个里有推动方式一样的，排的时候把故事拉开差别。\n")
    if 加料:
        print("可以叠上去的加料：" + "、".join(f"{s['编号']} {s['名']}" for s in 加料))
if __name__ == "__main__": main()
