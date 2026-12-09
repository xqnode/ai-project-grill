#!/usr/bin/env python3
"""Interactive single-file HTML Interview Workbench generator for ai-project-grill (zero deps).

Generates ~/.project-grill/<project_name>/report.html as a Linear-inspired crisp interactive workbench:
- Crisp white SaaS workbench default + one-click Obsidian dark mode + print-to-PDF full expansion
- Interactive Tab Workspace (Lie Detector Split Stage / 3-Day Rescue Board / L1-L3 Grill Deck / Pitch & 8-Dim Base) + All-in-One View toggle
- First-screen centerpiece: Linked Split-Screen "Resume Sheet vs. IDE Code Evidence Inspector"
  * Left pane: Realistic resume card with wavy-red bluff highlights + live toggle to Before/After diff + copy Markdown/plain text
  * Right pane: IDE-style code evidence viewer with line numbers, red-alert verdict & fix hints
- Focused 3-item Pre-Interview Rescue Board (localStorage persisted + copyable patch hints)
- L1 -> L2 -> L3 Interactive Interview Flip Cards (pitfall vs high-score answers + code line refs)
- 3-Minute Authentic Project Pitch teleprompter with timeline & structural anchors + 8-dim SVG radar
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
    "通过": "pill-pass",
    "薄弱": "pill-warn",
    "缺失": "pill-fail",
    "未覆盖": "pill-muted",
    "不适用": "pill-muted",
}

SECRET_SCRUB_PATTERNS = [
    re.compile(r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}"),
    re.compile(
        r"\b(?:LTAI[A-Za-z0-9]{12,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,})\b"
    ),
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


def highlight_phrases(text: str, phrases: list[str], tag: str, css_class: str) -> str:
    """Safely escape text first, then wrap matched phrases in semantic inline tags."""
    safe_text = esc(text)
    cleaned_phrases = sorted(
        {p.strip() for p in phrases if isinstance(p, str) and p.strip()},
        key=len,
        reverse=True,
    )
    if not cleaned_phrases:
        return safe_text
    pattern = re.compile("|".join(re.escape(esc(p)) for p in cleaned_phrases))
    return pattern.sub(lambda m: f'<{tag} class="{css_class}">{m.group(0)}</{tag}>', safe_text)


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


def _score_tone(score: int | None) -> str:
    if score is None:
        return "mid"
    if score < 45:
        return "crit"
    if score < 65:
        return "warn"
    if score < 80:
        return "mid"
    return "ok"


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
        return "待完成 8 维体检后评级"
    prefix = "压力面" if mode == "hardcore" else "标准面"
    if pass_rate >= 82:
        return f"A 级 · {prefix}高通过率"
    if pass_rate >= 68:
        return f"B 级 · 可过一面，二面需补短板"
    if pass_rate >= 50:
        return "C 级 · 一面简历能过，二面深挖极易挂"
    return "D 级 · 一面必挂红灯过多，急需先删虚词"


def _extract_short_ref(text: str) -> str:
    m = re.findall(r"[A-Za-z0-9_./-]+\.[A-Za-z0-9]+(?::L?\d+(?:-L?\d+)?)?", text)
    return " · ".join(m[:2]) if m else ""


def _synthesize_default_rescue_plan(
    dims: list[dict[str, Any]], lie_logs: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    weak = [d for d in dims if d["status"] in {"缺失", "薄弱"}]
    cards: list[dict[str, Any]] = []
    for idx, d in enumerate(weak[:3], start=1):
        txt = d["action"] or f"补齐「{d['name']}」核心兜底逻辑（{d['risk']}）"
        cards.append(
            {
                "id": _stable_task_id(txt),
                "day": f"硬伤 0{idx} · 必改",
                "title": d["name"],
                "effort": "约 2 小时",
                "interview_q": d["risk"],
                "patch_hint": txt,
                "ref": _extract_short_ref(d["evidence"]),
                "items": [{"id": _stable_task_id(txt), "text": txt, "ref": _extract_short_ref(d["evidence"])}],
            }
        )
    if not cards and lie_logs:
        for idx, log in enumerate(lie_logs[:3], start=1):
            txt = log["follow_up"] or f"消除穿帮点：{log['topic']}"
            cards.append(
                {
                    "id": _stable_task_id(txt),
                    "day": f"硬伤 0{idx} · 必改",
                    "title": log["topic"],
                    "effort": "约 2 小时",
                    "interview_q": f"针对「{log['topic']}」的真实实现追问",
                    "patch_hint": txt,
                    "ref": log.get("code_file") or _extract_short_ref(log["reality"]),
                    "items": [{"id": _stable_task_id(txt), "text": txt, "ref": log.get("code_file") or ""}],
                }
            )
    if not cards:
        txt = "核对 .env.example 模板与核心边界测试，确保简历每条都能指到真实行号"
        cards = [
            {
                "id": _stable_task_id(txt),
                "day": "硬伤 01 · 自检",
                "title": "最小工程防穿帮自检",
                "effort": "约 1 小时",
                "interview_q": "请现场打开核心模块代码讲解异常处理与验证方式",
                "patch_hint": txt,
                "ref": "",
                "items": [{"id": _stable_task_id(txt), "text": txt, "ref": ""}],
            }
        ]
    return cards


def normalize_report_data(raw: dict[str, Any]) -> dict[str, Any]:
    data = scrub_data(raw)
    project_name = str(data.get("project_name") or "ai-project").strip()
    candidate_name = str(data.get("candidate_name") or "").strip()
    target_role = str(
        data.get("target_role") or data.get("role") or data.get("position") or "AI 应用开发岗位"
    ).strip()
    mode_raw = str(data.get("interview_mode") or "").strip().lower()
    if mode_raw in {"hardcore", "pressure", "大厂二面压力面", "架构压力面", "压力面"}:
        mode = "hardcore"
        mode_label = "架构压力面"
    elif mode_raw in {"standard", "标准面", "常规工程面", "校招 / 实习标准面"}:
        mode = "standard"
        mode_label = "常规工程面"
    else:
        mode = "audit"
        mode_label = "求职通关体检"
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

    lie_logs: list[dict[str, Any]] = []
    for item in data.get("lie_detector_logs") or []:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity") or item.get("level") or "一面必挂红灯").strip()
        claim = str(item.get("claim") or "").strip()
        reality = str(item.get("reality") or "").strip()
        code_file = str(item.get("code_file") or _extract_short_ref(reality)).strip()
        lie_logs.append(
            {
                "severity": severity,
                "round": str(item.get("round") or "简历对质").strip(),
                "topic": str(item.get("topic") or "工程实现核查").strip(),
                "claim": claim,
                "bad_phrases": _as_str_list(item.get("bad_phrases")),
                "after": str(item.get("after") or "").strip(),
                "good_phrases": _as_str_list(item.get("good_phrases")),
                "reality": reality,
                "code_file": code_file,
                "code_snippet": str(item.get("code_snippet") or "").rstrip(),
                "follow_up": str(item.get("follow_up") or "").strip(),
            }
        )

    resume_raw = data.get("resume") or {}
    before_after: list[dict[str, Any]] = []
    for pair in resume_raw.get("before_after") or []:
        if not isinstance(pair, dict):
            continue
        b_txt = str(pair.get("before") or "").strip()
        a_txt = str(pair.get("after") or "").strip()
        if b_txt or a_txt:
            before_after.append(
                {
                    "tag": str(pair.get("tag") or "核心项目经历").strip(),
                    "before": b_txt,
                    "bad_phrases": _as_str_list(pair.get("bad_phrases")),
                    "after": a_txt,
                    "good_phrases": _as_str_list(pair.get("good_phrases")),
                    "evidence": str(pair.get("evidence") or "").strip(),
                }
            )
    resume = {
        "project_title": str(resume_raw.get("project_title") or project_name).strip(),
        "tech_stack": str(resume_raw.get("tech_stack") or "").strip(),
        "bad_example": str(resume_raw.get("bad_example") or "").strip(),
        "before_after": before_after,
        "ready_bullets": [str(x).strip() for x in (resume_raw.get("ready_bullets") or []) if str(x).strip()],
        "todo_bullets": [str(x).strip() for x in (resume_raw.get("todo_bullets") or []) if str(x).strip()],
        "metric_tip": str(
            resume_raw.get("metric_tip")
            or "构造 15~20 条含边界与非法输入的离线用例，实测工具成功率与平均首字耗时后替换占位符。"
        ).strip(),
    }

    # Link before_after rewrites onto lie_logs by index/overlap when lie_log.after is absent
    for idx, log in enumerate(lie_logs):
        if not log["after"] and idx < len(before_after):
            log["after"] = before_after[idx]["after"]
            log["good_phrases"] = before_after[idx]["good_phrases"]

    interview_qa: list[dict[str, str]] = []
    for qa in data.get("interview_qa") or []:
        if not isinstance(qa, dict):
            continue
        q = str(qa.get("question") or "").strip()
        if not q:
            continue
        interview_qa.append(
            {
                "level": str(qa.get("level") or "L2").strip(),
                "module": str(qa.get("module") or "核心链路").strip(),
                "question": q,
                "bad_answer": str(qa.get("bad_answer") or "").strip(),
                "good_answer": str(qa.get("good_answer") or "").strip(),
                "code_ref": str(qa.get("code_ref") or "").strip(),
            }
        )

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
            for it in day.get("items") or []:
                if isinstance(it, str) and it.strip():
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
            title = str(day.get("title") or "考前重点补救").strip()
            patch_hint = str(day.get("patch_hint") or "").rstrip()
            interview_q = str(day.get("interview_q") or "").strip()
            effort = str(day.get("effort") or "").strip()
            ref = str(day.get("ref") or "").strip()
            if not items_norm and (patch_hint or title):
                items_norm = [{"id": _stable_task_id(title + ref), "text": title, "ref": ref}]
            if items_norm:
                rescue_plan.append(
                    {
                        "id": str(day.get("id") or _stable_task_id(f"{d_idx}-{title}")),
                        "day": str(day.get("day") or f"硬伤 0{d_idx}").strip(),
                        "title": title,
                        "effort": effort,
                        "interview_q": interview_q,
                        "patch_hint": patch_hint,
                        "ref": ref,
                        "items": items_norm,
                    }
                )
    else:
        rescue_plan = _synthesize_default_rescue_plan(dims, lie_logs)

    dual_raw = data.get("dual_lens") if isinstance(data.get("dual_lens"), dict) else None
    dual_lens = None
    if dual_raw and isinstance(dual_raw.get("left"), dict) and isinstance(dual_raw.get("right"), dict):
        dual_lens = {
            "left": {
                "title": str(dual_raw["left"].get("title") or "一面简历初筛").strip(),
                "score": int(dual_raw["left"].get("score") or 0),
                "tone": str(dual_raw["left"].get("tone") or _score_tone(dual_raw["left"].get("score"))),
                "points": _as_str_list(dual_raw["left"].get("points")),
            },
            "right": {
                "title": str(dual_raw["right"].get("title") or "二面源码深挖").strip(),
                "score": int(dual_raw["right"].get("score") or 0),
                "tone": str(dual_raw["right"].get("tone") or _score_tone(dual_raw["right"].get("score"))),
                "points": _as_str_list(dual_raw["right"].get("points")),
            },
        }
    elif pass_rate_int is not None:
        left_score = min(92, max(pass_rate_int + 14, 70))
        right_score = max(18, pass_rate_int - min(16, len(lie_logs) * 5))
        dual_lens = {
            "left": {"title": "一面简历初筛", "score": left_score, "tone": _score_tone(left_score), "points": []},
            "right": {"title": "二面源码深挖", "score": right_score, "tone": _score_tone(right_score), "points": []},
        }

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
        data.get("summary")
        or data.get("verdict")
        or data.get("overall")
        or data.get("conclusion")
        or "已完成本地只读源码核验与求职标尺评估，请优先处理一面必挂红灯与 3 项最小抢救补丁。"
    ).strip()

    return {
        "project_name": project_name,
        "project_slug": _safe_slug(project_name),
        "candidate_name": candidate_name,
        "target_role": target_role,
        "interview_mode": mode,
        "mode_label": mode_label,
        "generated_at": generated_at,
        "pass_rate": pass_rate_int,
        "pass_rate_display": pass_rate_display,
        "grade_label": grade_label,
        "summary": summary_text,
        "dual_lens": dual_lens,
        "scope": {"reviewed": reviewed, "uncovered": uncovered},
        "dimensions": dims,
        "lie_detector_logs": lie_logs,
        "resume": resume,
        "interview_qa": interview_qa,
        "pitch_3min": {
            "duration_label": str(pitch_raw.get("duration_label") or "约 2.5~3 分钟").strip(),
            "word_count": word_count,
            "segments": segments,
            "full_text": full_pitch,
        },
        "rescue_plan": rescue_plan,
        "references": refs,
    }


LOGO_SVG = """<svg class="brand-logo" viewBox="0 0 128 128" width="26" height="26" fill="none" aria-hidden="true">
  <defs>
    <linearGradient id="pg-bg" x1="64" y1="6" x2="64" y2="122" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#222738"/><stop offset="100%" stop-color="#0B0E17"/>
    </linearGradient>
    <linearGradient id="pg-wave" x1="22" y1="64" x2="106" y2="64" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#34D399"/><stop offset="50%" stop-color="#FBBF24"/><stop offset="100%" stop-color="#F43F5E"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="116" height="116" rx="28" fill="url(#pg-bg)"/>
  <path d="M22 66H38L50 34L64 94L78 48L88 66H106" stroke="url(#pg-wave)" stroke-width="8.5" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def build_radar_svg(dims: list[dict[str, Any]]) -> str:
    """Pure SVG 8-axis engineering radar chart using crisp workbench indigo/emerald/rose tokens."""
    cx, cy = 220.0, 185.0
    radius = 108.0
    n = len(dims)
    rings = [25, 50, 75, 100]

    def polar_xy(index: int, pct: float) -> tuple[float, float]:
        angle = -math.pi / 2 + (2 * math.pi * index / n)
        r = radius * (pct / 100.0)
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    parts: list[str] = [
        '<svg class="radar-svg" viewBox="0 0 440 370" role="img" aria-label="8 维 AI 工程能力雷达图">',
    ]
    for ring in rings:
        pts = " ".join(f"{polar_xy(i, ring)[0]:.1f},{polar_xy(i, ring)[1]:.1f}" for i in range(n))
        parts.append(f'<polygon points="{pts}" class="radar-ring" />')
    for i, dim in enumerate(dims):
        ox, oy = polar_xy(i, 100)
        parts.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ox:.1f}" y2="{oy:.1f}" class="radar-axis" />')
        lx, ly = polar_xy(i, 126)
        anchor = "middle" if abs(lx - cx) < 10 else ("start" if lx > cx else "end")
        dy = "-4" if ly < cy - 10 else ("13" if ly > cy + 10 else "4")
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" dy="{dy}" text-anchor="{anchor}" class="radar-label">'
            f"{esc(dim['short_label'])} {dim['score']}</text>"
        )
    poly_pts = " ".join(f"{polar_xy(i, d['score'])[0]:.1f},{polar_xy(i, d['score'])[1]:.1f}" for i, d in enumerate(dims))
    parts.append(f'<polygon points="{poly_pts}" class="radar-area" />')
    for i, d in enumerate(dims):
        px, py = polar_xy(i, d["score"])
        tone = _score_tone(d["score"])
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" class="radar-dot tone-{tone}" '
            f'data-dim="{i + 1}" data-name="{esc(d["name"])}" data-status="{esc(d["status"])}" data-score="{d["score"]}" />'
        )
    parts.append("</svg>")
    return "\n".join(parts)


