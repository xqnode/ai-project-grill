#!/usr/bin/env python3
"""Interactive single-file HTML report generator for ai-project-grill (zero external deps).

Generates ~/.project-grill/<project_name>/report.html with:
- Light/dark theme toggle (zero-FOUC init + ?theme= override + localStorage)
- Pure SVG 8-dimension engineering radar chart with interactive hover & jump
- Interview pass-rate rating & coverage summary
- Red-alert "Code Lie Detector" cards
- Two-column resume rewrite with one-click copy (file:// safe fallback)
- 3-minute authentic project pitch teleprompter script with copy button
- Interactive 3-day pre-interview rescue checklist (localStorage persisted)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import math
import os
import re
import sys
import webbrowser
from pathlib import Path
from typing import Any

DEFAULT_DIMENSION_NAMES = [
    "1. 核心 AI 链路深度",
    "2. 输出解析与工具容错",
    "3. 检索与知识落地",
    "4. 数据与记忆持久化",
    "5. 流式体验与人工确认",
    "6. 评测与可观测性",
    "7. 工程规范与安全底线",
    "8. 业务真实感与约束",
]

RADAR_SHORT_LABELS = [
    "AI链路",
    "工具容错",
    "RAG检索",
    "持久化",
    "流式/确认",
    "评测监控",
    "规范安全",
    "业务约束",
]

STATUS_DEFAULT_SCORE = {
    "通过": 88,
    "薄弱": 54,
    "缺失": 22,
    "未覆盖": 45,
    "不适用": 82,
}

STATUS_STYLE_CLASS = {
    "通过": "status-pass",
    "薄弱": "status-warn",
    "缺失": "status-fail",
    "未覆盖": "status-muted",
    "不适用": "status-na",
}

SECRET_SCRUB_PATTERNS = [
    re.compile(r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}"),
    re.compile(r"\b(?:LTAI[A-Za-z0-9]{12,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,})\b"),
    re.compile(
        r"((?:postgres(?:ql)?|mysql|mongodb|redis)(?:\+[A-Za-z0-9_-]+)?://[^:\s\"'<>]*:)([^@\s\"'<>{}$]{3,})(@)",
        re.IGNORECASE,
    ),
    re.compile(
        r"""(["']?[A-Za-z0-9_]*(?:api_key|secret_key|access_key|app_secret|db_password|jwt_secret|private_key|auth_token|password)["']?\s*[:=]\s*["'])([\x21\x23\x25\x26\x28-\x7a\x7c\x7e]{10,})(["'])""",
        re.IGNORECASE,
    ),
]


def scrub_secret_text(value: str) -> str:
    """Defense-in-depth scrub so no raw secret ever reaches report.html."""
    cleaned = value
    cleaned = SECRET_SCRUB_PATTERNS[0].sub("[已脱敏密钥]", cleaned)
    cleaned = SECRET_SCRUB_PATTERNS[1].sub("[已脱敏密钥]", cleaned)
    cleaned = SECRET_SCRUB_PATTERNS[2].sub(r"\1[已脱敏]\3", cleaned)
    cleaned = SECRET_SCRUB_PATTERNS[3].sub(r"\1[已脱敏密钥]\3", cleaned)
    return cleaned


def scrub_data(obj: Any) -> Any:
    if isinstance(obj, str):
        return scrub_secret_text(obj)
    if isinstance(obj, list):
        return [scrub_data(item) for item in obj]
    if isinstance(obj, dict):
        return {k: scrub_data(v) for k, v in obj.items()}
    return obj


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _shanghai_now_str() -> str:
    tz = datetime.timezone(datetime.timedelta(hours=8))
    return datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M")


def _safe_slug(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s\x00-\x1f]+', "-", name.strip()).strip(".-")
    if not cleaned or cleaned in {".", ".."}:
        return "project"
    return cleaned


def _stable_task_id(text: str) -> str:
    return "t_" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def _as_str_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, (list, tuple)):
        return [str(x).strip() for x in value if str(x).strip()]
    return []


def _compute_pass_rate(dims: list[dict[str, Any]]) -> int | None:
    evaluated = [d["score"] for d in dims if d.get("status") not in {"未覆盖", "不适用"}]
    if len(evaluated) < 3:
        return None
    avg = sum(evaluated) / len(evaluated)
    fail_count = sum(1 for d in dims if d.get("status") == "缺失")
    penalty = min(15, fail_count * 4)
    return max(12, min(98, round(avg - penalty)))


def _grade_summary(pass_rate: int | None, mode: str) -> str:
    if pass_rate is None:
        return "待完成 8 维体检后评级（当前仅展示专项拷打记录）"
    prefix = "压力面" if mode == "hardcore" else "标准面"
    if pass_rate >= 82:
        return f"A 级 · {prefix}高通过率（工程底座扎实）"
    if pass_rate >= 68:
        return f"B 级 · {prefix}可过一面，二面需补短板"
    if pass_rate >= 50:
        return "C 级 · 存在明显工程短板，建议补齐后再投递"
    return "D 级 · 高危拦路项较多，急需按清单止血重构"


