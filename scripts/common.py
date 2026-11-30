"""共用：读结构库、词表、本机配置、高危清单、调外部模型、量视频。零依赖（量视频要 ffmpeg）。"""
import json, os, pathlib, re, subprocess, sys
for _流 in (sys.stdout, sys.stderr):      # Windows 控制台默认不是 UTF-8，打印中文会崩：统一按 UTF-8 输出
    try: _流.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError): pass
根 = pathlib.Path(__file__).resolve().parent.parent
库目录 = 根 / "data" / "structures"
类型词表 = ["戏", "口播", "无台词", "意识流", "喜剧", "广告", "悬疑", "短剧", "MV", "纪录"]
限制词表 = ["写实", "AIGC", "一个景", "无演员", "无台词", "单人"]
推动词表 = ["冲突", "意外", "欲望", "节奏情绪", "母题"]
景别词 = ["大远景", "远景", "全景", "中景", "近景", "特写", "大特写"]
运镜词 = ["固定", "推", "拉", "摇", "移", "跟", "升降", "环绕", "手持", "甩"]
切法词 = ["开场", "硬切", "匹配剪辑", "叠化", "跳切", "不切", "声音先入", "黑场", "甩切"]
音乐词 = ["无", "进", "铺", "推高", "骤停", "收"]
走势词 = ["越来越短", "越来越长", "先长后短", "先短后长", "中间最短", "均匀", "无固定"]
首帧词 = ["新出主图", "从主图派生", "从上一条真帧派生", "上一条末帧", "视频续写"]
种类词 = ["骨架", "加料", "原型"]
def 序键(编号): return (编号[0], int("".join(c for c in 编号 if c.isdigit()) or 0))
def 读库():
    列 = [json.loads(f.read_text(encoding="utf-8")) for f in 库目录.glob("*.json")]
    if not 列: sys.exit(f"结构库是空的：{库目录}")
    return sorted(列, key=lambda s: 序键(s["编号"]))
def 主推动(s): return (s.get("推动") or ["?"])[0]
def 靠节奏(s):
    """靠节奏情绪或母题推进的骨架：不讲「但是/所以」、不讲翻转、开头可以慢。"""
    return 主推动(s) in ("节奏情绪", "母题")
def 短名(名): return re.split(r"[（(]", 名)[0]
def 拆(列):
    """--类型 戏 短剧 / 戏,短剧 / 多次写 都认。"""
    return [y for x in 列 or [] for y in re.split(r"[,，、\s]+", x) if y]
def 本机():
    """本机私有配置（不随仓库发布）：local/local.json，可被环境变量盖掉。
    键：模型命令（PLOTREEL_LLM_CMD）、高危档案（PLOTREEL_RISKS）。"""
    f = 根 / "local" / "local.json"; 配 = {}
    if f.exists() and not os.environ.get("PLOTREEL_NO_LOCAL"):
        try: 配 = json.loads(f.read_text(encoding="utf-8"))
        except ValueError: print(f"local/local.json 不是合法 JSON，当它不存在", file=sys.stderr)
    if os.environ.get("PLOTREEL_LLM_CMD"): 配["模型命令"] = os.environ["PLOTREEL_LLM_CMD"]
    if os.environ.get("PLOTREEL_RISKS"): 配["高危档案"] = os.environ["PLOTREEL_RISKS"]
    return 配
def 读高危():
    """AI 生成视频容易出错的画面：data/risks.json，加上本机自己攒的（高危档案，同样格式或 {"条":[…]}）。返回 [(正则, 说明)]。"""
    出 = [(x["认"], f"{x['类']}：{x['说']}") for x in json.loads((根 / "data" / "risks.json").read_text(encoding="utf-8"))]
    外 = 本机().get("高危档案")
    if 外:
        try:
            d = json.loads(pathlib.Path(外).expanduser().read_text(encoding="utf-8")); d = d.get("条", d) if isinstance(d, dict) else d
            出 += [(x.get("认") or x.get("做法"), f"{x.get('类','')}：{x.get('说','')}（本机档案）") for x in d if (x.get("认") or x.get("做法")) and x.get("说")]
        except (OSError, ValueError) as e: print(f"本机高危档案读不了（{e}），只用内置的", file=sys.stderr)
    return 出
def 取json(文, 型=None):
    """从模型的回答里取出 JSON：外面包了代码框、前后有说明文字、文字里夹着方括号都认。
    型给 dict 或 list 时只要这一种；不给时先找对象、再找数组。"""
    文 = re.sub(r"```(?:json)?", "", 文 or "")
    try:
        d = json.loads(文)
        if 型 is None or isinstance(d, 型): return d
    except ValueError: pass
    解 = json.JSONDecoder()
    for 型们 in ([型] if 型 else [dict, list]):
        开 = "{" if 型们 is dict else "["
        for m in re.finditer(re.escape(开), 文):
            try: d, _ = 解.raw_decode(文, m.start())
            except ValueError: continue
            if isinstance(d, 型们): return d
    return None
def 读json(文件, 名="文件"):
    """读用户给的稿、制作单、拆片：读不到或不是合法 JSON 时用人话说，不甩报错堆栈。"""
    try: d = json.loads(pathlib.Path(文件).read_text(encoding="utf-8-sig"))
    except OSError: sys.exit(f"读不到{名} {文件}：看看路径对不对")
    except ValueError as e: sys.exit(f"{名} {文件} 不是合法的 JSON（第 {getattr(e, 'lineno', '?')} 行附近）：多半是手改时漏了逗号、引号或括号")
    if not isinstance(d, dict): sys.exit(f"{名} {文件} 里应该是一个 JSON 对象（{{…}}），现在是 {type(d).__name__}")
    return d
