#!/usr/bin/env python3
"""粗剪：照制作单里每个镜头写的「素材、入点、出点」，把素材剪出来接成一条片（要 ffmpeg）。
用法：roughcut.py 制作单.json --出 粗剪.mp4 [--宽 1280 --高 720]
只做硬切，不加转场、不调色、不配乐；它是给你看节奏和结构对不对的，不是成片。剪完可以直接：verify.py 粗剪.mp4 制作单.json"""
import argparse, json, pathlib, subprocess, sys
from common import 要ffmpeg, 读json, 片长
def 探(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    流 = json.loads(r.stdout or "{}").get("streams", [])
    画 = next((s for s in 流 if s.get("codec_type") == "video"), {})
    return 画.get("width"), 画.get("height"), any(s.get("codec_type") == "audio" for s in 流)
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("制作单"); p.add_argument("--出", "--out", dest="出", required=True); p.add_argument("--宽", "--width", dest="宽", type=int); p.add_argument("--高", "--height", dest="高", type=int)
    a = p.parse_args(); 要ffmpeg()
    单 = 读json(a.制作单, "制作单")
    镜 = 单.get("镜头") or []
    缺 = [m.get("镜号") for m in 镜 if not m.get("素材") or not isinstance(m.get("入点"), (int, float))]
    if not 镜 or 缺: sys.exit("这份制作单里有镜头没写「素材」和「入点」，剪不了" + (f"（第 {'、'.join(map(str, 缺[:8]))} 镜）" if 缺 else "") + "。粗剪只用于照素材排出来的制作单。")
    底 = pathlib.Path(a.制作单).resolve().parent      # 手写的相对路径按制作单所在目录找
    for m in 镜:
        if not pathlib.Path(m["素材"]).is_absolute() and (底 / m["素材"]).exists(): m["素材"] = str(底 / m["素材"])
    没 = [m["素材"] for m in 镜 if not pathlib.Path(m["素材"]).exists()]
    if 没: sys.exit(f"找不到素材文件：{没[0]}")
    短 = [m.get("镜号") for m in 镜 if m["入点"] + (m["止"] - m["起"]) > 片长(m["素材"]) + 0.05]
    w0, h0, _ = 探(镜[0]["素材"]); W, H = a.宽 or w0 or 1280, a.高 or h0 or 720; W -= W % 2; H -= H % 2
    令, 滤 = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], []
    for i, m in enumerate(镜):
        长 = m["止"] - m["起"]; 令 += ["-ss", f"{m['入点']:.2f}", "-t", str(长), "-i", m["素材"]]
        滤.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,tpad=stop_mode=clone:stop_duration={长},trim=duration={长},setpts=PTS-STARTPTS[v{i}]")      # 素材不够长就定格补足，画面和声音不会错位
        滤.append(f"[{i}:a]aresample=44100,apad,atrim=0:{长}[a{i}]" if 探(m["素材"])[2] else f"anullsrc=r=44100:cl=stereo,atrim=0:{长}[a{i}]")
    滤.append("".join(f"[v{i}][a{i}]" for i in range(len(镜))) + f"concat=n={len(镜)}:v=1:a=1[v][a]")
    出 = pathlib.Path(a.出); 出.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(令 + ["-filter_complex", ";".join(滤), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-c:a", "aac", str(出)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not 出.exists(): sys.exit(f"剪不出来：{r.stderr[-400:]}")
    print(f"粗剪已出：{出}（{len(镜)} 个镜头、{镜[-1]['止']} 秒，只有硬切）。对一下：python3 verify.py {出} {a.制作单}")
    if 短: print(f"提醒：第 {'、'.join(map(str, 短))} 镜的素材从入点往后不够这个镜头长，末尾用最后一帧定格补齐了。改入点，或换一条素材。")
if __name__ == "__main__": main()