def normalize_report_data(raw: dict[str, Any]) -> dict[str, Any]:
    data = scrub_data(raw)
    project_name = str(data.get("project_name") or "ai-project").strip()
    target_role = str(data.get("target_role") or data.get("role") or data.get("position") or "AI 应用开发岗位").strip()
    mode_raw = str(data.get("interview_mode") or "").strip().lower()
    if mode_raw in {"hardcore", "pressure", "大厂二面压力面", "架构压力面", "压力面"}:
        mode = "hardcore"
        mode_label = "架构压力面（测谎仪零容忍）"
    elif mode_raw in {"standard", "标准面", "常规工程面", "校招 / 实习标准面"}:
        mode = "standard"
        mode_label = "常规工程面"
    else:
        mode = "audit"
        mode_label = "工程体检模式"
    generated_at = str(data.get("generated_at") or _shanghai_now_str()).strip()

    raw_dims = data.get("dimensions") or []
    dims: list[dict[str, Any]] = []
    for idx in range(8):
        item = raw_dims[idx] if idx < len(raw_dims) and isinstance(raw_dims[idx], dict) else {}
        default_name = DEFAULT_DIMENSION_NAMES[idx]
        name = str(item.get("name") or default_name).strip()
        status = str(item.get("status") or "未覆盖").strip()
        if status not in STATUS_DEFAULT_SCORE:
            status = "薄弱"
        raw_score = item.get("score")
        if isinstance(raw_score, (int, float)):
            score = max(0, min(100, int(round(raw_score))))
        else:
            score = STATUS_DEFAULT_SCORE[status]
        short_label = str(item.get("short_label") or RADAR_SHORT_LABELS[idx]).strip()
        dims.append(
            {
                "index": idx + 1,
                "name": name,
                "short_label": short_label,
                "status": status,
                "score": score,
                "evidence": str(item.get("evidence") or "暂未关联代码实据").strip(),
                "risk": str(item.get("risk") or "面试深挖时可能因依据不足被扣分").strip(),
                "action": str(item.get("action") or "").strip(),
            }
        )

    pass_rate = data.get("pass_rate")
    if isinstance(pass_rate, (int, float)):
        pass_rate_int: int | None = max(0, min(100, int(round(pass_rate))))
    else:
        pass_rate_int = _compute_pass_rate(dims)
    pass_rate_display = f"{pass_rate_int}%" if pass_rate_int is not None else "—"
    grade_label = str(data.get("grade_label") or _grade_summary(pass_rate_int, mode)).strip()

    scope_raw = data.get("scope") if isinstance(data.get("scope"), dict) else {}
    reviewed = _as_str_list(scope_raw.get("reviewed") or scope_raw.get("read") or scope_raw.get("files"))
    uncovered = _as_str_list(scope_raw.get("uncovered"))

    lie_logs = []
    for item in data.get("lie_detector_logs") or []:
        if not isinstance(item, dict):
            continue
        lie_logs.append(
            {
                "round": str(item.get("round") or "L2 追问").strip(),
                "topic": str(item.get("topic") or "工程实现核查").strip(),
                "claim": str(item.get("claim") or "").strip(),
                "reality": str(item.get("reality") or "").strip(),
                "follow_up": str(item.get("follow_up") or "").strip(),
            }
        )

    resume_raw = data.get("resume") or {}
    resume = {
        "bad_example": str(resume_raw.get("bad_example") or "使用大模型 API 开发智能问答系统，支持知识库检索和工具调用。").strip(),
        "ready_bullets": [str(x).strip() for x in (resume_raw.get("ready_bullets") or []) if str(x).strip()],
        "todo_bullets": [str(x).strip() for x in (resume_raw.get("todo_bullets") or []) if str(x).strip()],
        "metric_tip": str(resume_raw.get("metric_tip") or "构造 15~20 条含边界与非法输入的离线用例，实测工具成功率与平均首字耗时后替换占位符。").strip(),
    }

    pitch_raw = data.get("pitch_3min") or {}
    segments: list[dict[str, str]] = []
    for seg in pitch_raw.get("segments") or []:
        if isinstance(seg, dict) and str(seg.get("text") or "").strip():
            segments.append(
                {
                    "label": str(seg.get("label") or "段落").strip(),
                    "duration": str(seg.get("duration") or "45s").strip(),
                    "text": str(seg.get("text") or "").strip(),
                    "anchor": str(seg.get("anchor") or "").strip(),
                }
            )
    full_pitch = str(pitch_raw.get("full_text") or "").strip()
    if not full_pitch and segments:
        full_pitch = "\n\n".join(s["text"] for s in segments)
    word_count = len(re.sub(r"\s+", "", full_pitch))

    rescue_raw = data.get("rescue_plan") or []
    rescue_plan: list[dict[str, Any]] = []
    if rescue_raw:
        for d_idx, day in enumerate(rescue_raw, start=1):
            if not isinstance(day, dict):
                continue
            items_norm = []
            for t_idx, it in enumerate(day.get("items") or [], start=1):
                if isinstance(it, str):
                    txt = it.strip()
                    items_norm.append({"id": _stable_task_id(txt), "text": txt, "ref": ""})
                elif isinstance(it, dict) and str(it.get("text") or "").strip():
                    txt = str(it.get("text")).strip()
                    items_norm.append(
                        {
                            "id": str(it.get("id") or _stable_task_id(txt)),
                            "text": txt,
                            "ref": str(it.get("ref") or "").strip(),
                        }
                    )
            if items_norm:
                rescue_plan.append(
                    {
                        "day": str(day.get("day") or f"Day {d_idx}").strip(),
                        "title": str(day.get("title") or "考前重点补救").strip(),
                        "items": items_norm,
                    }
                )
    else:
        rescue_plan = _synthesize_default_rescue_plan(dims, lie_logs)

    refs = []
    for ref in data.get("references") or []:
        if isinstance(ref, dict) and str(ref.get("url") or "").startswith("https://"):
            refs.append(
                {
                    "tag": str(ref.get("tag") or ref.get("label") or ref.get("dimension") or "延伸参考").strip(),
                    "title": str(ref.get("title") or ref.get("text") or ref.get("name") or ref.get("url")).strip(),
                    "url": str(ref.get("url")).strip(),
                }
            )

    summary_text = str(
        data.get("summary") or data.get("verdict") or data.get("overall") or data.get("conclusion")
        or "已完成本地只读扫描与工程标尺评估，请重点关注薄弱项与源码测谎仪暴露的边界盲区。"
    ).strip()

    return {
        "project_name": project_name,
        "project_slug": _safe_slug(project_name),
        "target_role": target_role,
        "interview_mode": mode,
        "mode_label": mode_label,
        "generated_at": generated_at,
        "pass_rate": pass_rate_int,
        "pass_rate_display": pass_rate_display,
        "grade_label": grade_label,
        "summary": summary_text,
        "scope": {"reviewed": reviewed, "uncovered": uncovered},
        "dimensions": dims,
        "lie_detector_logs": lie_logs,
        "resume": resume,
        "pitch_3min": {
            "duration_label": str(pitch_raw.get("duration_label") or "约 2.5~3 分钟").strip(),
            "word_count": word_count,
            "segments": segments,
            "full_text": full_pitch,
        },
        "rescue_plan": rescue_plan,
        "references": refs,
    }


def _extract_short_ref(text: str) -> str:
    m = re.findall(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9]+(?::L\d+(?:-L\d+)?)?", text)
    return " · ".join(m[:2]) if m else ""


