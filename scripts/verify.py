#!/usr/bin/env python3
"""成片剪出来后，自动量它真实的切点和静音，对照制作单（或节拍稿）看：钩子、转折落在哪，节奏对不对，声音断没断。
用法：verify.py 成片.mp4 制作单.json [--阈值 0.08]     退出码 0=对得上；切点、镜头长短、静音之外，总长和计划差 1 秒以上也算对不上"""
import argparse, json, sys
from common import 读库, 读json, 片长, 找切点, 找静音, 走势判, 靠节奏, 要ffmpeg
要切 = {"硬切", "匹配剪辑", "跳切", "甩切", "黑场"}
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("视频"); p.add_argument("计划"); p.add_argument("--阈值", "--threshold", dest="阈值", type=float, default=0.08)
    a = p.parse_args(); 要ffmpeg()
    计 = 读json(a.计划, "制作单或节拍稿"); 库 = {x["编号"]: x for x in 读库()}; s = 库.get(计.get("骨架"), {})
    长 = 片长(a.视频) or sys.exit("读不出这条片的时长")
    切 = 找切点(a.视频, a.阈值); 界 = [0.0] + 切 + [round(长, 2)]
    段 = [(界[i], 界[i + 1]) for i in range(len(界) - 1)]
    if "镜头" in 计:
        拍序 = list(dict.fromkeys(m["拍"] for m in 计["镜头"]))
        拍 = [{"名": n, "起": min(m["起"] for m in 计["镜头"] if m["拍"] == n), "止": max(m["止"] for m in 计["镜头"] if m["拍"] == n),
              "进切法": next(m["进切法"] for m in 计["镜头"] if m["拍"] == n), "计划镜数": sum(m["拍"] == n for m in 计["镜头"])} for n in 拍序]
        计划切 = [(m["起"], m["进切法"], m["镜号"]) for m in 计["镜头"][1:]]
        最长计划 = max(m["止"] - m["起"] for m in 计["镜头"])
    else:
        拍 = [{"名": x["名"], "起": x["起"], "止": x["止"], "进切法": None, "计划镜数": None} for x in 计["节拍"]]; 计划切 = []; 最长计划 = None
    不过, 提醒 = [], []
    print(f"成片 {长:.1f} 秒（计划 {计['秒']} 秒）· 量到 {len(段)} 个镜头 · 平均 {长/len(段):.1f} 秒一个 · 第一次切在 {切[0] if 切 else '—'} 秒\n")
    if abs(长 - 计["秒"]) > 1: 不过.append(f"总长差了 {长-计['秒']:+.1f} 秒")
    均 = []
    print("  拍　　　　计划　　　实际镜头数/均长　这一拍开头最近的真切点")
    for x in 拍:
        里 = [d for d in 段 if d[0] < x["止"] - 0.2 and d[1] > x["起"] + 0.2]
        均长 = sum(min(d[1], x["止"]) - max(d[0], x["起"]) for d in 里) / max(len(里), 1); 均.append(均长)
        近 = min(切, key=lambda t: abs(t - x["起"])) if 切 and x["起"] > 0 else None
        差 = f"{近} 秒（差 {近-x['起']:+.1f}）" if 近 is not None else "—"
        print(f"  {x['名'][:8]:<8} {x['起']:>3}–{x['止']:<3} 秒　{len(里)} 个 / {均长:.1f} 秒" + (f"（计划 {x['计划镜数']} 个）" if x["计划镜数"] else "") + f"　{差}")
        if x["起"] > 0 and x["进切法"] in 要切 and (近 is None or abs(近 - x["起"]) > 1.0):
            不过.append(f"「{x['名']}」计划在 {x['起']} 秒{x['进切法']}进来，片里前后 1 秒内没有切点" + (f"（最近的在 {近} 秒）" if 近 is not None else ""))
    拍头 = {x["起"] for x in 拍}
    漏 = [(t, 法, n) for t, 法, n in 计划切 if 法 in 要切 and t not in 拍头 and not any(abs(c - t) <= 1.0 for c in 切)]
    露 = [(t, n, min(切, key=lambda c: abs(c - t))) for t, 法, n in 计划切 if 法 == "不切" and any(abs(c - t) <= 1.0 for c in 切)]
    for t, n, c in 露: 不过.append(f"接头露了：第 {n} 镜计划在 {t} 秒不切（接上一条往下拍），片里 {c} 秒有一刀——两条之间没接住，或生成片自己切了")
    多 = [c for c in 切 if 计划切 and not any(abs(c - t) <= 1.0 for t, 法, _ in 计划切 if 法 != "不切") and not any(abs(c - t) <= 1.0 for t, _, _ in 露)]
    if 漏: 提醒.append("拍里面计划要切、片里没切到的：" + "、".join(f"第 {n} 镜（{t} 秒）" for t, _, n in 漏[:8]))
    if 多: 提醒.append("片里多出来、计划里没有的切点：" + "、".join(f"{c} 秒" for c in 多[:8]) + "（生成片中段自己切了一刀也会出现在这里，逐个看）")
    软 = [(t, 法) for t, 法, _ in 计划切 if 法 in ("叠化", "声音先入")]
    if 软: 提醒.append("叠化这类慢转场程序量不准，自己看一眼：" + "、".join(f"{t} 秒" for t, _ in 软))
    最 = max(段, key=lambda d: d[1] - d[0])
    话 = f"最长一段不切：{最[0]}–{最[1]} 秒，共 {最[1]-最[0]:.1f} 秒"
    if 最长计划 and 最[1] - 最[0] > 最长计划 + 2: 不过.append(话 + f"，比计划里最长的镜头（{最长计划} 秒）长出不少")
    else: 提醒.append(话)
    首 = 计.get("首镜最长秒") or s.get("首镜最长秒")
    if 首 and (切[0] if 切 else 长) > 首 + 1: (提醒 if s and 靠节奏(s) or 计.get("首镜理由") or 计.get("照了参考片") else 不过).append(f"第一个镜头到 {切[0] if 切 else 长:.1f} 秒才切，这个骨架要求 {首} 秒内就有东西抓人")
    好, 说 = 走势判(均, 计.get("节奏走势") or s.get("节奏走势"))
    if not 好 and not 计.get("节奏理由"): 不过.append(说.replace("现在", "片里量出来"))
    静 = 找静音(a.视频)
    if 静 is None: 提醒.append("这条片没有声音轨")
    else:
        许 = [c["秒"] for c in 计.get("声音") or [] if c.get("先停半拍") or c.get("音乐") in ("骤停", "无")]
        for c in 计.get("声音") or []:
            if c.get("音乐") == "骤停" and not any(起 - 1.5 <= c["秒"] <= 止 + 1.5 for 起, 止 in 静): 提醒.append(f"计划在 {c['秒']} 秒声音骤停，片里这儿没停（量的是整条混音低于 -45 分贝、持续 0.4 秒以上）")
        for 起, 止 in 静:
            if 起 < 0.3 or 止 > 长 - 0.3: continue
            (提醒 if any(abs(起 - t) <= 1.5 or abs(止 - t) <= 1.5 for t in 许) else 不过).append(f"{起}–{止} 秒没有声音" + ("（计划里这儿本来就停）" if any(abs(起 - t) <= 1.5 or abs(止 - t) <= 1.5 for t in 许) else "，计划里这儿没安排停：多半是两条之间环境声断了"))
    print()
    for x in 不过: print(f"  对不上　{x}")
    if 提醒:
        print("\n提醒（不拦，自己看）：")
        for x in 提醒: print(f"  · {x}")
    print(f"\n{'对得上' if not 不过 else f'{len(不过)} 处对不上'}（程序只量切点、长度、静音；画面里拍没拍出要的东西，还得整条看）")
    sys.exit(1 if 不过 else 0)
if __name__ == "__main__": main()
