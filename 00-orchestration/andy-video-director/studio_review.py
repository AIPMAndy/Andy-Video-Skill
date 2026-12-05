"""Offline, branded storyboard review. No renderer, external assets or network."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

ROLES = ("钩子", "真实证据", "核心机制", "行动入口")
GUIDANCE = {
    "钩子": "前三秒直接提出可验证的反常识观点，不问好、不放片头 Logo。",
    "真实证据": "用真实产品界面、官方来源或本人案例支撑观点；缺证据就标记，不编造。",
    "核心机制": "拆到因果机制，一次只讲一个概念；用数字或对照帮助理解。",
    "行动入口": "给观众一个具体下一步；自然连接相关开源项目或服务，不硬塞广告。",
}
CSS = """
:root{color-scheme:light;--ink:#171719;--muted:#68686f;--red:#be1625;--paper:#f5f4f2;--line:#e5e2df}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif}main{max-width:1180px;margin:auto;padding:36px 24px 52px}header{display:flex;justify-content:space-between;gap:12px;align-items:center;border-bottom:1px solid var(--line);padding-bottom:18px}.brand{font-weight:800;letter-spacing:.02em}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--red);margin-right:8px}.eyebrow{font-size:11px;letter-spacing:.17em;font-weight:700;color:var(--red);text-transform:uppercase}.mono{font:12px/1.5 ui-monospace,monospace;color:var(--muted)}h1{font-size:clamp(32px,5vw,62px);line-height:1.08;letter-spacing:-.055em;margin:24px 0 10px}h2{font-size:19px;margin:0 0 14px}p{margin:0 0 12px}.lead{color:var(--muted);max-width:700px}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:26px 0}.stat,.panel,.shot{background:white;border:1px solid var(--line);border-radius:18px}.stat{padding:16px}.stat strong{display:block;font-size:24px;letter-spacing:-.04em}.stat small,.muted{color:var(--muted)}.layout{display:grid;grid-template-columns:340px 1fr;gap:18px;align-items:start}.panel{padding:20px}.phone{position:relative;aspect-ratio:9/16;max-width:280px;margin:0 auto;background:#18181b;color:white;border-radius:22px;overflow:hidden;border:5px solid #29292d;padding:20px;display:flex;flex-direction:column;justify-content:space-between}.phone .eyebrow{color:#ffadb3}.safe{border:1px dashed #999;position:absolute;inset:8.33% 11.11% 15.625% 6.67%;pointer-events:none;border-radius:5px}.wire{border:1px solid #777;background:#27272b;border-radius:12px;text-align:center;padding:18px 6px;color:#d4d4da;font-size:12px;min-height:95px;display:grid;place-items:center}.phone h3{font-size:26px;line-height:1.2;letter-spacing:-.04em;margin:6px 0;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}.phone p{font-size:12px;margin:0}.pill{display:inline-block;background:var(--red);color:white;padding:5px 10px;border-radius:8px;font-size:12px;font-weight:700}.shots{display:grid;gap:10px}.shot{padding:18px;overflow-wrap:anywhere}.shothead{display:flex;justify-content:space-between;gap:8px;align-items:start;flex-wrap:wrap}.shothead strong{font-size:17px}.role{color:var(--red);font-weight:750}.note{font-size:13px;color:var(--muted);padding:10px 12px;background:#f7f6f5;border-radius:9px;margin-top:10px}.proof{border-left:3px solid var(--red);padding-left:10px;margin-top:10px;font-size:13px}.alert{background:#fff5f4;border:1px solid #efd0cd;border-radius:12px;padding:14px;margin:16px 0;color:#8e1721}.alert ul{padding-left:20px;margin:6px 0 0}.footer{margin-top:28px;padding-top:18px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}.footer span{display:block}.section{margin-top:18px}.shot p{margin:8px 0 0}.check{display:grid;gap:8px;font-size:13px}.check label{display:flex;align-items:start;gap:8px}.check input{accent-color:var(--red);margin-top:5px}.tiny{font-size:11px;color:var(--muted);margin-top:10px}@media(max-width:760px){main{padding:22px 14px}.layout{grid-template-columns:1fr}.stats{gap:6px}.stat{padding:12px}.stat strong{font-size:20px}.panel{padding:16px}}@media print{body{background:white}main{padding:0}.shot,.panel{break-inside:avoid}.layout{grid-template-columns:1fr}.phone{max-width:220px}}
"""


def esc(value):
    return html.escape(str(value), quote=True)


def suggested_role(index, total):
    if index == 0:
        return "钩子"
    if index == total - 1 and total >= 3:
        return "行动入口"
    return "真实证据" if index == 1 else "核心机制"


def review_html(report, editorial=None):
    """Render escaped text only. An editorial source is a note, not verified evidence."""
    editorial = editorial if isinstance(editorial, dict) else {}
    board = report.get("storyboard") or {}
    scenes = board.get("scenes") or []
    errors = report.get("errors") or []
    cards = []
    for index, scene in enumerate(scenes):
        entry = editorial.get(str(scene["id"]), {})
        entry = entry if isinstance(entry, dict) else {}
        role = entry.get("role")
        role = role if role in ROLES else suggested_role(index, len(scenes))
        source = entry.get("source")
        source = source.strip() if isinstance(source, str) else ""
        headline = entry.get("headline")
        headline = headline.strip() if isinstance(headline, str) else ""
        start = scene["estimated_start"]
        end = start + scene["estimated_seconds"]
        cards.append(f'<article class="shot"><div class="shothead"><strong><span class="role">{scene["id"]:02d} / {esc(role)}</span></strong><span class="mono">{start:.1f}–{end:.1f}s · 估计</span></div>'
                     f'<p>{esc(scene["text"])}</p>'
                     + (f'<p><b>标题建议：</b>{esc(headline)}</p>' if headline else '')
                     + f'<div class="note">{esc(GUIDANCE[role])}</div>'
                     + f'<div class="proof">证据：{esc(source) if source else "尚未登记"} · 待人工核实</div></article>')
    first = scenes[0]["text"] if scenes else "等待有效文案"
    issues = "".join(f"<li>{esc(x)}</li>" for x in errors)
    status = "素材预检通过，生成未实现" if report.get("inputs_ready") else "输入未就绪"
    duration = board.get("estimated_seconds", 0)
    warning = '<p>预估时长偏离目标超过 5 秒；先修改稿件，生成真实语音后重新对齐。</p>' if board.get("duration_warning") else ''
    check_items = ("身份与声音授权人工确认", "前三秒钩子成立且不夸张", "每个事实主张都有真实证据", "字幕安全区、术语和数字正确", "实际成片身份、口型、声音、节奏通过全片审核", "最多三轮对比，只有可见改进才保留", "AI 标识及发布许可确认")
    checks = "".join(f'<label><input type="checkbox">{esc(x)}</label>' for x in check_items)
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Andy Digital Human Studio · 星觉审片台</title><style>{CSS}</style></head><body><main>
<header><div class="brand"><span class="dot"></span>星觉 AI / ANDY STUDIO</div><div class="mono">V0.1 · OFFLINE</div></header>
<div class="eyebrow section">Digital Human Studio / Editorial desk</div><h1>不是让数字人说话。<br>是让观点被看懂。</h1><p class="lead">本人数字分身 · 本人授权声音 · 9:16 竖屏。反常识钩子、真实证据、机制解释与行动入口，以内容为中心，而不是堆特效。</p>
<div class="stats"><div class="stat"><small>目标规格</small><strong>9:16</strong><small>1080 × 1920 / 30 fps</small></div><div class="stat"><small>预估时长（非实测）</small><strong>{duration:.1f}s</strong><small>目标 {esc(board.get('target_seconds', '—'))} 秒</small></div><div class="stat"><small>本次流程外部费用</small><strong>¥0</strong><small>未发起生成请求</small></div></div>
<div class="alert"><b>{esc(status)} · 非成片</b><p>本页只是本地分镜和素材预检。未克隆声音、未生成数字人、未渲染视频。</p>{warning}{('<ul>'+issues+'</ul>') if issues else ''}</div>
<div class="layout"><aside class="panel"><h2>01 / 竖屏构图示意</h2><div class="phone"><div class="safe"></div><div><div class="eyebrow">AI 酋长 Andy / 星觉 AI</div><h3>{esc(first)}</h3></div><div class="wire">本人数字人预留区<br>尚未生成 · 非真实人物画面</div><div><span class="pill">AI 数字人演绎</span><p>字幕与行动入口预留</p></div></div><p class="tiny">虚线仅为保守安全区示意，不代表平台官方规范。红色强调、黑白灰底、清晰大字，不堆贴纸。</p><div class="section"><h2>03 / 人工终审</h2><div class="check">{checks}</div><p class="tiny">勾选仅在当前页面临时有效，不保存、不构成授权或质检证明。</p></div></aside>
<section><div class="panel"><h2>02 / 分镜审阅 · {len(scenes)} 镜</h2><p class="muted">角色标签为编辑建议，可在 brief.json 的 editorial 中逐镜覆盖。证据来源均为待核实备注；字幕必须按实测音频重新对齐。</p><div class="shots">{''.join(cards) or '<p>填写有效文案后生成分镜。</p>'}</div></div></section></div>
<footer class="footer"><span>AI 酋长 Andy · 星觉科技</span><span>官网 metaver.vip · GitHub AIPMAndy · 微信 AIPMAndy</span><span>本地私有预览 · 不上传照片、声音或文案 · 不自动发布</span></footer></main></body></html>\n'''


def export(brief_path: Path):
    import studio
    brief_path = brief_path.expanduser().resolve(strict=True)
    root = brief_path.parent
    if not (root / ".gitignore").is_file() or not (root / "assets").is_dir():
        raise ValueError("Use an initialized private studio project")
    brief = studio.load(brief_path)
    report = studio.plan(brief, root)
    target = root / "review.html"
    # Exclusive create: never overwrite existing files or follow a target symlink.
    page = review_html(report, brief.get("editorial"))
    with target.open("x", encoding="utf-8") as handle:
        handle.write(page)
    return {"status": report["status"], "review": str(target), "generation_ready": False,
            "rendered": False, "network_requests": 0, "paid_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = export(args.brief)
    except (ValueError, OSError, RuntimeError) as exc:
        print(json.dumps({"status": "error", "error": type(exc).__name__, "rendered": False}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