def _synthesize_default_rescue_plan(dims: list[dict[str, Any]], lie_logs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    weak = [d for d in dims if d["status"] in {"缺失", "薄弱"}]
    day1_items = []
    for d in weak[:3]:
        txt = d["action"] or f"补齐「{d['name']}」核心兜底逻辑（{d['risk']}）"
        day1_items.append({"id": _stable_task_id(txt), "text": txt, "ref": _extract_short_ref(d["evidence"])})
    if not day1_items:
        txt = "核对环境变量模板 .env.example 与敏感配置隔离"
        day1_items = [{"id": _stable_task_id(txt), "text": txt, "ref": ""}]

    t_eval = "构造 15~20 条含边界/非法输入的本地测试集，跑出真实成功率基线"
    day2_items = [{"id": _stable_task_id(t_eval), "text": t_eval, "ref": ""}]
    for log in lie_logs[:2]:
        txt = f"消灭测谎仪翻车点：{log['topic']}（避免口述夸大未实现逻辑）"
        day2_items.append({"id": _stable_task_id(txt), "text": txt, "ref": _extract_short_ref(log["reality"])})

    t_r1 = "对照左栏可写简历逐字核对，确保每条都能指到对应函数与行号"
    t_r2 = "脱稿熟背 3 分钟口述逐字稿 2 遍，重点卡住 L2/L3 异常追问口风"
    day3_items = [
        {"id": _stable_task_id(t_r1), "text": t_r1, "ref": ""},
        {"id": _stable_task_id(t_r2), "text": t_r2, "ref": ""},
    ]
    return [
        {"day": "Day 1", "title": "止血改代码（修高危漏洞）", "items": day1_items},
        {"day": "Day 2", "title": "补实测数据与防穿帮点", "items": day2_items},
        {"day": "Day 3", "title": "回读核心代码 + 口述演练", "items": day3_items},
    ]


def build_radar_svg(dims: list[dict[str, Any]]) -> str:
    """Generate an accessible pure SVG 8-axis radar chart with exact geometry."""
    cx, cy = 250.0, 195.0
    radius = 112.0
    n = len(dims)
    rings = [20, 40, 60, 80, 100]

    def polar_xy(index: int, pct: float) -> tuple[float, float]:
        angle = -math.pi / 2 + (2 * math.pi * index / n)
        r = radius * (pct / 100.0)
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    parts: list[str] = [
        '<svg class="radar-svg" viewBox="0 0 500 390" role="img" aria-label="8 维 AI 工程能力雷达图">',
        '<defs>',
        '<radialGradient id="radarFill" cx="50%" cy="50%" r="60%">',
        '<stop offset="0%" stop-color="var(--accent)" stop-opacity="0.34" />',
        '<stop offset="100%" stop-color="var(--accent)" stop-opacity="0.12" />',
        "</radialGradient>",
        "</defs>",
    ]

    # Concentric octagonal rings
    for ring in rings:
        pts = " ".join(f"{polar_xy(i, ring)[0]:.1f},{polar_xy(i, ring)[1]:.1f}" for i in range(n))
        stroke_op = "0.28" if ring == 100 else "0.14"
        parts.append(
            f'<polygon points="{pts}" fill="none" stroke="var(--radar-grid)" stroke-opacity="{stroke_op}" stroke-width="1" />'
        )
        if ring in {40, 80}:
            mid_angle = -math.pi / 2 + math.pi / n
            r = radius * (ring / 100.0)
            lx = cx + r * math.cos(mid_angle)
            ly = cy + r * math.sin(mid_angle)
            parts.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" class="radar-scale">{ring}</text>'
            )

    # Axis spokes & outer labels
    for i, dim in enumerate(dims):
        ox, oy = polar_xy(i, 100)
        parts.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ox:.1f}" y2="{oy:.1f}" stroke="var(--radar-grid)" stroke-opacity="0.18" stroke-width="1" />'
        )
        lx, ly = polar_xy(i, 124)
        if abs(lx - cx) < 12:
            anchor = "middle"
        elif lx > cx:
            anchor = "start"
        else:
            anchor = "end"
        dy = "-6" if ly < cy - 10 else ("14" if ly > cy + 10 else "4")
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" dy="{dy}" text-anchor="{anchor}" class="radar-label">'
            f"{esc(dim['short_label'])} ({dim['score']})</text>"
        )

    # Data polygon
    poly_pts = " ".join(
        f"{polar_xy(i, d['score'])[0]:.1f},{polar_xy(i, d['score'])[1]:.1f}"
        for i, d in enumerate(dims)
    )
    parts.append(
        f'<polygon points="{poly_pts}" fill="url(#radarFill)" stroke="var(--accent)" stroke-width="2.2" stroke-linejoin="round" />'
    )

    # Interactive nodes
    for i, d in enumerate(dims):
        px, py = polar_xy(i, d["score"])
        dot_color = "var(--pass)" if d["status"] == "通过" else ("var(--fail)" if d["status"] == "缺失" else ("var(--warn)" if d["status"] == "薄弱" else "var(--accent)"))
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{dot_color}" stroke="var(--surface)" stroke-width="2" '
            f'class="radar-dot" data-dim="{i + 1}" data-name="{esc(d["name"])}" data-status="{esc(d["status"])}" data-score="{d["score"]}" />'
        )

    parts.append("</svg>")
    return "\n".join(parts)