CSS_STYLES = """
:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-2: #f1f5f9;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --ink: #0f172a;
  --ink-2: #334155;
  --ink-3: #64748b;
  --brand: #4f46e5;
  --brand-soft: #eef2ff;
  --rose: #e11d48;
  --rose-soft: #fff1f2;
  --rose-border: #fecdd3;
  --emerald: #059669;
  --emerald-soft: #ecfdf5;
  --emerald-border: #a7f3d0;
  --amber: #d97706;
  --amber-soft: #fffbeb;
  --amber-border: #fde68a;
  --ide-bg: #0f172a;
  --ide-bar: #1e293b;
  --ide-ink: #e2e8f0;
  --ide-muted: #94a3b8;
  --ide-border: #334155;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 16px rgba(15, 23, 42, 0.06);
  --mono: ui-monospace, "JetBrains Mono", "Cascadia Code", "SF Mono", Menlo, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Inter", "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
}

:root[data-theme="dark"] {
  --bg: #090d16;
  --surface: #111827;
  --surface-2: #172033;
  --border: #1f2a40;
  --border-strong: #334155;
  --ink: #f8fafc;
  --ink-2: #cbd5e1;
  --ink-3: #94a3b8;
  --brand: #818cf8;
  --brand-soft: rgba(99, 102, 241, 0.16);
  --rose: #fb7185;
  --rose-soft: rgba(244, 63, 94, 0.14);
  --rose-border: rgba(244, 63, 94, 0.35);
  --emerald: #34d399;
  --emerald-soft: rgba(16, 185, 129, 0.14);
  --emerald-border: rgba(16, 185, 129, 0.35);
  --amber: #fbbf24;
  --amber-soft: rgba(245, 158, 11, 0.14);
  --amber-border: rgba(245, 158, 11, 0.35);
  --ide-bg: #070a12;
  --ide-bar: #111827;
  --ide-ink: #e2e8f0;
  --ide-muted: #64748b;
  --ide-border: #1f2937;
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.45);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 14.5px;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}
code {
  font-family: var(--mono);
  font-size: 0.86em;
  background: var(--surface-2);
  border: 1px solid var(--border);
  padding: 1px 5px;
  border-radius: 4px;
}

/* ---------- App Shell Topbar ---------- */
.appbar {
  position: sticky;
  top: 0;
  z-index: 50;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}
.appbar-inner {
  max-width: 1320px;
  margin: 0 auto;
  padding: 0 24px;
  min-height: 58px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.brand-cluster { display: flex; align-items: center; gap: 10px; }
.brand-logo { display: block; border-radius: 7px; flex-shrink: 0; }
.brand-name { font-family: var(--mono); font-weight: 700; font-size: 13px; color: var(--ink); letter-spacing: -0.02em; }
.brand-sep { color: var(--border-strong); }
.proj-name { font-weight: 700; font-size: 14.5px; }
.role-chip {
  font-size: 11.5px;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--surface-2);
  color: var(--ink-2);
  border: 1px solid var(--border);
}

.tabs {
  display: flex;
  align-items: center;
  gap: 4px;
  background: var(--surface-2);
  padding: 4px;
  border-radius: 10px;
  border: 1px solid var(--border);
}
.tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 7px;
  border: none;
  background: transparent;
  color: var(--ink-3);
  font-family: var(--sans);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s, color 0.15s;
}
.tab-btn:hover { color: var(--ink); }
.tab-btn.active {
  background: var(--surface);
  color: var(--ink);
  box-shadow: var(--shadow-sm);
}
.tab-badge {
  font-family: var(--mono);
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--surface-2);
  color: var(--ink-3);
}
.tab-badge.alert { background: var(--rose-soft); color: var(--rose); }

.app-actions { display: flex; align-items: center; gap: 8px; }
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 500;
  font-family: var(--sans);
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 0.15s, background 0.15s;
}
.btn:hover { border-color: var(--border-strong); background: var(--surface-2); }
.btn-primary {
  background: var(--ink);
  color: var(--bg);
  border-color: var(--ink);
  font-weight: 600;
}
.btn-primary:hover { opacity: 0.9; background: var(--ink); }
.btn-brand {
  background: var(--brand);
  color: #ffffff;
  border-color: var(--brand);
  font-weight: 600;
}
.btn-brand:hover { opacity: 0.92; background: var(--brand); }
.btn-sm { padding: 4px 10px; font-size: 12px; border-radius: 6px; }

/* ---------- Workspace Shell & Status Banner ---------- */
.shell { max-width: 1320px; margin: 0 auto; padding: 20px 24px 64px; }

.status-banner {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px 18px;
  margin-bottom: 18px;
  box-shadow: var(--shadow-sm);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}
.banner-left { flex: 1; min-width: 280px; }
.banner-top { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 5px; }
.pulse-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: var(--mono);
  font-size: 11px;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--rose-soft);
  color: var(--rose);
  border: 1px solid var(--rose-border);
}
.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--rose);
}
.lens-delta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: var(--mono);
  font-size: 12px;
  color: var(--ink-2);
  background: var(--surface-2);
  padding: 3px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
}
.lens-delta .ok { color: var(--emerald); font-weight: 700; }
.lens-delta .bad { color: var(--rose); font-weight: 700; }
.banner-verdict { margin: 0; font-size: 13.5px; color: var(--ink-2); }

.kpi-pills { display: flex; gap: 10px; flex-wrap: wrap; }
.kpi-chip {
  min-width: 92px;
  padding: 8px 12px;
  border-radius: 10px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  text-align: center;
}
.kpi-chip.danger { background: var(--rose-soft); border-color: var(--rose-border); }
.kpi-val { font-family: var(--mono); font-size: 18px; font-weight: 800; line-height: 1.1; }
.kpi-chip.danger .kpi-val { color: var(--rose); }
.kpi-lbl { font-size: 11px; color: var(--ink-3); margin-top: 3px; }

/* ---------- Tab Views ---------- */
.view-pane { display: none; }
.view-pane.active { display: block; }
body.all-views .view-pane { display: block; margin-bottom: 28px; }

.pane-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.pane-title { margin: 0; font-size: 17px; font-weight: 750; letter-spacing: -0.015em; display: flex; align-items: center; gap: 8px; }
.pane-sub { font-size: 12.5px; color: var(--ink-3); }

/* ---------- VIEW 1: Split-Screen Lie Detector Workbench ---------- */
.split-stage {
  display: grid;
  grid-template-columns: minmax(0, 1.04fr) minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}
.resume-sheet {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: var(--shadow-md);
  overflow: hidden;
}
.sheet-toolbar {
  padding: 12px 16px;
  background: var(--surface-2);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.mode-switch {
  display: inline-flex;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 2px;
}
.mode-switch button {
  border: none;
  background: transparent;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-3);
  cursor: pointer;
}
.mode-switch button.active { background: var(--ink); color: var(--bg); }

.sheet-body { padding: 18px 20px; }
.sheet-doc-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  padding-bottom: 12px;
  margin-bottom: 14px;
  border-bottom: 1.5px solid var(--border);
  flex-wrap: wrap;
}
.sheet-doc-title { font-size: 16px; font-weight: 750; }
.sheet-doc-stack { font-family: var(--mono); font-size: 11.5px; color: var(--ink-3); }

.resume-item {
  position: relative;
  border: 1.5px solid var(--border);
  border-radius: 10px;
  padding: 13px 15px;
  margin-bottom: 10px;
  background: var(--surface);
  cursor: pointer;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.12s;
}
.resume-item:last-child { margin-bottom: 0; }
.resume-item:hover { border-color: var(--border-strong); }
.resume-item.selected {
  border-color: var(--rose);
  box-shadow: 0 0 0 3px var(--rose-soft);
}
.resume-item.safe.selected {
  border-color: var(--emerald);
  box-shadow: 0 0 0 3px var(--emerald-soft);
}
.ri-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.ri-tag { font-weight: 700; font-size: 13px; color: var(--ink); }
.ri-lamp {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
}
.ri-lamp.red { background: var(--rose-soft); color: var(--rose); border: 1px solid var(--rose-border); }
.ri-lamp.green { background: var(--emerald-soft); color: var(--emerald); border: 1px solid var(--emerald-border); }
.ri-text { font-size: 13.5px; color: var(--ink-2); }
.ri-diff-after { display: none; margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--emerald-border); }
.resume-sheet.diff-mode .ri-diff-after { display: block; }
.resume-sheet.diff-mode .ri-claim-wrap { opacity: 0.72; font-size: 12.5px; }

.hl-wavy {
  background: var(--rose-soft);
  color: var(--rose);
  text-decoration: underline wavy var(--rose);
  text-underline-offset: 3px;
  padding: 0 3px;
  border-radius: 3px;
  font-weight: 600;
}
.resume-sheet.diff-mode .hl-wavy { text-decoration: line-through; }
.hl-good {
  background: var(--emerald-soft);
  color: var(--emerald);
  text-decoration: none;
  padding: 0 4px;
  border-radius: 3px;
  font-weight: 600;
}

.todo-strip {
  margin-top: 14px;
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  font-size: 12.5px;
  color: var(--ink-2);
}
.todo-strip strong { color: var(--amber); }

/* Right Pane: IDE Evidence Inspector */
.ide-inspector {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: var(--shadow-md);
  overflow: hidden;
  position: sticky;
  top: 72px;
}
.ide-chrome {
  background: var(--ide-bar);
  color: var(--ide-ink);
  padding: 10px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid var(--ide-border);
}
.ide-dots { display: flex; gap: 6px; }
.ide-dots i { width: 10px; height: 10px; border-radius: 50%; display: block; }
.ide-dots i:nth-child(1) { background: #ef4444; }
.ide-dots i:nth-child(2) { background: #f59e0b; }
.ide-dots i:nth-child(3) { background: #10b981; }
.ide-file {
  font-family: var(--mono);
  font-size: 11.5px;
  color: var(--ide-ink);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ide-badge {
  margin-left: auto;
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
  background: rgba(244, 63, 94, 0.22);
  color: #fda4af;
  white-space: nowrap;
}
.ide-code {
  margin: 0;
  padding: 16px 18px;
  background: var(--ide-bg);
  color: var(--ide-ink);
  font-family: var(--mono);
  font-size: 12.5px;
  line-height: 1.65;
  overflow-x: auto;
  border-bottom: 1px solid var(--ide-border);
}
.ide-body { padding: 16px 18px; }
.ide-verdict {
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--rose-soft);
  border: 1px solid var(--rose-border);
  margin-bottom: 12px;
}
.ide-verdict-title { font-size: 12px; font-weight: 700; color: var(--rose); margin-bottom: 4px; font-family: var(--mono); }
.ide-verdict p { margin: 0; font-size: 13.5px; color: var(--ink-2); }
.ide-rewrite {
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--emerald-soft);
  border: 1px solid var(--emerald-border);
  margin-bottom: 12px;
}
.ide-rewrite-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
.ide-rewrite-title { font-size: 12px; font-weight: 700; color: var(--emerald); font-family: var(--mono); }
.ide-rewrite p { margin: 0; font-size: 13.5px; color: var(--ink-2); }
.ide-fix {
  font-size: 13px;
  color: var(--ink-2);
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--surface-2);
  border: 1px solid var(--border);
}
.evidence-panel { display: none; }
.evidence-panel.active { display: block; }
body.all-views .evidence-panel { display: block; margin-bottom: 16px; }

/* ---------- VIEW 2: 3-Day Rescue Board ---------- */
.rescue-progress-bar {
  height: 8px;
  background: var(--surface-2);
  border-radius: 999px;
  overflow: hidden;
  border: 1px solid var(--border);
  margin-bottom: 16px;
}
.rescue-progress-fill { height: 100%; width: 0%; background: var(--emerald); transition: width 0.25s; }
.rescue-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
.rescue-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.rescue-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.rescue-tag { font-family: var(--mono); font-size: 11px; font-weight: 700; color: var(--rose); background: var(--rose-soft); padding: 2px 8px; border-radius: 6px; }
.rescue-effort { font-family: var(--mono); font-size: 11px; color: var(--emerald); background: var(--emerald-soft); padding: 2px 8px; border-radius: 6px; }
.rescue-title { margin: 0; font-size: 15.5px; font-weight: 700; }
.rescue-q {
  font-size: 12.5px;
  color: var(--ink-2);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  padding: 8px 10px;
  border-radius: 8px;
}
.patch-box {
  background: var(--ide-bg);
  color: var(--ide-ink);
  font-family: var(--mono);
  font-size: 11.5px;
  padding: 10px 12px;
  border-radius: 8px;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
}
.check-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  cursor: pointer;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  margin-top: auto;
}
.check-item input { margin-top: 3px; accent-color: var(--emerald); cursor: pointer; }
.check-item.done span { text-decoration: line-through; color: var(--ink-3); }

/* ---------- VIEW 3: L1-L3 Grill Flip Cards ---------- */
.qa-grid { display: flex; flex-direction: column; gap: 14px; }
.qa-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}
.qa-front { padding: 18px 20px; cursor: pointer; }
.qa-front:hover { background: var(--surface-2); }
.qa-meta { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
.qa-lvl { font-family: var(--mono); font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 999px; color: #fff; }
.lvl-l1 { background: var(--emerald); }
.lvl-l2 { background: var(--amber); }
.lvl-l3 { background: var(--rose); }
.qa-mod { font-family: var(--mono); font-size: 12px; color: var(--ink-3); }
.qa-hint { margin-left: auto; font-size: 12px; font-weight: 600; color: var(--brand); }
.qa-q { margin: 0; font-size: 16px; font-weight: 700; color: var(--ink); }
.qa-back { display: none; padding: 16px 20px 20px; border-top: 1px solid var(--border); background: var(--bg); }
.qa-card.flipped .qa-back { display: block; }
.qa-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.qa-box { padding: 14px 16px; border-radius: 10px; font-size: 13.5px; }
.qa-box.bad { background: var(--rose-soft); border: 1px solid var(--rose-border); }
.qa-box.good { background: var(--emerald-soft); border: 1px solid var(--emerald-border); }
.qa-box-lbl { font-family: var(--mono); font-size: 11px; font-weight: 700; margin-bottom: 6px; }
.qa-box.bad .qa-box-lbl { color: var(--rose); }
.qa-box.good .qa-box-lbl { color: var(--emerald); }
.qa-ref { margin-top: 10px; font-family: var(--mono); font-size: 11.5px; color: var(--ink-3); }

/* ---------- VIEW 4: Pitch Teleprompter & 8-Dim Base ---------- */
.card-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px 22px;
  box-shadow: var(--shadow-sm);
  margin-bottom: 18px;
}
.pitch-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
.pitch-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 15px 16px;
}
.pitch-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.pitch-dur { font-family: var(--mono); font-size: 11px; font-weight: 700; color: var(--brand); background: var(--brand-soft); padding: 2px 8px; border-radius: 999px; }
.pitch-body { margin: 0; font-size: 13.5px; color: var(--ink-2); }
.pitch-anchor { margin-top: 8px; font-family: var(--mono); font-size: 11px; color: var(--ink-3); }

.base-grid { display: grid; grid-template-columns: 380px 1fr; gap: 24px; align-items: start; }
.radar-svg { width: 100%; max-width: 380px; height: auto; }
.radar-ring { fill: none; stroke: var(--border); stroke-width: 1; }
.radar-axis { stroke: var(--border); stroke-width: 1; }
.radar-area { fill: rgba(79, 70, 229, 0.14); stroke: var(--brand); stroke-width: 2; stroke-linejoin: round; }
.radar-label { font-family: var(--mono); font-size: 10.5px; fill: var(--ink-2); }
.radar-dot { cursor: pointer; stroke: var(--surface); stroke-width: 2; transition: r 0.15s; }
.radar-dot.tone-crit { fill: var(--rose); }
.radar-dot.tone-warn { fill: var(--amber); }
.radar-dot.tone-mid { fill: var(--brand); }
.radar-dot.tone-ok { fill: var(--emerald); }
.radar-dot:hover { r: 7; }
.radar-tip { font-family: var(--mono); font-size: 11.5px; color: var(--ink-3); text-align: center; margin-top: 4px; }

.dim-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.dim-table th { text-align: left; font-size: 11px; color: var(--ink-3); padding: 0 10px 8px 0; border-bottom: 1px solid var(--border-strong); }
.dim-table td { padding: 10px 10px 10px 0; border-bottom: 1px solid var(--border); vertical-align: top; color: var(--ink-2); }
.dim-table tr.flash { background: var(--brand-soft); }
.pill { display: inline-block; font-family: var(--mono); font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; white-space: nowrap; }
.pill-pass { background: var(--emerald-soft); color: var(--emerald); }
.pill-warn { background: var(--amber-soft); color: var(--amber); }
.pill-fail { background: var(--rose-soft); color: var(--rose); }
.pill-muted { background: var(--surface-2); color: var(--ink-3); }

.scope-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; font-size: 12px; color: var(--ink-3); align-items: center; }
.code-tag { font-family: var(--mono); font-size: 11px; padding: 2px 7px; border-radius: 6px; background: var(--surface-2); border: 1px solid var(--border); color: var(--ink-2); }
.ref-list { display: flex; flex-wrap: wrap; gap: 10px; }
.ref-link { display: inline-flex; align-items: center; gap: 6px; padding: 8px 12px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border); color: var(--ink); text-decoration: none; font-size: 13px; }
.ref-link span { font-family: var(--mono); font-size: 11px; color: var(--brand); }
.ref-link:hover { border-color: var(--brand); }
.empty-hint { padding: 14px 16px; border-radius: 10px; border: 1px dashed var(--border-strong); color: var(--ink-3); font-size: 13px; background: var(--surface); }

.footer { margin-top: 28px; padding-top: 16px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; font-size: 12px; color: var(--ink-3); flex-wrap: wrap; gap: 10px; }
.toast {
  position: fixed;
  bottom: 22px;
  right: 22px;
  background: var(--ink);
  color: var(--bg);
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 13px;
  opacity: 0;
  transform: translateY(10px);
  transition: opacity 0.2s, transform 0.2s;
  pointer-events: none;
  z-index: 60;
}
.toast.show { opacity: 1; transform: translateY(0); }

@media (max-width: 980px) {
  .split-stage, .rescue-grid, .qa-cols, .pitch-grid, .base-grid { grid-template-columns: 1fr; }
  .ide-inspector { position: static; }
  .appbar-inner { padding: 10px 14px; }
  .shell { padding: 14px; }
}
@media print {
  .appbar, .btn, .mode-switch, .toast, .qa-hint { display: none !important; }
  .view-pane, .evidence-panel, .qa-card .qa-back { display: block !important; }
  .split-stage { grid-template-columns: 1fr; }
  .resume-sheet, .ide-inspector, .rescue-card, .qa-card, .card-panel { box-shadow: none; break-inside: avoid; margin-bottom: 14px; }
}
"""