def 读答(文件, 型, 要键=()):
    """读子代理存下来的答案文件：外面包了代码框、前后有废话都认；不对就用人话说哪里不对。"""
    try: 文 = pathlib.Path(文件).read_text(encoding="utf-8")
    except OSError: sys.exit(f"读不到 {文件}")
    d = 取json(文, 型)
    if not isinstance(d, 型): sys.exit(f"{文件} 里没找到{'一个 JSON 对象' if 型 is dict else '一个 JSON 数组'}。让子代理只把 JSON 本体写进文件，不要加说明文字。")
    缺 = [k for k in 要键 if k not in d]
    if 缺: sys.exit(f"{文件} 里缺这几项：{'、'.join(缺)}。让子代理照题目把每一项都答上。")
    return d
def 问模型(提示, 图=()):
    """有配「模型命令」就调它：提示从标准输入进，图片路径放在环境变量 PLOTREEL_IMAGES（一行一个），答案从标准输出取。没配返回 None。"""
    令 = 本机().get("模型命令")
    if not 令: return None
    try:
        r = subprocess.run(令, shell=True, input=提示, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, env={**os.environ, "PLOTREEL_IMAGES": "\n".join(map(str, 图))})
        if r.returncode != 0: print(f"模型命令出错：{r.stderr[-300:]}", file=sys.stderr); return None
        return r.stdout
    except Exception as e:
        print(f"模型命令跑不起来（{type(e).__name__}: {e}）", file=sys.stderr); return None
# ---- 量视频（要 ffmpeg） ----
def 要ffmpeg():
    import shutil
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): sys.exit("这一步要 ffmpeg 和 ffprobe：先装上（macOS: brew install ffmpeg；Ubuntu: apt install ffmpeg）")
def 片长(视频):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(视频)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try: return float(r.stdout.strip())
    except ValueError: return 0.0
def 帧差(视频):
    """每一帧和前一帧差多少（ffmpeg 的 scene 分数），返回 [(秒, 分数)]。"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(视频), "-vf", "scale=320:-2,select='gte(scene,0)',metadata=print:file=-", "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit(f"ffmpeg 读不了 {视频}：{r.stderr.strip()[-300:]}")
    出, 刻 = [], None      # 逐帧配对：先看到这一帧的时间，再看到它的分数（时间可能是负的）
    for 行 in r.stdout.splitlines():
        m = re.search(r"pts_time:(-?[\d.]+)", 行)
        if m: 刻 = float(m[1]); continue
        m = re.search(r"lavfi\.scene_score=(-?[\d.]+)", 行)
        if m and 刻 is not None: 出.append((刻, float(m[1]))); 刻 = None
    return 出
def 找切点(视频, 阈值=0.08, 最短=0.4, 倍=3.0):
    """找硬切，返回切点秒数（不含 0 和结尾）。
    不用固定门槛（偏暗、同色调的片里硬切的帧差也很小，固定门槛会大量漏）：一帧算切点，要同时满足
    帧差 ≥ 阈值、比前后半秒的平常水平高出「倍」倍、是前后「最短」秒里最大的。叠化这类慢转场仍然会漏。"""
    列 = 帧差(视频); 出 = []; 尾 = 列[-1][0] if 列 else 0
    for i, (t, s) in enumerate(列):
        if s < 阈值 or t <= 最短 or t >= 尾 - 最短 - 0.3: continue      # 片头片尾的淡入淡出不算切点
        邻 = [v for u, v in 列[max(0, i - 40):i + 41] if u != t and abs(u - t) <= 0.5]
        近 = [v for u, v in 列[max(0, i - 60):i + 61] if abs(u - t) <= 最短]
        平常 = sorted(邻)[len(邻) // 2] if 邻 else 0      # 用中位数：旁边另有一刀也不会把它抬高
        if s >= 倍 * max(平常, 0.01) and s >= max(近): 出.append(round(t, 2))
    净 = []
    for t in 出:
        if not 净 or t - 净[-1] >= 最短: 净.append(t)
    return 净
def 找静音(视频, 分贝=-45, 最短=0.4):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(视频), "-af", f"silencedetect=noise={分贝}dB:d={最短}", "-vn", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "Audio:" not in r.stderr: return None
    出, 起 = [], None      # 逐条配对：一段静音先报开始、再报结束（开头可能是负的）
    for 行 in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", 行)
        if m: 起 = max(0.0, float(m[1])); continue
        m = re.search(r"silence_end: (-?[\d.]+)", 行)
        if m and 起 is not None: 出.append((round(起, 2), round(float(m[1]), 2))); 起 = None
    return 出
def 走势判(均长列, 走势):
    """均长列：按拍顺序每拍的平均单镜秒。返回 (合不合, 说明)。"""
    x = [v for v in 均长列 if v]
    if len(x) < 2 or 走势 in (None, "无固定"): return True, ""
    话 = "、".join(f"{v:.1f}" for v in x)
    好 = {"越来越短": x[-1] < x[0], "越来越长": x[-1] > x[0], "先长后短": x[0] > x[-1], "先短后长": x[0] < x[-1],
         "中间最短": len(x) >= 3 and min(x[1:-1]) <= min(x[0], x[-1]), "均匀": max(x) / min(x) <= 2}.get(走势, True)
    return 好, f"这个骨架的镜头长度该「{走势}」，现在各拍平均单镜秒是 {话}"