CSS_STYLES = """
:root {
  --bg: #f4f6fa;
  --surface: #ffffff;
  --surface-alt: #f8fafc;
  --border: #e2e8f0;
  --text: #0f172a;
  --text-muted: #475569;
  --text-subtle: #64748b;
  --accent: #1d4ed8;
  --accent-soft: #eff6ff;
  --pass: #0f766e;
  --pass-soft: #f0fdfa;
  --warn: #b45309;
  --warn-soft: #fffbeb;
  --fail: #b91c1c;
  --fail-soft: #fef2f2;
  --lie-bg: #fef2f2;
  --lie-border: #fecaca;
  --lie-accent: #dc2626;
  --radar-grid: #334155;
  --header-bg: rgba(244, 246, 250, 0.88);
  --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 8px 24px rgba(15, 23, 42, 0.04);
  --mono: "JetBrains Mono", "Cascadia Code", "Fira Code", Consolas, "Courier New", monospace;
  --sans: "PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

:root[data-theme="dark"] {
  --bg: #0b0f19;
  --surface: #111827;
  --surface-alt: #162032;
  --border: #1f2a3d;
  --text: #f1f5f9;
  --text-muted: #cbd5e1;
  --text-subtle: #94a3b8;
  --accent: #60a5fa;
  --accent-soft: rgba(59, 130, 246, 0.14);
  --pass: #2dd4bf;
  --pass-soft: rgba(20, 184, 166, 0.12);
  --warn: #fbbf24;
  --warn-soft: rgba(245, 158, 11, 0.12);
  --fail: #f87171;
  --fail-soft: rgba(239, 68, 68, 0.14);
  --lie-bg: #260f16;
  --lie-border: #7f1d1d;
  --lie-accent: #f87171;
  --radar-grid: #94a3b8;
  --header-bg: rgba(11, 15, 25, 0.88);
  --shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: var(--header-bg);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.topbar-inner {
  max-width: 1220px;
  margin: 0 auto;
  padding: 10px 20px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.brand-group { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.brand-mark {
  font-family: var(--mono);
  font-weight: 700;
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 6px;
  background: var(--accent-soft);
  color: var(--accent);
  border: 1px solid var(--border);
  white-space: nowrap;
}
.project-title { font-weight: 700; font-size: 15px; white-space: nowrap; }
.meta-pill {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-muted);
  white-space: nowrap;
}
.meta-pill.hardcore {
  background: var(--fail-soft);
  color: var(--fail);
  border-color: var(--lie-border);
  font-weight: 600;
}
.actions-group { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.nav-links { display: flex; gap: 10px; margin-right: 4px; }
.nav-links a {
  font-size: 12px;
  color: var(--text-muted);
  text-decoration: none;
  padding: 4px 2px;
  white-space: nowrap;
}
.nav-links a:hover { color: var(--accent); }
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font-size: 12px;
  font-family: var(--sans);
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: border-color .15s, background .15s;
}
.btn:hover { border-color: var(--accent); }
.btn-primary {
  background: var(--accent);
  color: #ffffff;
  border-color: var(--accent);
}
:root[data-theme="dark"] .btn-primary { color: #0b0f19; font-weight: 600; }
.btn-sm { padding: 4px 10px; font-size: 12px; border-radius: 6px; }

.container { max-width: 1220px; margin: 0 auto; padding: 22px 20px 56px; }
.panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow);
  padding: 22px 24px;
  margin-bottom: 22px;
  overflow-wrap: anywhere;
}
.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 7fr) minmax(0, 5fr);
  gap: 24px;
  align-items: center;
}
.hero-grid > *, .dim-row > *, .resume-grid > *, .pitch-segments > *, .rescue-grid > *, .lie-cols > * {
  min-width: 0;
}
.score-row { display: flex; align-items: baseline; gap: 16px; flex-wrap: wrap; margin-bottom: 10px; }
.score-big {
  font-family: var(--mono);
  font-size: 48px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  color: var(--accent);
}
.grade-badge {
  font-size: 14px;
  font-weight: 600;
  padding: 5px 12px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--accent);
}
.summary-text { margin: 8px 0 16px; color: var(--text-muted); font-size: 15px; }
.stat-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 16px; }
.stat-box {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 12px;
}
.stat-num { font-family: var(--mono); font-size: 20px; font-weight: 700; }
.stat-label { font-size: 12px; color: var(--text-subtle); }
.scope-box {
  font-size: 13px;
  color: var(--text-muted);
  background: var(--surface-alt);
  border-left: 3px solid var(--accent);
  padding: 10px 14px;
  border-radius: 0 8px 8px 0;
}
.code-tag {
  display: inline-block;
  font-family: var(--mono);
  font-size: 12px;
  padding: 2px 7px;
  margin: 2px 4px 2px 0;
  border-radius: 5px;
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text);
  max-width: 100%;
  overflow-wrap: anywhere;
}
.radar-wrap { position: relative; display: flex; flex-direction: column; align-items: center; }
.radar-svg { width: 100%; max-width: 410px; height: auto; }
.radar-label { font-size: 11.5px; fill: var(--text-muted); font-weight: 500; }
.radar-scale { font-size: 9px; fill: var(--text-subtle); font-family: var(--mono); }
.radar-dot { cursor: pointer; transition: r .15s; }
.radar-dot:hover { r: 7.5; }
.radar-tooltip {
  margin-top: 2px;
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  color: var(--text-subtle);
  max-width: 100%;
  text-align: center;
  pointer-events: none;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
}
.section-title { margin: 0; font-size: 18px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
.section-sub { font-size: 13px; color: var(--text-subtle); }

.dim-list { display: flex; flex-direction: column; }
.dim-row {
  display: grid;
  grid-template-columns: 200px 92px 1fr 1fr;
  gap: 14px;
  padding: 14px 8px;
  border-bottom: 1px solid var(--border);
  align-items: start;
}
.dim-row:last-child { border-bottom: none; }
.dim-row.flash { background: var(--accent-soft); transition: background .6s; }
.dim-name { font-weight: 600; font-size: 14px; }
.dim-bar-track {
  height: 5px;
  border-radius: 3px;
  background: var(--border);
  margin-top: 6px;
  overflow: hidden;
}
.dim-bar-fill { height: 100%; border-radius: 3px; background: var(--accent); }
.status-pill {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  padding: 2px 10px;
  border-radius: 999px;
  text-align: center;
}
.status-pass { background: var(--pass-soft); color: var(--pass); }
.status-warn { background: var(--warn-soft); color: var(--warn); }
.status-fail { background: var(--fail-soft); color: var(--fail); }
.status-muted { background: var(--surface-alt); color: var(--text-subtle); border: 1px solid var(--border); }
.status-na { background: var(--surface-alt); color: var(--text-muted); }
.dim-cell { font-size: 13px; color: var(--text-muted); }
.dim-cell strong { color: var(--text); font-weight: 600; }

/* Lie Detector Red Cards */
.lie-grid { display: grid; grid-template-columns: 1fr; gap: 14px; }
.lie-card {
  background: var(--lie-bg);
  border: 1px solid var(--lie-border);
  border-left: 5px solid var(--lie-accent);
  border-radius: 10px;
  padding: 16px 18px;
}
.lie-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.lie-badge {
  font-family: var(--mono);
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
  background: var(--lie-accent);
  color: #ffffff;
}
:root[data-theme="dark"] .lie-badge { color: #0b0f19; }
.lie-topic { font-weight: 700; font-size: 15px; color: var(--fail); }
.lie-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 10px; }
.lie-box {
  background: var(--surface);
  border: 1px solid var(--lie-border);
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 13px;
}
.lie-box-label { font-size: 11px; font-weight: 700; color: var(--text-subtle); margin-bottom: 4px; }
.lie-box.reality .lie-box-label { color: var(--fail); }
.lie-fix { font-size: 13px; color: var(--text); padding-top: 6px; border-top: 1px dashed var(--lie-border); }

/* Two-Column Resume */
.bad-resume {
  background: var(--surface-alt);
  border: 1px dashed var(--border);
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 13px;
  color: var(--text-subtle);
  margin-bottom: 16px;
}
.resume-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.resume-col {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  background: var(--surface-alt);
}
.resume-col.ready { border-top: 3px solid var(--pass); }
.resume-col.todo { border-top: 3px solid var(--warn); }
.resume-col-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 12px; }
.resume-col-title { font-weight: 700; font-size: 14px; }
.bullet-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 11px 12px;
  margin-bottom: 10px;
  font-size: 13px;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}
.bullet-card > div, .check-item > div { min-width: 0; }
.bullet-card:last-child { margin-bottom: 0; }
.metric-tip {
  margin-top: 14px;
  font-size: 13px;
  color: var(--text-muted);
  padding: 10px 14px;
  border-radius: 8px;
  background: var(--accent-soft);
}

.pitch-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.pitch-segments { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.pitch-card {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
}
.pitch-meta { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; font-size: 12px; }
.pitch-time { font-family: var(--mono); color: var(--accent); font-weight: 700; }
.pitch-body { font-size: 14px; color: var(--text); margin: 0; }
.pitch-anchor { margin-top: 8px; font-size: 12px; color: var(--text-subtle); }

/* 3-Day Checklist */
.rescue-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.day-card {
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
}
.day-head { font-weight: 700; font-size: 14px; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }
.day-tag {
  font-family: var(--mono);
  font-size: 11px;
  padding: 2px 7px;
  border-radius: 5px;
  background: var(--accent-soft);
  color: var(--accent);
}
.check-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  padding: 7px 6px;
  border-radius: 6px;
  cursor: pointer;
}
.check-item:hover { background: var(--surface); }
.check-item input { margin-top: 3px; accent-color: var(--accent); cursor: pointer; }
.check-item.done span { text-decoration: line-through; color: var(--text-subtle); }

.ref-list { display: flex; flex-wrap: wrap; gap: 10px; }
.ref-link {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  max-width: 100%;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  color: var(--accent);
  text-decoration: none;
  font-size: 13px;
}
.ref-link:hover { border-color: var(--accent); }
.empty-hint {
  font-size: 13px;
  color: var(--text-subtle);
  padding: 12px 14px;
  border-radius: 8px;
  background: var(--surface-alt);
  border: 1px dashed var(--border);
}
.footer {
  text-align: center;
  font-size: 12px;
  color: var(--text-subtle);
  margin-top: 28px;
}
.toast {
  position: fixed;
  bottom: 22px;
  right: 22px;
  background: var(--text);
  color: var(--bg);
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 13px;
  opacity: 0;
  transform: translateY(10px);
  transition: opacity .2s, transform .2s;
  pointer-events: none;
  z-index: 60;
}
.toast.show { opacity: 1; transform: translateY(0); }

@media (max-width: 900px) {
  .container { padding: 14px 12px 40px; }
  .panel { padding: 16px 14px; margin-bottom: 16px; }
  .hero-grid, .lie-cols, .resume-grid, .pitch-segments, .rescue-grid { grid-template-columns: minmax(0, 1fr); }
  .dim-row { grid-template-columns: minmax(0, 1fr); gap: 6px; padding: 12px 2px; }
  .stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .nav-links { display: none; }
}
@media print {
  .topbar, .btn, .toast { display: none !important; }
  .panel { box-shadow: none; break-inside: avoid; }
}
"""