JS_SCRIPT = """
(function () {
  var root = document.documentElement;
  var slug = document.body.getAttribute('data-project-slug') || 'default';

  // Theme toggle
  var themeBtn = document.getElementById('theme-toggle');
  var themeLabel = document.getElementById('theme-label');
  function syncThemeBtn() {
    var cur = root.getAttribute('data-theme') || 'light';
    if (themeLabel) themeLabel.textContent = cur === 'dark' ? '亮色工作台' : '暗色终端';
  }
  syncThemeBtn();
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('pg-theme', next); } catch (e) {}
      syncThemeBtn();
    });
  }

  // Workspace Tabs & All-in-One Toggle
  var tabBtns = Array.prototype.slice.call(document.querySelectorAll('.tab-btn'));
  var panes = Array.prototype.slice.call(document.querySelectorAll('.view-pane'));
  var allBtn = document.getElementById('toggle-all-views');
  function activateTab(id) {
    document.body.classList.remove('all-views');
    if (allBtn) allBtn.textContent = '全览模式';
    tabBtns.forEach(function (b) { b.classList.toggle('active', b.getAttribute('data-tab') === id); });
    panes.forEach(function (p) { p.classList.toggle('active', p.id === id); });
  }
  tabBtns.forEach(function (btn) {
    btn.addEventListener('click', function () { activateTab(btn.getAttribute('data-tab')); });
  });
  document.querySelectorAll('[data-jump-tab]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      activateTab(btn.getAttribute('data-jump-tab'));
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  });
  if (allBtn) {
    allBtn.addEventListener('click', function () {
      var isAll = document.body.classList.toggle('all-views');
      allBtn.textContent = isAll ? '返回分屏模式' : '全览模式';
    });
  }

  // Split-Screen Resume <-> IDE Inspector Linking
  var resumeItems = Array.prototype.slice.call(document.querySelectorAll('.resume-item[data-ev-id]'));
  var evPanels = Array.prototype.slice.call(document.querySelectorAll('.evidence-panel'));
  resumeItems.forEach(function (item) {
    item.addEventListener('click', function () {
      var targetId = item.getAttribute('data-ev-id');
      resumeItems.forEach(function (x) { x.classList.toggle('selected', x === item); });
      evPanels.forEach(function (p) { p.classList.toggle('active', p.id === targetId); });
    });
  });

  // Resume Sheet Mode Switch (Bluff Audit vs Before/After Diff)
  var sheet = document.getElementById('resume-sheet');
  var modeBtns = Array.prototype.slice.call(document.querySelectorAll('[data-sheet-mode]'));
  modeBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      var mode = b.getAttribute('data-sheet-mode');
      modeBtns.forEach(function (x) { x.classList.toggle('active', x === b); });
      if (sheet) sheet.classList.toggle('diff-mode', mode === 'diff');
    });
  });

  // Clipboard + Toast
  var toastEl = document.getElementById('toast');
  var toastTimer = null;
  function showToast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 1800);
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
  document.querySelectorAll('[data-copy-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var target = document.getElementById(btn.getAttribute('data-copy-target'));
      if (target) copyText(target.textContent.trim(), btn);
    });
  });
  document.querySelectorAll('[data-copy-text]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      copyText(btn.getAttribute('data-copy-text') || '', btn);
    });
  });

  // L1-L3 Flip Cards
  var qaCards = Array.prototype.slice.call(document.querySelectorAll('.qa-card'));
  qaCards.forEach(function (card) {
    var front = card.querySelector('.qa-front');
    if (front) {
      front.addEventListener('click', function () {
        var flipped = card.classList.toggle('flipped');
        var hint = card.querySelector('.qa-hint');
        if (hint) hint.textContent = flipped ? '收起答法对照 ▲' : '点击翻转看高分答法 ▼';
      });
    }
  });
  var toggleAllQa = document.getElementById('toggle-all-qa');
  if (toggleAllQa) {
    toggleAllQa.addEventListener('click', function () {
      var open = qaCards.some(function (c) { return !c.classList.contains('flipped'); });
      qaCards.forEach(function (c) {
        c.classList.toggle('flipped', open);
        var hint = c.querySelector('.qa-hint');
        if (hint) hint.textContent = open ? '收起答法对照 ▲' : '点击翻转看高分答法 ▼';
      });
      toggleAllQa.textContent = open ? '全部收起' : '全部展开';
    });
  }

  // 3-Day Rescue Board Persistence
  var storageKey = 'pg-rescue-' + slug;
  var saved = {};
  try { saved = JSON.parse(localStorage.getItem(storageKey) || '{}'); } catch (e) { saved = {}; }
  var checks = Array.prototype.slice.call(document.querySelectorAll('.rescue-check'));
  var progText = document.getElementById('rescue-progress');
  var progBadge = document.getElementById('rescue-tab-badge');
  var progFill = document.getElementById('rescue-progress-fill');
  function updateProgress() {
    var done = checks.filter(function (c) { return c.checked; }).length;
    var total = checks.length;
    if (progText) progText.textContent = '已完成 ' + done + ' / ' + total + ' 项（自动保存在本地浏览器）';
    if (progBadge) progBadge.textContent = done + '/' + total;
    if (progFill) progFill.style.width = (total ? Math.round(done * 100 / total) : 0) + '%';
  }
  checks.forEach(function (cb) {
    var id = cb.getAttribute('data-task-id');
    if (saved[id]) { cb.checked = true; cb.closest('.check-item').classList.add('done'); }
    cb.addEventListener('change', function () {
      saved[id] = cb.checked;
      cb.closest('.check-item').classList.toggle('done', cb.checked);
      try { localStorage.setItem(storageKey, JSON.stringify(saved)); } catch (e) {}
      updateProgress();
    });
  });
  updateProgress();

  // Radar hover & jump
  var tip = document.getElementById('radar-tip');
  document.querySelectorAll('.radar-dot').forEach(function (dot) {
    dot.addEventListener('mouseenter', function () {
      if (tip) tip.textContent = dot.getAttribute('data-name') + ' · ' + dot.getAttribute('data-status') + ' (' + dot.getAttribute('data-score') + '分)';
    });
    dot.addEventListener('click', function () {
      var row = document.getElementById('dim-' + dot.getAttribute('data-dim'));
      if (row) {
        row.scrollIntoView({ behavior: 'smooth', block: 'center' });
        row.classList.add('flash');
        setTimeout(function () { row.classList.remove('flash'); }, 900);
      }
    });
  });
})();
"""


