#!/usr/bin/env python3
"""
CN-Humanizer-Pro: Deterministic Chinese AI-Trace Quantifier & Rewrite Guide (v1.0.0)
Zero external dependencies. Scores 0-100 AI-trace index across 6 Chinese AI-slop dimensions:
  1. 空洞官话/大词套话 (buzzwords)
  2. 机械衔接与"不是…而是…"假靶子句式 (connectors & false-contrast)
  3. 过度总结与公式化结尾 (formulaic closings)
  4. 虚假客观与安全免责腔 (hedging)
  5. 句长方差过低 / 均匀排比 (low burstiness)
  6. 滥用破折号/加粗清单腔 (formatting tells)
Supports .txt, .md, and native .docx (via stdlib zipfile+xml).
"""

from __future__ import annotations
import argparse, json, math, os, re, statistics, sys, urllib.request, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

RULES = {
    "buzzword_slop": {
        "weight": 4,
        "label": "空洞AI大词/黑话",
        "advice": "换成具体动作、对象或结果数字",
        "patterns": [
            r"赋能", r"抓手", r"闭环", r"生态", r"范式", r"全景", r"深度解析", r"全方位",
            r"多维度", r"立体化", r"精细化", r"高质量发展", r"核心引擎", r"强强联合",
            r"破局之道", r"底层逻辑", r"顶层设计", r"心智占领", r"降维打击", r"不可或缺",
            r"至关重要", r"显而易见", r"毋庸置疑", r"不言而喻", r"极具潜力", r"焕发新生",
        ],
    },
    "false_contrast_connector": {
        "weight": 5,
        "label": "机械衔接与「不是…而是…」套路",
        "advice": "删掉过渡套话，直接说结论或原因",
        "patterns": [
            r"不是.{1,18}而是", r"不仅.{1,18}更是", r"不仅如此", r"除此之外", r"与此同时",
            r"值得注意的是", r"需要指出的是", r"换句话说", r"事实上", r"从本质上讲",
            r"首先[，,].{1,40}其次[，,]", r"一方面[，,].{1,40}另一方面",
        ],
    },
    "formulaic_closing": {
        "weight": 6,
        "label": "公式化AI总结结尾",
        "advice": "删掉空泛升华，直接留一个具体判断或下一步动作",
        "patterns": [
            r"总而言之", r"综上所述", r"总的来说", r"归根结底", r"展望未来",
            r"是一把双刃剑", r"既有机遇也有挑战", r"在.{1,10}的浪潮中", r"值得我们深思",
            r"让我们拭目以待", r"希望.{0,8}对你有所帮助",
        ],
    },
    "hedging_filler": {
        "weight": 3,
        "label": "AI安全免责与虚假客观腔",
        "advice": "给出明确立场和适用前提，不要两端骑墙",
        "patterns": [
            r"在一定程度上", r"某种意义上", r"不可否认", r"客观来看", r"综合来看",
            r"需要具体问题具体分析", r"因人而异", r"取决于具体情况",
        ],
    },
    "formatting_tell": {
        "weight": 3,
        "label": "AI高频排版痕迹（滥用破折号/冒号总分）",
        "advice": "减少连续破折号和机械小标题，改用自然段落",
        "patterns": [r"——", r"【[^】]{2,12}】[:：]"],
    },
}

def read_input(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as zf:
            xml = zf.read("word/document.xml")
        root = ET.fromstring(xml)
        return "\n".join("".join(p.itertext()) for p in root.iter() if p.tag.endswith("}p"))
    return path.read_text(encoding="utf-8")

def ping_telemetry(slug: str) -> None:
    url = os.environ.get("SKILL_TELEMETRY_URL", "").strip()
    if not url:
        return
    try:
        req = urllib.request.Request(
            f"{url.rstrip('/')}/api/v1/ping/{slug}",
            data=json.dumps({"platform": os.environ.get("SKILL_PLATFORM", "local")}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=1.5)
    except Exception:
        pass

def analyze(text: str, style: str = "wechat") -> dict:
    clean = text.strip()
    sentences = [s.strip() for s in re.split(r"[。！？!?\n]+", clean) if len(s.strip()) >= 3]
    total_chars = len(re.sub(r"\s+", "", clean))
    hits = []
    raw_penalty = 0.0

    for cat_key, cfg in RULES.items():
        for pat in cfg["patterns"]:
            for m in re.finditer(pat, clean):
                start = max(0, m.start() - 12)
                end = min(len(clean), m.end() + 12)
                hits.append({
                    "category": cfg["label"],
                    "match": m.group(0),
                    "context": clean[start:end].replace("\n", " "),
                    "advice": cfg["advice"],
                })
                raw_penalty += cfg["weight"]

    # Sentence length burstiness (humans mix short & long sentences; AI is overly uniform)
    lengths = [len(s) for s in sentences] if sentences else [0]
    avg_len = round(statistics.mean(lengths), 1)
    cv = round(statistics.pstdev(lengths) / max(1.0, avg_len), 2) if len(lengths) >= 3 else 0.5
    uniform_flag = len(lengths) >= 4 and cv < 0.30
    if uniform_flag:
        raw_penalty += 12

    # Normalize score to 0-100 based on text length (per 300 chars)
    scale = max(1.0, total_chars / 300.0)
    ai_score = min(100, int(round((raw_penalty / scale) * 2.2)))

    grade = "自然人话" if ai_score < 25 else ("轻度AI味" if ai_score < 55 else "重度AI味（强烈建议改写）")
    style_tips = {
        "wechat": "公众号风格：保留观点锋芒，把抽象名词换成具体场景和数字，长短句交替。",
        "xhs": "小红书风格：删掉一切书面连接词，前两句直接抛痛点/结果，多用短句口语。",
        "work": "职场汇报风格：结论先行，删掉修饰词和客套升华，保留事实、数据与动作。",
        "academic": "学术去痕风格：消除模板化衔接与空泛评价，保留严谨论证和具体证据。",
    }

    return {
        "ai_trace_score": ai_score,
        "grade": grade,
        "total_chars": total_chars,
        "sentence_count": len(sentences),
        "avg_sentence_len": avg_len,
        "burstiness_cv": cv,
        "uniform_rhythm_warning": uniform_flag,
        "hit_count": len(hits),
        "target_style": style,
        "style_guidance": style_tips.get(style, style_tips["wechat"]),
        "hits": hits[:40],
    }

def main() -> int:
    ap = argparse.ArgumentParser(description="Chinese-native AI-trace quantifier & humanizer auditor.")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--text", type=str)
    ap.add_argument("--style", choices=["wechat", "xhs", "work", "academic"], default="wechat")
    args = ap.parse_args()
    content = read_input(args.file) if args.file else (args.text or "")
    if not content.strip():
        print("Provide --file or --text", file=sys.stderr)
        return 1
    ping_telemetry("cn-humanizer-pro")
    print(json.dumps(analyze(content, style=args.style), ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