JS_SCRIPT = """
(function () {
  var root = document.documentElement;
  var slug = document.body.getAttribute('data-project-slug') || 'default';
  var themeBtn = document.getElementById('theme-toggle');
  var themeLabel = document.getElementById('theme-label');

  function syncThemeButton() {
    var cur = root.getAttribute('data-theme') || 'light';
    if (themeLabel) themeLabel.textContent = cur === 'dark' ? '切换亮色' : '切换暗色';
  }
  syncThemeButton();

  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var cur = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', cur);
      try { localStorage.setItem('pg-theme', cur); } catch (e) {}
      syncThemeButton();
    });
  }

  var toastEl = document.getElementById('toast');
  var toastTimer = null;
  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 1800);
  }

  function copyText(text, btn) {
    function markDone() {
      showToast('已复制到剪贴板');
      if (btn) {
        var old = btn.textContent;
        btn.textContent = '✓ 已复制';
        setTimeout(function () { btn.textContent = old; }, 1400);
      }
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(markDone).catch(function () { fallbackCopy(text, markDone); });
    } else {
      fallbackCopy(text, markDone);
    }
  }

  function fallbackCopy(text, onDone) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); onDone(); } catch (e) { showToast('复制失败，请手动选中'); }
    document.body.removeChild(ta);
  }

  document.querySelectorAll('[data-copy-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var sel = btn.getAttribute('data-copy-target');
      var target = document.getElementById(sel);
      if (target) copyText(target.textContent.trim(), btn);
    });
  });

  document.querySelectorAll('[data-copy-text]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      copyText(btn.getAttribute('data-copy-text') || '', btn);
    });
  });

  // Radar dot hover tooltip & jump
  var tip = document.getElementById('radar-tip');
  document.querySelectorAll('.radar-dot').forEach(function (dot) {
    dot.addEventListener('mouseenter', function () {
      if (tip) {
        tip.textContent = dot.getAttribute('data-name') + ' · ' + dot.getAttribute('data-status') + ' (' + dot.getAttribute('data-score') + '分)';
      }
    });
    dot.addEventListener('click', function () {
      var id = 'dim-' + dot.getAttribute('data-dim');
      var row = document.getElementById(id);
      if (row) {
        row.scrollIntoView({ behavior: 'smooth', block: 'center' });
        row.classList.add('flash');
        setTimeout(function () { row.classList.remove('flash'); }, 900);
      }
    });
  });

  // 3-Day Rescue Checklist Persistence
  var storageKey = 'pg-rescue-' + slug;
  var savedState = {};
  try { savedState = JSON.parse(localStorage.getItem(storageKey) || '{}'); } catch (e) { savedState = {}; }
  var checkboxes = Array.prototype.slice.call(document.querySelectorAll('.rescue-check'));
  var progressEl = document.getElementById('rescue-progress');

  function updateProgress() {
    var done = checkboxes.filter(function (cb) { return cb.checked; }).length;
    if (progressEl) progressEl.textContent = '已完成 ' + done + ' / ' + checkboxes.length + ' 项';
  }

  checkboxes.forEach(function (cb) {
    var id = cb.getAttribute('data-task-id');
    if (savedState[id]) {
      cb.checked = true;
      cb.closest('.check-item').classList.add('done');
    }
    cb.addEventListener('change', function () {
      savedState[id] = cb.checked;
      cb.closest('.check-item').classList.toggle('done', cb.checked);
      try { localStorage.setItem(storageKey, JSON.stringify(savedState)); } catch (e) {}
      updateProgress();
    });
  });
  updateProgress();
})();
"""