def render_html(raw_data: dict[str, Any]) -> str:
    d = normalize_report_data(raw_data)
    dims = d["dimensions"]
    pass_cnt = sum(1 for x in dims if x["status"] == "通过")
    lie_logs = d["lie_detector_logs"]
    ready_bullets = d["resume"]["ready_bullets"]
    todo_bullets = d["resume"]["todo_bullets"]
    ba_list = d["resume"]["before_after"]
    qa_list = d["interview_qa"]
    pitch = d["pitch_3min"]

    # Build copyable Markdown & plain text from after rewrites + ready bullets
    copy_bullets: list[tuple[str, str]] = []
    for log in lie_logs:
        if log["after"]:
            copy_bullets.append((log["round"], log["after"]))
    if not copy_bullets and ba_list:
        for pair in ba_list:
            copy_bullets.append((pair["tag"], pair["after"]))
    for b in ready_bullets:
        copy_bullets.append(("已核验实据", b))
    all_md_text = "\n".join(f"- **{t}**：{txt}" for t, txt in copy_bullets)
    all_plain_text = "\n".join(f"{i}. {txt}" for i, (_, txt) in enumerate(copy_bullets, 1))

    # Build Left Resume Items & Right IDE Evidence Panels
    left_items_html: list[str] = []
    right_panels_html: list[str] = []

    for idx, log in enumerate(lie_logs):
        ev_id = f"ev-{idx}"
        sel_cls = " selected" if idx == 0 else ""
        act_cls = " active" if idx == 0 else ""
        claim_html = highlight_phrases(log["claim"], log["bad_phrases"], "span", "hl-wavy")
        after_html = (
            f'<div class="ri-diff-after">'
            f'<div style="font-family:var(--mono);font-size:10.5px;font-weight:700;color:var(--emerald);margin-bottom:3px">AFTER · 防吹牛实据版</div>'
            f'<div class="ri-text">{highlight_phrases(log["after"], log["good_phrases"], "ins", "hl-good")}</div>'
            f'</div>'
            if log["after"]
            else ""
        )
        left_items_html.append(
            f'<div class="resume-item{sel_cls}" data-ev-id="{ev_id}">'
            f'  <div class="ri-top">'
            f'    <span class="ri-tag">{esc(log["round"])}</span>'
            f'    <span class="ri-lamp red">● {esc(log["severity"])}</span>'
            f'  </div>'
            f'  <div class="ri-claim-wrap"><div class="ri-text">{claim_html}</div></div>'
            f'  {after_html}'
            f'</div>'
        )
        code_block = (
            f'<pre class="ide-code">{esc(log["code_snippet"])}</pre>'
            if log["code_snippet"]
            else f'<pre class="ide-code">// 锚定源码位置：{esc(log["code_file"] or "相关业务模块")}\n// {esc(log["reality"])}</pre>'
        )
        rewrite_block = (
            f'<div class="ide-rewrite">'
            f'  <div class="ide-rewrite-head">'
            f'    <span class="ide-rewrite-title">防吹牛改写建议（绿字换实据）</span>'
            f'    <button type="button" class="btn btn-sm" data-copy-text="{esc(log["after"])}">复制该条</button>'
            f'  </div>'
            f'  <p>{highlight_phrases(log["after"], log["good_phrases"], "ins", "hl-good")}</p>'
            f'</div>'
            if log["after"]
            else ""
        )
        right_panels_html.append(
            f'<div class="evidence-panel{act_cls}" id="{ev_id}">'
            f'  <div class="ide-chrome">'
            f'    <div class="ide-dots"><i></i><i></i><i></i></div>'
            f'    <div class="ide-file">{esc(log["code_file"] or "源码取证")}</div>'
            f'    <span class="ide-badge">源码测谎仪 · {esc(log["severity"])}</span>'
            f'  </div>'
            f'  {code_block}'
            f'  <div class="ide-body">'
            f'    <div class="ide-verdict">'
            f'      <div class="ide-verdict-title">打脸实据 · {esc(log["topic"])}</div>'
            f'      <p>{esc(log["reality"])}</p>'
            f'    </div>'
            f'    {rewrite_block}'
            f'    <div class="ide-fix"><strong>考场止损与补洞：</strong>{esc(log["follow_up"])}</div>'
            f'  </div>'
            f'</div>'
        )

    for b_idx, bullet in enumerate(ready_bullets):
        ev_id = f"ev-safe-{b_idx}"
        sel_cls = " selected" if (not lie_logs and b_idx == 0) else ""
        act_cls = " active" if (not lie_logs and b_idx == 0) else ""
        ref_file = _extract_short_ref(bullet) or "核心源码已核验"
        left_items_html.append(
            f'<div class="resume-item safe{sel_cls}" data-ev-id="{ev_id}">'
            f'  <div class="ri-top">'
            f'    <span class="ri-tag">真实可写条目 #{b_idx + 1}</span>'
            f'    <span class="ri-lamp green">✓ 代码已核验</span>'
            f'  </div>'
            f'  <div class="ri-text">{esc(bullet)}</div>'
            f'</div>'
        )
        right_panels_html.append(
            f'<div class="evidence-panel{act_cls}" id="{ev_id}">'
            f'  <div class="ide-chrome">'
            f'    <div class="ide-dots"><i></i><i></i><i></i></div>'
            f'    <div class="ide-file">{esc(ref_file)}</div>'
            f'    <span class="ide-badge" style="background:rgba(16,185,129,0.2);color:#6ee7b7">✓ 源码已核验</span>'
            f'  </div>'
            f'  <div class="ide-body">'
            f'    <div class="ide-rewrite">'
            f'      <div class="ide-rewrite-head">'
            f'        <span class="ide-rewrite-title">可放心写入简历并迎接深挖</span>'
            f'        <button type="button" class="btn btn-sm" data-copy-text="{esc(bullet)}">复制该条</button>'
            f'      </div>'
            f'      <p>{esc(bullet)}</p>'
            f'    </div>'
            f'    <div class="ide-fix"><strong>面试准备提示：</strong>这条描述与本地代码实现一致，建议考前重点回读 <code>{esc(ref_file)}</code> 并在 L1→L3 拷打舱演练边界追问。</div>'
            f'  </div>'
            f'</div>'
        )

    if not left_items_html:
        left_items_html.append(
            '<div class="empty-hint">尚未传入简历原文或测谎记录；在对话中贴出简历原文后重跑本脚本即可激活左屏逐句测谎。</div>'
        )
        right_panels_html.append(
            '<div class="evidence-panel active"><div class="ide-chrome"><div class="ide-dots"><i></i><i></i><i></i></div>'
            '<div class="ide-file">源码测谎仪 · 待命</div></div>'
            '<div class="ide-body"><div class="empty-hint">点击左侧简历条目，此处将展示真实源码行号与打脸实据。</div></div></div>'
        )

    todo_strip_html = ""
    if todo_bullets:
        todo_li = "".join(f"<div style='margin-top:4px'>• {esc(t)}</div>" for t in todo_bullets)
        todo_strip_html = f'<div class="todo-strip"><strong>暂不可写（须先改代码，禁直接照抄）：</strong>{todo_li}</div>'

    # Rescue Board Cards
    rescue_cards_html = []
    for card in d["rescue_plan"]:
        effort_html = f'<span class="rescue-effort">{esc(card["effort"])}</span>' if card["effort"] else ""
        q_html = f'<div class="rescue-q"><strong>面试官高频问法：</strong>{esc(card["interview_q"])}</div>' if card["interview_q"] else ""
        patch_html = ""
        if card["patch_hint"]:
            patch_html = (
                f'<div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px">'
                f'<span style="font-family:var(--mono);font-size:11px;color:var(--ink-3)">最小补丁指引</span>'
                f'<button type="button" class="btn btn-sm" data-copy-text="{esc(card["patch_hint"])}">复制补丁</button></div>'
                f'<pre class="patch-box">{esc(card["patch_hint"])}</pre></div>'
            )
        checks_html = "".join(
            f'<label class="check-item">'
            f'  <input type="checkbox" class="rescue-check" data-task-id="{esc(it["id"])}" />'
            f'  <div><span>{esc(it["text"])}</span>'
            + (f' <span class="code-tag">{esc(it["ref"])}</span>' if it["ref"] else "")
            + "</div></label>"
            for it in card["items"]
        )
        rescue_cards_html.append(
            f'<div class="rescue-card">'
            f'  <div class="rescue-top"><span class="rescue-tag">{esc(card["day"])}</span>{effort_html}</div>'
            f'  <h3 class="rescue-title">{esc(card["title"])}</h3>'
            f'  {q_html}{patch_html}{checks_html}'
            f'</div>'
        )

    # L1-L3 Flip Cards
    if qa_list:
        qa_cards_html = []
        for idx, qa in enumerate(qa_list):
            lvl_low = qa["level"].lower()
            lvl_cls = "lvl-l1" if "l1" in lvl_low else ("lvl-l2" if "l2" in lvl_low else "lvl-l3")
            init_flip = " flipped" if idx == 0 else ""
            hint_txt = "收起答法对照 ▲" if idx == 0 else "点击翻转看高分答法 ▼"
            ref_html = f'<div class="qa-ref">真实源码锚点：{esc(qa["code_ref"])}</div>' if qa["code_ref"] else ""
            qa_cards_html.append(
                f'<div class="qa-card{init_flip}">'
                f'  <div class="qa-front">'
                f'    <div class="qa-meta"><span class="qa-lvl {lvl_cls}">{esc(qa["level"])}</span>'
                f'      <span class="qa-mod">{esc(qa["module"])}</span><span class="qa-hint">{hint_txt}</span></div>'
                f'    <p class="qa-q">“{esc(qa["question"])}”</p>'
                f'  </div>'
                f'  <div class="qa-back">'
                f'    <div class="qa-cols">'
                f'      <div class="qa-box bad"><div class="qa-box-lbl">高危踩坑答法（一面易挂）</div><div>{esc(qa["bad_answer"])}</div></div>'
                f'      <div class="qa-box good"><div class="qa-box-lbl">稳妥高分答法（绑定代码事实）</div><div>{esc(qa["good_answer"])}</div></div>'
                f'    </div>'
                f'    {ref_html}'
                f'  </div>'
                f'</div>'
            )
        qa_body_html = '<div class="qa-grid">' + "\n".join(qa_cards_html) + "</div>"
    else:
        qa_body_html = '<div class="empty-hint">进入阶段 C 模拟拷打后，将自动沉淀 L1→L2→L3 连环追问翻转卡。</div>'

    # 3-Min Pitch
    if pitch["segments"]:
        pitch_cards = "".join(
            f'<div class="pitch-card">'
            f'  <div class="pitch-head"><strong>{esc(s["label"])}</strong><span class="pitch-dur">{esc(s["duration"])}</span></div>'
            f'  <p class="pitch-body">{esc(s["text"])}</p>'
            + (f'  <div class="pitch-anchor">结构与代码锚点：{esc(s["anchor"])}</div>' if s["anchor"] else "")
            + "</div>"
            for s in pitch["segments"]
        )
        pitch_body_html = f'<div class="pitch-grid">{pitch_cards}</div><pre id="pitch-full-text" style="display:none">{esc(pitch["full_text"])}</pre>'
    elif pitch["full_text"]:
        pitch_body_html = f'<div class="pitch-card"><p id="pitch-full-text" class="pitch-body">{esc(pitch["full_text"])}</p></div>'
    else:
        pitch_body_html = '<div class="empty-hint">完成模拟拷打后将基于答稳的要点自动生成「3 分钟真实项目介绍口述逐字稿」。</div>'

    # 8-Dim Table & Scope
    dim_rows_html = "".join(
        f'<tr id="dim-{item["index"]}">'
        f'  <td><strong>{esc(item["name"])}</strong></td>'
        f'  <td><span class="pill {STATUS_STYLE_CLASS.get(item["status"], "pill-muted")}">{esc(item["status"])} · {item["score"]}</span></td>'
        f'  <td>{esc(item["evidence"])}</td>'
        f'  <td><div>{esc(item["risk"])}</div>'
        + (f'<div style="margin-top:4px;color:var(--emerald)"><strong>补救：</strong>{esc(item["action"])}</div>' if item["action"] else "")
        + "</td></tr>"
        for item in dims
    )
    reviewed_tags = "".join(f'<span class="code-tag">{esc(p)}</span>' for p in d["scope"]["reviewed"]) or '<span class="code-tag">核心源码目录</span>'
    uncovered_text = "、".join(d["scope"]["uncovered"]) if d["scope"]["uncovered"] else "无"

    refs_html = ""
    if d["references"]:
        links = "".join(
            f'<a class="ref-link" href="{esc(r["url"])}" target="_blank" rel="noopener noreferrer">'
            f'<span>{esc(r["tag"])}</span><strong>{esc(r["title"])}</strong></a>'
            for r in d["references"]
        )
        refs_html = f'<div class="card-panel"><div class="pane-header"><h3 class="pane-title">延伸学习对照入口</h3></div><div class="ref-list">{links}</div></div>'

    lens_delta_html = ""
    if d["dual_lens"]:
        L = d["dual_lens"]["left"]
        R = d["dual_lens"]["right"]
        lens_delta_html = (
            f'<span class="lens-delta">'
            f'{esc(L["title"])} <span class="ok">{L["score"]}</span> → '
            f'{esc(R["title"])} <span class="bad">{R["score"]}</span>'
            f'</span>'
        )

    candidate_prefix = f"{esc(d['candidate_name'])} · " if d["candidate_name"] else ""
    radar_svg = build_radar_svg(dims)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(d["project_name"])} · AI 求职面试作战台</title>
  <script>
    (function () {{
      try {{
        var p = new URLSearchParams(window.location.search).get('theme');
        var saved = localStorage.getItem('pg-theme');
        var t = (p === 'dark' || p === 'light') ? p : (saved === 'dark' || saved === 'light' ? saved : 'light');
        document.documentElement.setAttribute('data-theme', t);
      }} catch (e) {{}}
    }})();
  </script>
  <style>{CSS_STYLES}</style>
