#!/usr/bin/env python3
"""盲读：让一个不知道作者想法的读者只看节拍稿的画面，说出它读到了什么；再逐项对作者自己写的意图。
体检查的是形式，这一步查的是「我想拍的」和「稿里写出来的」对不对得上。

没配外部模型时（默认），分三步，读者和判官都交给没有上下文的子代理：
  blindread.py 稿.json --题                    打印给读者的题 → 交给子代理，答案存成 答.json
  blindread.py 稿.json --答 答.json            打印给判官的题 → 交给另一个子代理，答案存成 判.json
  blindread.py 稿.json --答 答.json --判 判.json   打印对照表；退出码 0=都对得上
配了「模型命令」（local/local.json 或环境变量 PLOTREEL_LLM_CMD）时，直接 blindread.py 稿.json 一步跑完。"""
import argparse, json, re, sys
from common import 读库, 靠节奏, 问模型, 取json, 读答, 读json
题 = ["前三秒看到什么", "看完前三秒最想知道什么", "局面在哪里翻过来（不止一次就都写，并说哪一次最要紧）", "哪里最快、哪里停下来", "结尾停在什么画面、交代了什么", "一句话讲这个故事", "看完是什么感觉",
     "看不懂或接不上的地方"]
def 出题(稿):
    拍 = "\n".join(f"{x['起']}–{x['止']} 秒：{x['画面']}" for x in 稿["节拍"])
    return f'''下面是一条 {稿["秒"]} 秒短片按时间排好的画面。你对它一无所知，只照字面读，不要替作者圆。
{拍}

只输出一个 JSON 对象，键固定为：{json.dumps(题, ensure_ascii=False)}。
前七个键各写一句话（照你读到的写；读不出来就写「读不出」）。最后一个键写数组，每项一句，指出哪两段之间接不上、哪里看不懂、哪里前后打架；没有就写空数组。不要输出别的。'''
def 判题(稿, 答, s):
    关 = s.get("不能删") or []
    作 = {"前三秒靠什么留人、欠着什么": (稿.get("开头欠着") or ""), "结尾还了什么": (稿.get("结尾还了") or ""), "想法": (稿.get("想法") or ""),
         "关键的一拍": "、".join(关) or "（骨架没指定）", "关键一拍的画面": "；".join(x["画面"] for x in 稿["节拍"] if any(n in x["名"] for n in 关))}
    感 = (稿.get("感觉") or ""); 有感 = len(感) >= 2 and "盲读会拿它对" not in 感
    if 有感: 作["想让观众有的感觉"] = 感
    第二 = ('"节奏"：这个骨架不靠翻转，靠快慢和气氛。读者感到的最快处和停下来处，是不是落在作者排的位置上（作者各拍：' + "；".join(f"{x['名']} {x['起']}–{x['止']} 秒" for x in 稿["节拍"]) + '）。读者没读出快慢变化就算对不上。') if 靠节奏(s) else '"翻转"：读者认为最要紧的那一次翻转，是不是落在作者的关键一拍上（读者列了几次的，看他说最要紧的那次；骨架没指定关键一拍就看读者有没有读出一个翻转）。'
    项 = ['"开头的钩子"：读者看完前三秒想知道的，是不是作者想让他欠着的那个问题。', 第二,
         '"结尾"：读者读到的结尾事实（停在什么画面、交代了什么），是不是作者说的结尾还了的那件事。只比事实，不管是不是用问句说的。',
         '"整个故事"：读者一句话讲的故事，是不是作者的想法。'] + (['"感觉"：读者看完的感觉，和作者想要的是不是一路的。'] if 有感 else [])
    return f'''作者写了一条短片的节拍稿，并写下了自己的意图。另有一位不知情的读者只看画面，写下了他读到的。
请逐项判断读者读到的和作者的意图对不对得上。只看意思，不看措辞。拿不准就判对不上。

作者的意图：{json.dumps(作, ensure_ascii=False)}
读者读到的：{json.dumps(答, ensure_ascii=False)}

只输出一个 JSON 数组，{len(项)} 项，每项 {{"项": …, "对得上": true或false, "差在哪": "对得上就写空串"}}，固定为：
''' + "\n".join(f"{i}. {x}" for i, x in enumerate(项, 1)) + "\n不要输出别的。"
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("稿"); p.add_argument("--题", "--question", dest="题", action="store_true"); p.add_argument("--答", "--answer", dest="答"); p.add_argument("--判", "--verdict", dest="判")
    a = p.parse_args()
    稿 = 读json(a.稿, "节拍稿")
    s = next((x for x in 读库() if x["编号"] == 稿.get("骨架")), None) or sys.exit("稿里的骨架库里没有")
    if a.题: print(出题(稿)); return
    if a.答: 答 = 读答(a.答, dict, 题)
    else:
        答 = 取json(问模型(出题(稿)), dict)
        if not isinstance(答, dict):
            sys.exit(f"没配外部模型（或它没答出来）。照三步走：\n  1) python3 blindread.py {a.稿} --题   把打印出来的题交给一个没有上下文的子代理，答案存成 答.json\n  2) python3 blindread.py {a.稿} --答 答.json")
    if a.判: 判 = 读答(a.判, list)
    else:
        判 = 取json(问模型(判题(稿, 答, s)), list)
        if not isinstance(判, list):
            print(判题(稿, 答, s))
            print(f"\n↑ 把上面这段交给另一个没有上下文的子代理，答案存成 判.json，再跑：python3 blindread.py {a.稿} --答 {a.答 or '答.json'} --判 判.json", file=sys.stderr); sys.exit(2)
    项数 = 判题(稿, 答, s).count('"对得上": true或false') and len(re.findall(r'^\d+\. ', 判题(稿, 答, s), re.M))
    if len(判) != 项数 or not all(isinstance(x, dict) and isinstance(x.get("对得上"), bool) for x in 判):
        sys.exit(f"判词不对：要正好 {项数} 项，每项有「对得上」（true 或 false）。现在是 {len(判)} 项。让判官照题目重答。")
    print("读者只看画面读到的：")
    for k in 题[:-1]: print(f"  {k}：{答.get(k, '')}")
    懂 = 答.get(题[-1]) or []
    print("\n和作者的意图逐项对：")
    坏 = 0
    for x in 判:
        好 = bool(x.get("对得上")); 坏 += not 好
        print(f"  {'对得上' if 好 else '对不上'}　{x.get('项','')}" + ("" if 好 else f"：{x.get('差在哪','')}"))
    if 懂:
        print(f"\n读者另外挑出 {len(懂)} 处看不懂或接不上（不拦；逐条看，影响主线的才改）：")
        for x in 懂[:8]: print(f"  · {x}")
        if len(懂) > 8: print(f"  · ……还有 {len(懂) - 8} 处，在答案文件里")
    print(f"\n{'都对得上，可以往下走' if not 坏 else f'{坏} 项对不上'}。" + ("改画面（不是改意图那几格去凑）；要是读者读出来的才是你真想讲的，或者开头欠的问题结尾本来就还不上，就改意图或钩子。改完重跑体检和盲读；最多改两轮，两轮还对不上就把对不上的项原样告诉用户。" if 坏 else ""))
    sys.exit(1 if 坏 else 0)
if __name__ == "__main__": main()