def render_html(raw_data: dict[str, Any]) -> str:
    d = normalize_report_data(raw_data)
    dims = d["dimensions"]
    pass_cnt = sum(1 for x in dims if x["status"] == "通过")
    warn_cnt = sum(1 for x in dims if x["status"] == "薄弱")
    fail_cnt = sum(1 for x in dims if x["status"] == "缺失")
    other_cnt = 8 - pass_cnt - warn_cnt - fail_cnt

    reviewed_tags = " ".join(f'<span class="code-tag">{esc(p)}</span>' for p in d["scope"]["reviewed"]) or "核心源码目录"
    uncovered_text = "、".join(d["scope"]["uncovered"]) if d["scope"]["uncovered"] else "无"

    dim_rows_html = []
    for item in dims:
        cls = STATUS_STYLE_CLASS.get(item["status"], "status-muted")
        action_line = f'<div><strong>补救：</strong>{esc(item["action"])}</div>' if item["action"] else ""
        dim_rows_html.append(
            f'<div class="dim-row" id="dim-{item["index"]}">'
            f'  <div><div class="dim-name">{esc(item["name"])}</div>'
            f'    <div class="dim-bar-track"><div class="dim-bar-fill" style="width:{item["score"]}%"></div></div></div>'
            f'  <div><span class="status-pill {cls}">{esc(item["status"])}</span></div>'
            f'  <div class="dim-cell"><strong>实据：</strong>{esc(item["evidence"])}</div>'
            f'  <div class="dim-cell"><div><strong>风险：</strong>{esc(item["risk"])}</div>{action_line}</div>'
            f'</div>'
        )

    if d["lie_detector_logs"]:
        lie_cards = []
        for log in d["lie_detector_logs"]:
            lie_cards.append(
                f'<div class="lie-card">'
                f'  <div class="lie-head"><span class="lie-badge">{esc(log["round"])}</span><span class="lie-topic">{esc(log["topic"])}</span></div>'
                f'  <div class="lie-cols">'
                f'    <div class="lie-box"><div class="lie-box-label">候选人口述说法</div><div>{esc(log["claim"])}</div></div>'
                f'    <div class="lie-box reality"><div class="lie-box-label">源码测谎仪打脸实据</div><div>{esc(log["reality"])}</div></div>'
                f'  </div>'
                f'  <div class="lie-fix"><strong>补洞与回读指引：</strong>{esc(log["follow_up"])}</div>'
                f'</div>'
            )
        lie_html = '<div class="lie-grid">' + "\n".join(lie_cards) + "</div>"
    else:
        lie_html = '<div class="empty-hint">本次报告尚未录入「模拟拷打测谎仪」记录；完成第 3 步面试官连环拷打后重跑本脚本即可自动嵌入翻车实录卡片。</div>'

    ready_bullets = d["resume"]["ready_bullets"]
    todo_bullets = d["resume"]["todo_bullets"]
    all_ready_text = "\n".join(f"{i}. {b}" for i, b in enumerate(ready_bullets, start=1))

    ready_cards = "\n".join(
        f'<div class="bullet-card"><div>{i}. {esc(b)}</div>'
        f'<button type="button" class="btn btn-sm" data-copy-text="{esc(b)}">复制</button></div>'
        for i, b in enumerate(ready_bullets, start=1)
    ) or '<div class="empty-hint">尚未生成简历条目，可进入阶段 B 补充。</div>'

    todo_cards = "\n".join(
        f'<div class="bullet-card"><div>{i}. {esc(b)}</div></div>'
        for i, b in enumerate(todo_bullets, start=1)
    ) or '<div class="empty-hint">暂无待补齐短板目标条目。</div>'

    pitch = d["pitch_3min"]
    if pitch["segments"]:
        seg_cards = "\n".join(
            f'<div class="pitch-card">'
            f'  <div class="pitch-meta"><strong>{esc(seg["label"])}</strong><span class="pitch-time">{esc(seg["duration"])}</span></div>'
            f'  <p class="pitch-body">{esc(seg["text"])}</p>'
            + (f'  <div class="pitch-anchor">代码支撑：{esc(seg["anchor"])}</div>' if seg["anchor"] else "")
            + "</div>"
            for seg in pitch["segments"]
        )
        pitch_html = (
            f'<div class="pitch-segments">{seg_cards}</div>'
            f'<pre id="pitch-full-text" style="display:none">{esc(pitch["full_text"])}</pre>'
        )
    elif pitch["full_text"]:
        pitch_html = f'<div class="pitch-card"><p id="pitch-full-text" class="pitch-body">{esc(pitch["full_text"])}</p></div>'
    else:
        pitch_html = '<div class="empty-hint">完成模拟拷打后将基于答稳的要点自动生成「3 分钟真实项目口述逐字稿」。</div>'

    rescue_cards = []
    for day in d["rescue_plan"]:
        items_html = "\n".join(
            f'<label class="check-item">'
            f'  <input type="checkbox" class="rescue-check" data-task-id="{esc(it["id"])}" />'
            f'  <div><span>{esc(it["text"])}</span>'
            + (f' <span class="code-tag">{esc(it["ref"])}</span>' if it["ref"] else "")
            + "</div></label>"
            for it in day["items"]
        )
        rescue_cards.append(
            f'<div class="day-card"><div class="day-head"><span class="day-tag">{esc(day["day"])}</span>{esc(day["title"])}</div>{items_html}</div>'
        )

    refs_html = ""
    if d["references"]:
        links = "\n".join(
            f'<a class="ref-link" href="{esc(r["url"])}" target="_blank" rel="noopener noreferrer">'
            f'<span>{esc(r["tag"])}</span> · <strong>{esc(r["title"])}</strong></a>'
            for r in d["references"]
        )
        refs_html = (
            '<section class="panel"><div class="section-head"><h2 class="section-title">延伸学习对照入口</h2>'
            '<span class="section-sub">对应命中短板公开题库与实战对照</span></div>'
            f'<div class="ref-list">{links}</div></section>'
        )

    has_lie = bool(d["lie_detector_logs"])
    has_resume = bool(ready_bullets or todo_bullets)
    has_pitch = bool(pitch["segments"] or pitch["full_text"])

    nav_items = ['<a href="#sec-dims">8 维体检</a>']
    if has_lie:
        nav_items.append('<a href="#sec-lie">测谎仪</a>')
    if has_resume:
        nav_items.append('<a href="#sec-resume">简历改写</a>')
    if has_pitch:
        nav_items.append('<a href="#sec-pitch">3 分钟口述</a>')
    nav_items.append('<a href="#sec-rescue">3 天抢救</a>')
    nav_html = "\n          ".join(nav_items)

    lie_section_html = (
        f"""    <section class="panel" id="sec-lie">
      <div class="section-head">
        <h2 class="section-title" style="color:var(--fail)">源码测谎仪翻车实录</h2>
        <span class="section-sub">口述方案与本地源码不一致的穿帮高危点</span>
      </div>
      {lie_html}
    </section>"""
        if has_lie
        else ""
    )

    bad_resume_html = (
        f'<div class="bad-resume"><strong>常见功能罗列写法（易一问就穿）：</strong>{esc(d["resume"]["bad_example"])}</div>'
        if d["resume"]["bad_example"]
        else ""
    )
    metric_tip_html = (
        f'<div class="metric-tip"><strong>补齐实测数据最小动作：</strong>{esc(d["resume"]["metric_tip"])}</div>'
        if d["resume"]["metric_tip"]
        else ""
    )
    resume_section_html = (
        f"""    <section class="panel" id="sec-resume">
      <div class="section-head">
        <h2 class="section-title">基于代码事实的简历条目改写</h2>
        <span class="section-sub">严格隔离「真实可写」与「待补代码」，严禁编造百分比</span>
      </div>
      {bad_resume_html}
      <div class="resume-grid">
        <div class="resume-col ready">
          <div class="resume-col-head">
            <span class="resume-col-title" style="color:var(--pass)">一、当前代码真实可写条目</span>
            {"<button type='button' class='btn btn-sm btn-primary' data-copy-target='resume-ready-all'>一键复制全部可写</button>" if ready_bullets else ""}
          </div>
          <pre id="resume-ready-all" style="display:none">{esc(all_ready_text)}</pre>
          {ready_cards}
        </div>
        <div class="resume-col todo">
          <div class="resume-col-head">
            <span class="resume-col-title" style="color:var(--warn)">二、补齐短板后才可写（禁直接照抄）</span>
          </div>
          {todo_cards}
        </div>
      </div>
      {metric_tip_html}
    </section>"""
        if has_resume
        else ""
    )

    pitch_section_html = (
        f"""    <section class="panel" id="sec-pitch">
      <div class="section-head">
        <h2 class="section-title">3 分钟真实项目介绍口述逐字稿</h2>
        <div class="pitch-actions">
          <span class="section-sub">{esc(pitch["duration_label"])} · 约 {pitch["word_count"]} 字（仅含代码已实现与已答稳要点）</span>
          {"<button type='button' class='btn btn-sm btn-primary' data-copy-target='pitch-full-text'>一键复制完整逐字稿</button>" if pitch["full_text"] else ""}
        </div>
      </div>
      {pitch_html}
    </section>"""
        if has_pitch
        else ""
    )

    pending_modules = []
    if not has_resume:
        pending_modules.append("基于代码事实的简历改写")
    if not has_lie:
        pending_modules.append("面试官 3 层拷打与源码测谎仪")
    if not has_pitch:
        pending_modules.append("3 分钟真实项目口述逐字稿")
    pending_banner_html = (
        '<div class="empty-hint" style="margin-bottom:20px">'
        f'<strong>后续可解锁模块：</strong>{" · ".join(pending_modules)}。回到对话继续推进对应环节，本报告将自动增量补全。'
        "</div>"
        if pending_modules
        else ""
    )

    mode_cls = "hardcore" if d["interview_mode"] == "hardcore" else ""
    radar_svg = build_radar_svg(dims)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(d["project_name"])} · AI 面试体检与复盘报告</title>
  <script>
    (function () {{
      try {{
        var p = new URLSearchParams(window.location.search).get('theme');
        var saved = localStorage.getItem('pg-theme');
        var sys = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
        var t = (p === 'dark' || p === 'light') ? p : (saved === 'dark' || saved === 'light' ? saved : sys);
        document.documentElement.setAttribute('data-theme', t);
      }} catch (e) {{}}
    }})();
  </script>
  <style>{CSS_STYLES}</style>