</head>
<body data-project-slug="{esc(d["project_slug"])}">
  <header class="appbar">
    <div class="appbar-inner">
      <div class="brand-cluster">
        {LOGO_SVG}
        <span class="brand-name">ai-project-grill</span>
        <span class="brand-sep">/</span>
        <span class="proj-name">{esc(d["project_name"])}</span>
      </div>

      <nav class="tabs" role="tablist" aria-label="作战台工作区">
        <button type="button" class="tab-btn active" data-tab="view-lie">简历测谎台 <span class="tab-badge alert">{len(lie_logs)}</span></button>
        <button type="button" class="tab-btn" data-tab="view-rescue">3 天止血板 <span class="tab-badge" id="rescue-tab-badge">0/{len(d["rescue_plan"])}</span></button>
        <button type="button" class="tab-btn" data-tab="view-qa">L1→L3 拷打舱 <span class="tab-badge">{len(qa_list)}</span></button>
        <button type="button" class="tab-btn" data-tab="view-pitch">口述稿与底座</button>
      </nav>

      <div class="app-actions">
        <button type="button" class="btn" id="toggle-all-views">全览模式</button>
        <button type="button" class="btn" id="theme-toggle"><span id="theme-label">暗色终端</span></button>
        <button type="button" class="btn btn-primary" onclick="window.print()">导出 PDF</button>
      </div>
    </div>
  </header>

  <main class="shell">
    <div class="status-banner">
      <div class="banner-left">
        <div class="banner-top">
          <span class="pulse-pill"><span class="pulse-dot"></span>{esc(d["grade_label"])}</span>
          {lens_delta_html}
          <span class="role-chip">{candidate_prefix}{esc(d["target_role"])}</span>
          <span style="font-family:var(--mono);font-size:11px;color:var(--ink-3)">{esc(d["mode_label"])} · {esc(d["generated_at"])}</span>
        </div>
        <p class="banner-verdict">{esc(d["summary"])}</p>
      </div>
      <div class="kpi-pills">
        <div class="kpi-chip danger"><div class="kpi-val">{len(lie_logs)}</div><div class="kpi-lbl">一面必挂红灯</div></div>
        <div class="kpi-chip"><div class="kpi-val">{esc(d["pass_rate_display"])}</div><div class="kpi-lbl">二面通过预测</div></div>
        <div class="kpi-chip"><div class="kpi-val">{pass_cnt}/8</div><div class="kpi-lbl">工程底座达标</div></div>
      </div>
    </div>

    <!-- VIEW 1: Linked Split-Screen Lie Detector -->
    <section class="view-pane active" id="view-lie">
      <div class="pane-header">
        <div>
          <h1 class="pane-title">简历 vs 代码 · 逐句测谎对质台</h1>
          <span class="pane-sub">点击左侧任意简历条目，右侧 IDE 源码取证窗实时亮出行号实据；右上角可一键切到「防吹牛改写 Diff」</span>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          {"<button type='button' class='btn btn-sm btn-brand' data-copy-target='resume-copy-md'>一键复制 Markdown</button>" if all_md_text else ""}
          {"<button type='button' class='btn btn-sm' data-copy-target='resume-copy-plain'>一键复制纯文本</button>" if all_plain_text else ""}
        </div>
      </div>
      <pre id="resume-copy-md" style="display:none">{esc(all_md_text)}</pre>
      <pre id="resume-copy-plain" style="display:none">{esc(all_plain_text)}</pre>

      <div class="split-stage">
        <div class="resume-sheet" id="resume-sheet">
          <div class="sheet-toolbar">
            <span style="font-size:12.5px;font-weight:700;color:var(--ink)">简历项目经历 · 源码测谎视图</span>
            <div class="mode-switch">
              <button type="button" class="active" data-sheet-mode="audit">原简历测谎态</button>
              <button type="button" data-sheet-mode="diff">防吹牛改写 Diff</button>
            </div>
          </div>
          <div class="sheet-body">
            <div class="sheet-doc-head">
              <div class="sheet-doc-title">{esc(d["resume"]["project_title"])}</div>
              <div class="sheet-doc-stack">{esc(d["resume"]["tech_stack"] or "已关联本地源码仓")}</div>
            </div>
            {"".join(left_items_html)}
            {todo_strip_html}
          </div>
        </div>

        <div class="ide-inspector">
          {"".join(right_panels_html)}
          <div style="padding:10px 18px 14px;border-top:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;background:var(--surface-2)">
            <span style="font-size:12px;color:var(--ink-3)">不修 49 个杂项 Bug，考前只锁死 3 个必问硬伤</span>
            <button type="button" class="btn btn-sm btn-primary" data-jump-tab="view-rescue">去 3 天止血板修硬伤 →</button>
          </div>
        </div>
      </div>
    </section>

    <!-- VIEW 2: 3-Day Rescue Board -->
    <section class="view-pane" id="view-rescue">
      <div class="pane-header">
        <div>
          <h2 class="pane-title">考前 3 天抢救清单 · 只锁 3 个必问硬伤</h2>
          <span class="pane-sub" id="rescue-progress">已完成 0 项（自动保存在本地浏览器）</span>
        </div>
        <button type="button" class="btn btn-sm btn-primary" data-jump-tab="view-qa">下一步：进 L1→L3 拷打舱 →</button>
      </div>
      <div class="rescue-progress-bar"><div class="rescue-progress-fill" id="rescue-progress-fill"></div></div>
      <div class="rescue-grid">
        {"".join(rescue_cards_html)}
      </div>
    </section>

    <!-- VIEW 3: L1 -> L2 -> L3 Flip Cards -->
    <section class="view-pane" id="view-qa">
      <div class="pane-header">
        <div>
          <h2 class="pane-title">面试官 L1 → L2 → L3 连环追问翻转卡</h2>
          <span class="pane-sub">点击卡片翻转查看「高危踩坑答法 vs 稳妥高分答法」，全部绑定真实源码行号</span>
        </div>
        <div style="display:flex;gap:8px">
          {"<button type='button' class='btn btn-sm' id='toggle-all-qa'>全部展开</button>" if qa_list else ""}
          <button type="button" class="btn btn-sm btn-primary" data-jump-tab="view-pitch">去看 3 分钟口述稿 →</button>
        </div>
      </div>
      {qa_body_html}
    </section>

    <!-- VIEW 4: 3-Min Pitch & 8-Dim Engineering Base -->
    <section class="view-pane" id="view-pitch">
      <div class="card-panel">
        <div class="pane-header">
          <div>
            <h2 class="pane-title">3 分钟真实项目介绍口述逐字稿</h2>
            <span class="pane-sub">{esc(pitch["duration_label"])} · 约 {pitch["word_count"]} 字 · 严禁写入代码未实现机制</span>
          </div>
          {"<button type='button' class='btn btn-sm btn-brand' data-copy-target='pitch-full-text'>一键复制完整逐字稿</button>" if pitch["full_text"] else ""}
        </div>
        {pitch_body_html}
      </div>

      <div class="card-panel">
        <div class="pane-header">
          <div>
            <h2 class="pane-title">8 维 AI 工程化底座雷达与明细</h2>
            <span class="pane-sub">悬停雷达顶点查看分数，点击高亮右侧对应维度</span>
          </div>
        </div>
        <div class="base-grid">
          <div style="text-align:center">
            {radar_svg}
            <div class="radar-tip" id="radar-tip">悬停雷达顶点查看分数，点击定位明细</div>
          </div>
          <div>
            <table class="dim-table">
              <thead><tr><th style="width:24%">维度</th><th style="width:15%">状态</th><th style="width:31%">代码实据</th><th style="width:30%">风险与补救</th></tr></thead>
              <tbody>{dim_rows_html}</tbody>
            </table>
          </div>
        </div>
        <div class="scope-tags">
          <strong>已审阅：</strong>{reviewed_tags}
          <span style="margin-left:8px"><strong>未覆盖：</strong>{esc(uncovered_text)}</span>
        </div>
      </div>

      {refs_html}
    </section>

    <footer class="footer">
      <span>ai-project-grill · 交互式 AI 求职面试作战台</span>
      <span>本地只读生成 · 零外链 · 未修改目标仓库任何文件</span>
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
        "candidate_name": "张明宇",
        "target_role": "AI 应用开发工程师（校招 / 实习）",
        "interview_mode": "hardcore",
        "pass_rate": 58,
        "grade_label": "一面简历能过 · 二面深挖源码极易挂",
        "summary": "LangGraph StateGraph 编排与 SSE 流式事件流已真实落地，但简历提前吹了「准确率提升 40%」「并发防冲突」和「超时控制」，源码对应处均为空白——二面顺着简历追问两句就会现场穿帮。",
        "dual_lens": {
            "left": {"title": "一面简历初筛", "score": 78, "tone": "ok", "points": []},
            "right": {"title": "二面源码深挖", "score": 46, "tone": "crit", "points": []},
        },
        "scope": {
            "reviewed": [
                "backend/app/services/agent_service.py",
                "backend/app/services/agent_tools.py",
                "backend/app/services/kb_service.py",
                "backend/app/services/reservation_service.py",
                "backend/app/api/ai.py",
            ],
            "uncovered": ["deploy/ 历史副本", "前端常规管理端 CRUD 页面"],
        },
        "lie_detector_logs": [
            {
                "severity": "一面必挂红灯",
                "round": "简历第 2 条 · RAG 问答",
                "topic": "「抑制幻觉、准确率提升 40%」无切分、无拒答、0 评测集",
                "claim": "基于 Chroma 向量库搭建实验室规章制度问答系统，结合语义相似度阈值过滤与上下文注入机制，有效抑制大模型幻觉，问答准确率提升 40%。",
                "bad_phrases": ["有效抑制大模型幻觉", "问答准确率提升 40%"],
                "after": "基于 Chroma 向量库搭建实验室制度检索工具（kb_service.py），采用 1/(1+dist) >= 0.5 相似度阈值过滤 Top-2 制度片段注入上下文；补齐标题切分与 [NO_HIT] 拒答标记后，在本地 15 条边界用例上验证 [待补评测实测值]。",
                "good_phrases": ["1/(1+dist) >= 0.5 相似度阈值过滤 Top-2", "[NO_HIT] 拒答标记", "[待补评测实测值]"],
                "reality": "kb_service.py:L42-L50 直接用 path.read_text() 整篇 Markdown 入库，没有任何切分器；L88-L95 过滤 score < 0.5 后空命中仅返回空串 \"\"，未强制拒答；全仓 eval_file_count=0，40% 纯属编造。",
                "code_file": "backend/app/services/kb_service.py:L42-L50, L85-L95",
                "code_snippet": "42 | for path in sorted(KB_DIR.glob(\"*.md\")):\n43 |     text = path.read_text(encoding=\"UTF-8\").strip()\n46 |     docs.append(text)          # ❌ 整篇文档直塞向量库，无 Chunk 切分\n...\n87 | score = 1 / (1 + dist)\n88 | if score < 0.5:\n89 |     continue\n95 | return \"\\n\\n\".join(final_parts)  # ❌ 空命中仅返空串，无显式拒答",
                "follow_up": "立刻删掉「准确率提升 40%」；花 2 小时把 kb_service.py 改为按二级标题切分 + 空命中返回 [NO_HIT] 显式拒答标记，并补 15 条离线测试集拿到真实命中率。",
            },
            {
                "severity": "一面必挂红灯",
                "round": "简历第 3 条 · 并发容错",
                "topic": "「超时控制与并发数据一致性」三处防线均未落地",
                "claim": "针对工具调用与预约写库场景设计完善的异常兜底、超时控制与时间段冲突校验机制，保障多用户并发预约下的数据一致性，预约效率提升 50%。",
                "bad_phrases": ["超时控制", "保障多用户并发预约下的数据一致性", "预约效率提升 50%"],
                "after": "围绕预约下单设计「Prompt 参数复述确认 + 后端时段重叠校验 + 默认待审核状态流转」三层业务防线（agent_tools.py、reservation_service.py），并在工具层封装业务异常捕获防止 Agent 链路中断。",
                "good_phrases": ["Prompt 参数复述确认", "时段重叠校验", "默认待审核状态流转"],
                "reality": "agent_service.py:L139-L145 初始化 ChatOpenAI 未配置 timeout / max_retries；reservation_service.py:L79-L107 是典型 check-then-insert（先 query.first() 再 db.add），既无 SELECT ... FOR UPDATE 行锁，表上也无唯一索引，并发下必双订。",
                "code_file": "reservation_service.py:L79-L107 · agent_service.py:L139",
                "code_snippet": "# agent_service.py:L139\n139 | llm = ChatOpenAI(api_key=..., model=..., streaming=True)  # ❌ 无 timeout\n\n# reservation_service.py:L92-L107\n 92 | res = query.first()\n 93 | if res:\n 94 |     raise BusinessException(message=\"该时段已预约\")\n106 | db.add(resvervation_model)\n107 | db.commit()  # ❌ 并发请求同时穿透校验，造成同时间段双订",
                "follow_up": "删掉「并发一致性」与「效率提升 50%」；考前用 1.5 小时在 ChatOpenAI 加 timeout=30, max_retries=2，并在预约写库前对目标实验室行加 with_for_update() 行锁。",
            },
        ],
        "rescue_plan": [
            {
                "day": "硬伤 01 · 必改",
                "title": "修 RAG 整篇入库 + 显式空命中拒答",
                "effort": "约 2 小时",
                "interview_q": "文档很长怎么切分？如果检索结果相似度全低于阈值怎么防止模型胡编？",
                "ref": "kb_service.py:L42-L95",
                "patch_hint": "# 1. 按二级标题/段落切分（约 400 字/块，保留标题上下文）\nchunks = [s.strip() for s in text.split('\\n## ') if s.strip()]\n# 2. 空命中显式标记，配合 System Prompt 强制拒答\nif not final_parts:\n    return '[NO_HIT] 制度库未检索到相关条款，严禁编造，请如实告知用户。'",
                "items": [{"text": "改造 kb_service.py 切分与 [NO_HIT] 显式拒答并实测 5 条库外问题", "ref": "kb_service.py:L42-L95"}],
            },
            {
                "day": "硬伤 02 · 必改",
                "title": "补 LLM 超时控制 + 预约行锁防并发双订",
                "effort": "约 1.5 小时",
                "interview_q": "上游大模型接口卡死 60 秒怎么办？两个人同一毫秒预约同一实验室怎么防超卖？",
                "ref": "agent_service.py:L139 · reservation_service.py:L79",
                "patch_hint": "# 1. agent_service.py:L139 增加超时与重试上限\nllm = ChatOpenAI(..., timeout=30, max_retries=2)\n# 2. reservation_service.py:L79 查冲突前锁实验室行\ndb.query(Lab).filter(Lab.id == data.lab_id).with_for_update().first()",
                "items": [{"text": "给 ChatOpenAI 加 timeout=30 并给预约校验加 with_for_update() 行锁", "ref": "reservation_service.py:L79"}],
            },
            {
                "day": "硬伤 03 · 必改",
                "title": "补 15 条离线评测脚本，替换简历假数字",
                "effort": "约 2 小时",
                "interview_q": "你怎么量化证明你的 RAG 和工具调用改完之后真的变好了？",
                "ref": "新建 eval/run_eval.py",
                "patch_hint": "# 构造 15 条 JSON 用例：5 条正常问答 + 5 条库外拒答 + 5 条预约参数边界\n# 跑通后记录真实指标：拒答准确率 / 工具调用成功率 / 平均首字延迟(TTFT)",
                "items": [{"text": "跑通 15 条本地边界评测脚本并记录真实通过率与 TTFT", "ref": "eval/run_eval.py"}],
            },
        ],
        "resume": {
            "project_title": "科研实验室资源智能调度 Agent",
            "tech_stack": "FastAPI · LangGraph · Chroma · MySQL · Vue 3 · SSE",
            "ready_bullets": [
                "基于 LangGraph StateGraph 搭建实验室预约智能体（agent_service.py:L152-L160），编排日期换算、制度检索、空闲实验室查询与预约提交 5 类业务工具，通过 recursion_limit=10 控制工具死循环上限。",
                "基于 FastAPI StreamingResponse 与 astream_events 设计 SSE 事件流协议（api/ai.py:L25-L42），实时向前端推送 tool_start / tool_end 状态与增量 Token，缓解多工具调用场景的等待白屏。",
            ],
            "todo_bullets": [
                "[暂不可写·需先改代码] 在 kb_service.py 补齐按标题切分与 [NO_HIT] 拒答标记并跑通 15 条评测集后，方可写入「分层切分 + 实测拒答准确率」。",
                "[暂不可写·需先改代码] 在 reservation_service.py 补齐 with_for_update() 行锁及唯一约束后，方可写入「并发防双订一致性保障」。",
            ],
            "metric_tip": "构造 15 条离线用例（5 条正常制度问答 + 5 条库外拒答 + 5 条预约参数边界），跑完记录真实拒答率与平均首字延迟后替换占位符。",
        },
        "interview_qa": [
            {
                "level": "L1 摸底",
                "module": "Agent 编排",
                "question": "我看你项目里用了 LangGraph 做多工具编排，为什么不直接用 OpenAI 原生 Function Calling 写一个 while 循环，而是引入 LangGraph？",
                "bad_answer": "因为 LangGraph 是现在最火的 Agent 框架，比较规范，而且能自动解决幻觉和并发问题。",
                "good_answer": "我们把对话拆成了明确的 agent 推理节点和 ToolNode 执行节点，用 tools_condition 做条件路由并显式设 recursion_limit=10 防止死循环；更重要的是利用 LangGraph 的 astream_events 可以无侵入地捕获 on_tool_start / on_tool_end 事件，直接通过 SSE 推给前端展示「正在查询实验室…」，比手写 while 循环状态管理和事件流更清晰。",
                "code_ref": "backend/app/services/agent_service.py:L102-L160",
            },
            {
                "level": "L2 故障压测",
                "module": "RAG 幻觉与空命中",
                "question": "如果用户问了一个规章制度里根本没写的问题，你的向量检索相似度全低于阈值被过滤掉了，这时候系统会怎么表现？会不会瞎编？",
                "bad_answer": "不会瞎编，我们设置了 0.5 的阈值过滤，过滤掉之后模型就会自动拒答，准确率提升了 40%。",
                "good_answer": "实事求是地说，第一版里 score < 0.5 全部过滤后会返回空字符串，仅靠提示词软约束模型不要编造，存在漏网风险。我排查后把它改成了显式返回 [NO_HIT] 标记，在 System Prompt 里绑定遇到该标记必须直接拒答，同时把整篇 Markdown 入库改成了按二级标题切分，避免长文档向量稀释导致误召回。",
                "code_ref": "backend/app/services/kb_service.py:L42-L50, L85-L95",
            },
            {
                "level": "L3 并发与安全",
                "module": "高危写库与评测",
                "question": "Agent 直接调用创建预约的工具写数据库，如果模型抽风或者被 Prompt 注入跳过了用户确认，甚至两个学生同时抢同一个时段，你代码里怎么兜底？",
                "bad_answer": "我们在提示词里强调了必须确认才能下单，数据库里也有查询冲突的逻辑，所以并发不会出问题。",
                "good_answer": "不能只靠提示词。当前代码里我先靠业务状态机兜底：预约创建后默认 status=0（待管理员审核），不会直接锁定资源；但在压测审视中发现纯 query.first() 存在 check-then-insert 竞态，所以并发防双订必须下沉到数据库层——对目标实验室行加 SELECT ... FOR UPDATE 行锁，并配合时段唯一索引；如果要做更严格的写前确认，下一步会用 LangGraph 的 interrupt 把写操作拆成两阶段审批。",
                "code_ref": "backend/app/services/agent_tools.py:L71-L106 · reservation_service.py:L79-L107",
            },
        ],
        "pitch_3min": {
            "duration_label": "约 2.5~3 分钟",
            "segments": [
                {
                    "label": "第 1 幕 · 业务痛点与定位",
                    "duration": "30s",
                    "text": "我做的是智能实验室预约助手，面向高校师生解决「制度规则分散难查、跨多页面筛选空闲设备再填表预约流程繁琐」的问题。技术栈采用 FastAPI + MySQL 作为业务底座，LangGraph 编排工具流，Chroma 做制度知识检索，前端 Vue 3 解析流式过程。",
                    "anchor": "main.py / database.py / agent_service.py",
                },
                {
                    "label": "第 2 幕 · 核心架构与工具闭环",
                    "duration": "60s",
                    "text": "核心对话链路没有用单轮 Prompt 套壳，而是用 LangGraph StateGraph 搭了一个受控的 agent 与 tools 状态流，挂载了日期换算、制度检索、空闲实验室查询、设备查询和创建预约 5 个工具，并限制 recursion_limit 为 10 防止工具死循环。流式体验上通过 astream_events 把工具开始、结束预览和文本 Token 通过 SSE 实时推给前端。",
                    "anchor": "agent_service.py:L102-L160 · api/ai.py:L25-L42",
                },
                {
                    "label": "第 3 幕 · 难点取舍与安全兜底",
                    "duration": "60s",
                    "text": "预约是写库操作，最怕模型擅自下单或填错时间。我做了两层务实防护：一是在系统约束里强制先调查询工具拿到真实 ID，并在提交前必须复述实验室、日期和时段等用户明确确认；二是创建后的预约单在数据库默认进入待管理员审核状态，不会直接放行占用资源。",
                    "anchor": "agent_tools.py:L72-L106 · reservation_service.py:L79-L107",
                },
                {
                    "label": "第 4 幕 · 当前边界与演进规划",
                    "duration": "30s",
                    "text": "实事求是地说，第一版为了跑通链路，知识库是整篇 Markdown 入库且并发校验还是应用层查后写，缺少自动化评测基线。我现在正在补按标题切分、显式 [NO_HIT] 拒答、预约行锁，以及一套 15 条边界用例的离线评测脚本，用改前改后的真实命中率对照来验证效果。",
                    "anchor": "kb_service.py:L42-L95",
                },
            ],
        },
        "dimensions": [
            {"name": "1. 核心 AI 链路深度", "status": "通过", "score": 86, "evidence": "agent_service.py:L152-L160 使用 StateGraph 搭建 agent→tools→agent 状态流并设 recursion_limit=10", "risk": "同时残留旧版 ai_service.py 死代码，需说清废弃边界", "action": "删除未调用的 ai_service.py，保持单入口"},
            {"name": "2. 输出解析与工具容错", "status": "薄弱", "score": 56, "evidence": "agent_tools.py 有工具级 try/except；agent_service.py:L139 ChatOpenAI 未设 timeout", "risk": "压力面必追问上游 LLM 超时卡死与前端 auth.js:L19 裸 JSON.parse", "action": "为 ChatOpenAI 增加 timeout=30 与 max_retries=2"},
            {"name": "3. 检索与知识落地", "status": "薄弱", "score": 42, "evidence": "kb_service.py:L42-L50 整篇 Markdown 直入 Chroma；L88 过滤后空命中仅返空串", "risk": "二面深挖整篇 Embedding 稀释语义与无命中幻觉风险极易挂", "action": "改按二级标题切分，空命中返回 [NO_HIT] 显式拒答"},
            {"name": "4. 数据与记忆持久化", "status": "通过", "score": 82, "evidence": "models/ 规范定义 User/Lab/Reservation MySQL 表与外键关联", "risk": "多轮会话仅前端透传，无服务端 checkpointer 持久化", "action": "口述定位为无状态短会话，演进方向说明 LangGraph checkpointer"},
            {"name": "5. 流式体验与人工确认", "status": "通过", "score": 80, "evidence": "api/ai.py:L25-L42 完整 SSE 流式；agent_service.py:L26-L27 复述参数等待确认", "risk": "人工确认靠 Prompt 软约束；同步 Session 跑在 async 生成器里", "action": "诚实定位为 Prompt 确认 + 后端待审核状态双重兜底"},
            {"name": "6. 评测与可观测性", "status": "缺失", "score": 18, "evidence": "prescan.py 确认全仓 test_file_count=0、eval_file_count=0，12 处 print 调试", "risk": "三面必挂题：无法量化证明 RAG 与提示词修改效果", "action": "补 15 条离线评测脚本并将 print 替换为 logging"},
            {"name": "7. 工程规范与安全底线", "status": "薄弱", "score": 48, "evidence": "缺 .env.example；docker-compose.yml:L7 存在硬编码数据库连接密码（已脱敏）", "risk": "代码评审直接暴露密钥管理与工程交接隐患", "action": "补 .env.example，compose 改为环境变量注入"},
            {"name": "8. 业务真实感与约束", "status": "薄弱", "score": 60, "evidence": "agent_tools.py 绑定业务状态流；reservation_service.py:L79-L107 无行锁并发校验", "risk": "简历写了并发一致性但代码是 check-then-insert，二面一问就穿", "action": "补 with_for_update() 行锁 + 唯一约束"},
        ],
        "references": [
            {"tag": "RAG 补救", "title": "RAG 专项题库", "url": "https://ai.codenice.cn/interview?module=rag&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
            {"tag": "评测补救", "title": "AI 评估专项题", "url": "https://ai.codenice.cn/interview?module=evaluation&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
            {"tag": "工程对照", "title": "AI Agent 全栈工程实战对照", "url": "https://ai.codenice.cn/free/campus-course-agent?utm_source=github&utm_medium=report&utm_campaign=ai_project_grill"},
        ],
    }


SENSITIVE_EXTS = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}
SENSITIVE_NAME_TOKENS = ("secret", "credential", "id_rsa", "id_ed25519")
ENV_TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")


def _is_sensitive_path(path: Path) -> bool:
    name = path.name.lower()
    if name == ".env" or name.startswith(".env.") or name.startswith(".env_"):
        if any(name.endswith(sfx) for sfx in ENV_TEMPLATE_SUFFIXES):
            return False
        return True
    if path.suffix.lower() in SENSITIVE_EXTS:
        return True
    if any(tok in name for tok in SENSITIVE_NAME_TOKENS):
        return True
    return False


def _resolve_project_file(project_root: Path, rel_hint: str) -> Path | None:
    root = project_root.resolve()
    raw_hint = rel_hint.strip().replace("\\", "/")
    if not raw_hint or raw_hint.startswith("/") or ".." in Path(raw_hint).parts or re.match(r"^[A-Za-z]:", raw_hint):
        return None
    cleaned = raw_hint.lstrip("./")
    if not cleaned:
        return None
    direct = (root / cleaned).resolve()
    try:
        direct.relative_to(root)
        if direct.is_file() and not _is_sensitive_path(direct):
            return direct
    except ValueError:
        return None
    # Fallback: match suffix among project files (e.g. "reservation_service.py" -> "backend/app/services/reservation_service.py")
    candidates: list[Path] = []
    for p in root.rglob(Path(cleaned).name):
        if any(part in {".git", ".venv", "venv", "node_modules", "dist", "__pycache__", "deploy"} for part in p.parts):
            continue
        if p.is_file() and p.as_posix().endswith(cleaned) and not _is_sensitive_path(p):
            candidates.append(p)
    if len(candidates) == 1:
        try:
            candidates[0].resolve().relative_to(root)
            return candidates[0].resolve()
        except ValueError:
            return None
    return None