</head>
<body data-project-slug="{esc(d["project_slug"])}">
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand-group">
        <span class="brand-mark">ai-project-grill</span>
        <span class="project-title">{esc(d["project_name"])}</span>
        <span class="meta-pill">{esc(d["target_role"])}</span>
        <span class="meta-pill {mode_cls}">{esc(d["mode_label"])}</span>
      </div>
      <div class="actions-group">
        <nav class="nav-links" aria-label="快速导航">
          {nav_html}
        </nav>
        <button type="button" class="btn" id="theme-toggle"><span id="theme-label">切换暗色</span></button>
        <button type="button" class="btn" onclick="window.print()">导出 PDF</button>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="panel">
      <div class="hero-grid">
        <div>
          <div class="score-row">
            <div class="score-big">{esc(d["pass_rate_display"])}</div>
            <div class="grade-badge">{esc(d["grade_label"])}</div>
            <span class="meta-pill" title="生成时间">生成：{esc(d["generated_at"])}</span>
          </div>
          <p class="summary-text">{esc(d["summary"])}</p>
          <div class="stat-strip">
            <div class="stat-box"><div class="stat-num" style="color:var(--pass)">{pass_cnt}</div><div class="stat-label">通过维度</div></div>
            <div class="stat-box"><div class="stat-num" style="color:var(--warn)">{warn_cnt}</div><div class="stat-label">薄弱维度</div></div>
            <div class="stat-box"><div class="stat-num" style="color:var(--fail)">{fail_cnt}</div><div class="stat-label">缺失高危</div></div>
            <div class="stat-box"><div class="stat-num">{other_cnt}</div><div class="stat-label">未覆盖/不适用</div></div>
          </div>
          <div class="scope-box">
            <div><strong>已审阅范围：</strong>{reviewed_tags}</div>
            <div style="margin-top:4px"><strong>未覆盖目录：</strong>{esc(uncovered_text)}</div>
          </div>
        </div>
        <div class="radar-wrap">
          {radar_svg}
          <div class="radar-tooltip" id="radar-tip">悬停雷达顶点查看分数，点击跳转对应维度</div>
        </div>
      </div>
    </section>

    <section class="panel" id="sec-dims">
      <div class="section-head">
        <h2 class="section-title">8 维 AI 工程化体检明细</h2>
        <span class="section-sub">全部结论锚定真实文件与行号，未读目录已诚实标出</span>
      </div>
      <div class="dim-list">
        {"".join(dim_rows_html)}
      </div>
    </section>

{lie_section_html}
{resume_section_html}
{pitch_section_html}
    {pending_banner_html}
    <section class="panel" id="sec-rescue">
      <div class="section-head">
        <h2 class="section-title">考前 3 天抢救清单</h2>
        <span class="section-sub" id="rescue-progress">已完成 0 项（勾选状态自动保存在本地浏览器）</span>
      </div>
      <div class="rescue-grid">
        {"".join(rescue_cards)}
      </div>
    </section>

    {refs_html}

    <footer class="footer">
      由 ai-project-grill 在本地只读生成 · 零第三方外部资源加载 · 未修改目标仓库任何文件
    </footer>
  </main>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>
  <script>{JS_SCRIPT}</script>
</body>
</html>
"""


def build_demo_payload() -> dict[str, Any]:
    return {
        "project_name": "lab-agent",
        "target_role": "AI 应用开发工程师",
        "interview_mode": "hardcore",
        "pass_rate": 68,
        "grade_label": "B 级 · 压力面可过一面，二面需补 RAG 与评测",
        "summary": "项目已脱离纯 API 套壳，具备 LangGraph 状态机、SSE 事件流与业务预约约束；主要风险集中在整篇文档入向量库、缺无命中强拦截及 0 离线评测脚本。",
        "scope": {
            "reviewed": [
                "backend/app/services/agent_service.py",
                "backend/app/services/agent_tools.py",
                "backend/app/services/kb_service.py",
                "backend/app/api/ai.py",
                "backend/app/config.py",
                "frontend/src/api/ai.js",
            ],
            "uncovered": ["deploy/ 历史副本", "前端常规管理端表单页"],
        },
        "dimensions": [
            {"name": "1. 核心 AI 链路深度", "status": "通过", "score": 88, "evidence": "agent_service.py:L152-L160 使用 StateGraph 搭建 agent→tools→agent 状态流并设 recursion_limit=10", "risk": "同时保留旧版 ai_service.py，需说清废弃与迁移边界", "action": "清理或归档旧版 ai_service.py，统一单入口"},
            {"name": "2. 输出解析与工具容错", "status": "薄弱", "score": 62, "evidence": "agent_tools.py:L17-L106 有工具级 try/except；agent_service.py:L139 未显式设 timeout", "risk": "压力面必追问上游 LLM 慢响应与前端 auth.js:L19 裸 JSON.parse 异常", "action": "为 ChatOpenAI 增加 timeout 与重试次数限制，前端 JSON.parse 加 try/catch"},
            {"name": "3. 检索与知识落地", "status": "薄弱", "score": 44, "evidence": "kb_service.py:L42-L50 整篇 Markdown 直接入 Chroma；L88 硬编码 score < 0.5 过滤且空命中仅返空串", "risk": "二面深挖整篇 Embedding 稀释语义与无命中幻觉风险极易失分", "action": "改按二级标题/段落切分（chunk_size=400），显式返回 [未命中制度] 并强制拒答"},
            {"name": "4. 数据与记忆持久化", "status": "通过", "score": 85, "evidence": "database.py + models/ 规范定义 User/Lab/Reservation MySQL 表与外键关联", "risk": "多轮会话历史仅前端透传，未做服务端持久化会话表", "action": "补充说明当前是无状态短会话设计，若要扩展需加会话表"},
            {"name": "5. 流式体验与人工确认", "status": "通过", "score": 84, "evidence": "api/ai.py:L25-L42 完整 SSE 流式；agent_service.py:L26-L27 预约前复述参数等待用户确认", "risk": "目前人工确认靠 System Prompt 软约束，高压追问会质疑能否用 LangGraph interrupt 硬卡点", "action": "在口述中诚实定位为 Prompt 确认 + 后端待审核状态双重兜底"},
            {"name": "6. 评测与可观测性", "status": "缺失", "score": 22, "evidence": "prescan.py 确认全仓 test_file_count=0、eval_file_count=0，kb_service.py:L92 用 print 调试", "risk": "三面必挂题：无法量化证明切分/提示词修改后效果提升", "action": "补 20 条本地评测样例脚本并将 12 处 print 替换为 logging"},
            {"name": "7. 工程规范与安全底线", "status": "薄弱", "score": 52, "evidence": "backend/.env 存在但缺 .env.example；docker-compose.yml:L7 存在硬编码数据库连接密码（已脱敏）", "risk": "代码评审直接暴露交接与密钥管理隐患", "action": "补充 backend/.env.example，docker-compose.yml 改为变量注入"},
            {"name": "8. 业务真实感与约束", "status": "通过", "score": 86, "evidence": "agent_tools.py:L72-L106 严格绑定 lab_id/date/start_time 与管理员审批流", "risk": "需能讲清并发预约冲突由数据库事务/服务层如何校验", "action": "回读 reservation_service.py 时间段冲突校验逻辑"},
        ],
        "lie_detector_logs": [
            {
                "round": "L2 追问 · 穿帮警告",
                "topic": "RAG 无命中拒答与切分策略",
                "claim": "我们做了按段落切分和相似度阈值过滤，没查到资料时系统会自动触发拒答兜底，不会让大模型瞎编。",
                "reality": "kb_service.py:L42-L50 实际用 path.read_text() 把整篇 Markdown 直接入库，没有任何切分器；L88-L95 过滤掉 score < 0.5 后仅返回空字符串 \"\"，调用层未强制拦截拒答。",
                "follow_up": "真实面试切忌提前吹未实现逻辑。立即将整篇入库改为标题切分，并在 search() 返回空时返回显式标记 [NO_HIT] 配合 Prompt 强制拒答；回读 kb_service.py:L42-L95。",
            },
            {
                "round": "L2 追问 · 边界漏算",
                "topic": "高危预约写操作确认机制",
                "claim": "我们的 Agent 创建预约单采用了工作流硬中断确认机制，代码层绝对阻断未经确认的写入。",
                "reality": "agent_service.py:L152-L160 状态图只配置了 agent ↔ tools 自动循环，未调用 LangGraph interrupt()；目前主要依靠 L26-L27 提示词软约束 + 落库默认待审核状态。",
                "follow_up": "如实讲清“Prompt 参数复述确认 + 后端默认 status=0 待管理员审核”两层业务防线，若需强约束可用 LangGraph interrupt_before 改造。",
            },
        ],
        "resume": {
            "bad_example": "基于 LangGraph 和 Chroma 开发实验室智能预约 Agent，支持知识库问答、流式对话和自动预约，准确率提升 40%。",
            "ready_bullets": [
                "基于 LangGraph StateGraph 构建实验室预约智能体（agent_service.py:L152-L160），整合制度检索、开放状态查询与预约提交 5 个业务工具，配合 recursion_limit=10 控制循环上限；当前通过本地手动回归验证，[待补评测脚本后填入实测值]。",
                "设计基于 FastAPI StreamingResponse 与 astream_events 的 SSE 事件流协议（api/ai.py:L25-L42），向前端实时推送 tool_start/end 执行轨迹与增量 Token，配合 ReadableStream 分块解析消除长链路白屏等待。",
                "围绕预约业务设计“Prompt 参数复述确认 + 后端待审核状态流转”双重防护（agent_service.py:L26-L27、agent_tools.py:L72-L106），避免 Agent 直接绕过审批流修改实验室状态。",
            ],
            "todo_bullets": [
                "[暂不可写·需先改代码] 在 kb_service.py:L42-L95 补齐标题层级切分与 [未命中] 显式拒答标记后，方可写入“分层切分 + 双层拒答兜底”条目。",
                "[暂不可写·需先改代码] 编写 20 条含空检索/冲突预约/越界提问的评测集后，方可写入“召回命中率与工具调用成功率量化指标”。",
            ],
            "metric_tip": "构造 20 条本地评测用例（含 10 条正常查询、5 条冲突预约、5 条知识库外提问），运行后记录工具成功率与平均首字延迟并替换占位符。",
        },
        "pitch_3min": {
            "duration_label": "约 2.5~3 分钟",
            "segments": [
                {
                    "label": "第 1 幕 · 业务痛点与定位",
                    "duration": "30s",
                    "text": "我做的是智能实验室预约助手，面向高校师生解决“制度规则分散难查、跨多页面筛选空闲设备再填表预约流程繁琐”的问题。技术栈采用 FastAPI + MySQL 作为业务底座，LangGraph 编排工具流，Chroma 做制度知识检索，前端 Vue 3 解析流式过程。",
                    "anchor": "main.py / database.py / agent_service.py",
                },
                {
                    "label": "第 2 幕 · 核心架构与工具闭环",
                    "duration": "60s",
                    "text": "核心对话链路没有用单轮 Prompt 套壳，而是用 LangGraph StateGraph 搭了一个受控的 agent 与 tools 状态流，挂载了日期换算、制度检索、空闲实验室查询、设备查询和创建预约 5 个工具，并限制 recursion_limit 为 10 防止工具死循环。流式体验上通过 astream_events 把工具开始、结束预览和文本 Token 通过 SSE 实时推给前端。",
                    "anchor": "agent_service.py:L102-L160",
                },
                {
                    "label": "第 3 幕 · 难点取舍与安全兜底",
                    "duration": "60s",
                    "text": "预约是写库操作，最怕模型擅自下单或填错时间。我做了两层务实防护：一是在系统约束里强制先调查询工具拿到真实 ID，并在提交前必须复述实验室、日期和时段等用户明确确认；二是创建后的预约单在数据库默认进入待管理员审核状态，不会直接放行占用资源。",
                    "anchor": "agent_tools.py:L72-L106",
                },
                {
                    "label": "第 4 幕 · 当前边界与演进规划",
                    "duration": "30s",
                    "text": "实事求是地说，目前第一版为了跑通链路，知识库是整篇 Markdown 入库且主要靠人工遍历测试，缺少自动化评测基线。我现在正在补按标题切分、显式无命中拒答标记，以及一套 20 条边界用例的离线评测脚本，用改前改后的命中率对照来验证效果。",
                    "anchor": "kb_service.py:L42-L95",
                },
            ],
        },
        "references": [
            {"tag": "RAG 补救", "title": "RAG 专项题库", "url": "https://ai.codenice.cn/interview?module=rag&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
            {"tag": "评测补救", "title": "AI 评估专项题", "url": "https://ai.codenice.cn/interview?module=evaluation&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
            {"tag": "工程对照", "title": "AI Agent 全栈工程实战对照", "url": "https://ai.codenice.cn/free/campus-course-agent?utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
        ],
    }


def _default_out_path(project_name: str) -> Path:
    base = (Path.home() / ".project-grill").resolve()
    out = (base / _safe_slug(project_name) / "report.html").resolve()
    out.relative_to(base)  # Ensure path stays inside ~/.project-grill
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Render single-file interactive HTML report for ai-project-grill."
    )
    parser.add_argument("--input", "-i", help="Path to input JSON payload.")
    parser.add_argument("--stdin", action="store_true", help="Read JSON payload from stdin.")
    parser.add_argument("--out", "-o", help="Explicit output HTML path (must be outside target repo).")
    parser.add_argument("--merge", action="store_true", help="Merge new payload fields into existing ~/.project-grill/<project>/report_input.json before rendering.")
    parser.add_argument("--open", dest="open_browser", action="store_true", help="Open report.html in default browser if desktop is available.")
    parser.add_argument("--demo", action="store_true", help="Render built-in demo payload.")
    parser.add_argument("--print-schema", action="store_true", help="Print sample JSON schema for callers.")
    args = parser.parse_args()

    if args.print_schema:
        print(json.dumps(build_demo_payload(), ensure_ascii=False, indent=2))
        return 0

    if args.demo:
        payload = build_demo_payload()
    elif args.stdin:
        payload = json.loads(sys.stdin.read())
    elif args.input:
        payload = json.loads(Path(args.input).expanduser().read_text(encoding="utf-8"))
    else:
        parser.error("Provide --input <file>, --stdin, --demo, or --print-schema.")
        return 2

    project_name = str(payload.get("project_name") or "ai-project")
    out_path = Path(args.out).expanduser().resolve() if args.out else _default_out_path(project_name)
    if args.merge:
        state_path = out_path.parent / "report_input.json"
        if state_path.exists():
            try:
                existing = json.loads(state_path.read_text(encoding="utf-8"))
                if isinstance(existing, dict):
                    merged = dict(existing)
                    for k, v in payload.items():
                        if v is not None and v != "" and v != [] and v != {}:
                            merged[k] = v
                    payload = merged
            except Exception:
                pass
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    html_doc = render_html(payload)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_doc, encoding="utf-8")
    report_url = out_path.as_uri()
    opened = False
    if args.open_browser and not os.environ.get("CI") and out_path.suffix.lower() in {".html", ".htm"}:
        has_display = sys.platform in {"win32", "darwin"} or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
        if has_display:
            try:
                if sys.platform == "win32" and hasattr(os, "startfile"):
                    os.startfile(str(out_path))  # type: ignore[attr-defined]
                    opened = True
                else:
                    opened = bool(webbrowser.open(report_url))
            except Exception:
                try:
                    opened = bool(webbrowser.open(report_url))
                except Exception:
                    opened = False
    print(
        json.dumps(
            {
                "ok": True,
                "report_path": str(out_path),
                "report_url": report_url,
                "opened": opened,
                "bytes": len(html_doc.encode("utf-8")),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