def extract_code_snippet(project_root: Path, code_file: str, max_lines: int = 18) -> str:
    """Safely extract line-numbered, secret-scrubbed source snippets from project_root."""
    if not code_file or not project_root.exists():
        return ""
    segments = re.split(r"\s*[·;|]\s*", code_file)
    out_lines: list[str] = []
    used = 0
    for seg in segments:
        if used >= max_lines:
            break
        m = re.match(r"^\s*([A-Za-z0-9_./\\-]+\.[A-Za-z0-9]+)(?::(.+))?$", seg.strip())
        if not m:
            continue
        file_hint, range_spec = m.group(1), (m.group(2) or "").strip()
        target = _resolve_project_file(project_root, file_hint)
        if target is None:
            continue
        try:
            file_lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        if not file_lines:
            continue

        ranges: list[tuple[int, int]] = []
        if range_spec:
            for rm in re.finditer(r"L?(\d+)(?:\s*-\s*L?(\d+))?", range_spec):
                s = max(1, int(rm.group(1)))
                e = max(s, int(rm.group(2))) if rm.group(2) else min(len(file_lines), s + 4)
                ranges.append((s, min(len(file_lines), e)))
        if not ranges:
            ranges = [(1, min(len(file_lines), 10))]

        if len(segments) > 1:
            rel_disp = target.relative_to(project_root.resolve()).as_posix()
            out_lines.append(f"# {rel_disp}")
        for r_idx, (start_ln, end_ln) in enumerate(ranges):
            if used >= max_lines:
                break
            if r_idx > 0:
                out_lines.append("...")
            span_end = min(end_ln, start_ln + max(1, max_lines - used) - 1)
            for ln in range(start_ln, span_end + 1):
                raw_line = scrub_secret_text(file_lines[ln - 1])
                out_lines.append(f"{ln:>3} | {raw_line}")
                used += 1
    return "\n".join(out_lines)


def hydrate_code_snippets(payload: dict[str, Any], project_root: Path | None) -> int:
    """Auto-populate missing code_snippet fields in lie_detector_logs from project_root."""
    if project_root is None:
        return 0
    hydrated = 0
    for item in payload.get("lie_detector_logs") or []:
        if not isinstance(item, dict):
            continue
        if str(item.get("code_snippet") or "").strip():
            continue
        code_file = str(item.get("code_file") or _extract_short_ref(str(item.get("reality") or ""))).strip()
        if not code_file:
            continue
        snippet = extract_code_snippet(project_root, code_file)
        if snippet:
            item["code_snippet"] = snippet
            if not item.get("code_file"):
                item["code_file"] = code_file
            hydrated += 1
    return hydrated


def audit_payload_completeness(d: dict[str, Any]) -> dict[str, Any]:
    """Return completeness metrics and actionable warnings so any LLM harness can self-heal."""
    warnings: list[str] = []
    lie_logs = d.get("lie_detector_logs") or []
    if not lie_logs:
        warnings.append("lie_detector_logs 为空：左侧简历测谎台缺少对质条目，请结合简历与源码补充至少 1 条穿帮或核验实录。")
    for idx, log in enumerate(lie_logs):
        if not log.get("code_snippet"):
            warnings.append(
                f"lie_detector_logs[{idx}] 缺少 code_snippet：请传 --project <目标项目目录> 自动抽取真实代码片段，或手动填入脱敏源码。"
            )
        if not log.get("bad_phrases"):
            warnings.append(
                f"lie_detector_logs[{idx}] 缺少 bad_phrases：左侧简历无法标出红色波浪虚词，请填入原句中需删除的夸大短语数组。"
            )
        if not log.get("after"):
            warnings.append(
                f"lie_detector_logs[{idx}] 缺少 after：点击「防吹牛改写 Diff」时该条无对照改写，请补充基于代码实据的改写版本。"
            )
    if not (d.get("interview_qa") or []):
        warnings.append("interview_qa 为空：L1→L3 拷打舱为空，建议预置至少 3 道绑定源码行号的连环追问翻转卡。")
    pitch = d.get("pitch_3min") or {}
    if not (pitch.get("segments") or pitch.get("full_text")):
        warnings.append("pitch_3min 为空：3 分钟口述逐字稿为空，建议补充 4 幕结构化口述稿。")
    rescue = d.get("rescue_plan") or []
    if not any(c.get("patch_hint") for c in rescue):
        warnings.append("rescue_plan 缺少 patch_hint：3 天止血板缺少可复制的最小代码补丁指引。")
    return {
        "lie_detector_count": len(lie_logs),
        "rescue_count": len(rescue),
        "qa_count": len(d.get("interview_qa") or []),
        "has_pitch": bool(pitch.get("segments") or pitch.get("full_text")),
        "warnings": warnings,
    }


def _default_out_path(project_name: str) -> Path:
    base = (Path.home() / ".project-grill").resolve()
    out = (base / _safe_slug(project_name) / "report.html").resolve()
    out.relative_to(base)
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Render interactive HTML Interview Workbench for ai-project-grill.")
    parser.add_argument("--input", "-i", help="Path to input JSON payload.")
    parser.add_argument("--stdin", action="store_true", help="Read JSON payload from stdin.")
    parser.add_argument("--project", "-p", help="Target project root for read-only auto-extraction of real code_snippet lines.")
    parser.add_argument("--out", "-o", help="Explicit output HTML path (must be outside target repo).")
    parser.add_argument("--merge", action="store_true", help="Merge new payload fields into existing report_input.json.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 2 if any workbench completeness warnings exist.")
    parser.add_argument("--open", dest="open_browser", action="store_true", help="Open report.html in default browser.")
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

    project_root = Path(args.project).expanduser().resolve() if args.project else None
    hydrated_snippets = hydrate_code_snippets(payload, project_root)
    normalized = normalize_report_data(payload)
    comp = audit_payload_completeness(normalized)

    html_doc = render_html(payload)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_doc, encoding="utf-8")
    report_url = out_path.as_uri()
    opened = False
    if args.open_browser and not os.environ.get("CI") and out_path.suffix.lower() in {".html", ".htm"}:
        has_display = sys.platform in {"win32", "darwin"} or bool(
            os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
        )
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
                "hydrated_snippets": hydrated_snippets,
                "completeness": {k: v for k, v in comp.items() if k != "warnings"},
                "warnings": comp["warnings"],
            },
            ensure_ascii=False,
        )
    )
    if args.strict and comp["warnings"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
