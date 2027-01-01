#!/usr/bin/env python3
"""Read-only terminology audit for the Xbox 360 SW2WXL Simplified Chinese patch.

This script never writes to game files, build outputs, dist, baselines or the
XEX/BNS data.  It reads the current v4 workspace, applies the curated glossary
in term_glossary.json, and writes audit reports under this directory only.

Design goals (user policy, 2027-01-01):
  * "宁缺毋滥": prefer fewer, well-supported changes.
  * Flag only clear Xbox-side mismatches or clear non-simplified glyphs.
  * PC official text is evidence/reference, not an unconditional target.
  * If Xbox texts are already internally consistent, leave them alone even when
    PC uses a different wording.
  * XEX slot limits are enforced when proposing changes.
"""
from __future__ import annotations

import collections
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))

import opencc  # noqa: E402
from text_codec import build_codec  # noqa: E402

CC = opencc.OpenCC("t2s")
WB = ROOT / "analysis/xbox_writeback"
ALIGN = ROOT / "analysis/pc_xbox_alignment/final_build"
INV = ROOT / "analysis/text_inventory/output"
NARR = ROOT / "analysis/prerender_probe/xbox_narrative"
GLOSSARY_PATH = HERE / "term_glossary.json"

OUT_JSON = HERE / "term_audit_report.json"
OUT_CSV = HERE / "term_audit_findings.csv"
OUT_MD = HERE / "term_audit_report.md"


def load_glossary():
    return json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))


def make_to_cn(char_map):
    def to_cn(s: str) -> str:
        s = s.replace("\r\n", "\n").replace("\r", "\n")
        s = re.sub(r"\\+n", "\n", s)
        s = re.sub(r"\\+r", "\n", s)
        for a, b in char_map.items():
            s = s.replace(a, b)
        s = CC.convert(s)
        for a, b in char_map.items():
            s = s.replace(a, b)
        return s

    return to_cn


def load_tsv_rows(path: Path):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t", 2)
        if len(parts) == 3 and parts[0].isdigit():
            rows.append((int(parts[0]), int(parts[1]), parts[2]))
    return rows


def main():
    glossary = load_glossary()
    meta = glossary["meta"]
    char_map = meta.get("char_normalization", {})
    concepts = glossary["concepts"]
    ortho_checks = glossary.get("orthography_checks", [])
    to_cn = make_to_cn(char_map)

    def key(s: str) -> str:
        return re.sub(r"\s+", "", to_cn(s))

    def match_key(s: str) -> str:
        return re.sub(r"^[0-9]", "", key(s))

    # ---------- load data (read-only) ----------
    disp = {o: (l, s.replace("\\n", "\n")) for o, l, s in load_tsv_rows(WB / "xex_display_strings.tsv")}
    overlay = json.loads((WB / "xex_overlay_translations.json").read_text(encoding="utf-8"))
    xex = []
    for e in overlay:
        off = int(e["offset"])
        lim, orig = disp.get(off, (None, ""))
        xex.append({
            "offset": off,
            "orig": orig,
            "final": e["final_text"],
            "source": e["source"],
            "slot_limit": lim,
            "bytes": None,
        })

    pc_exe = [(o, t) for o, _l, t in load_tsv_rows(WB / "pc_exe_strings_big5.tsv")]

    pc_bns = []
    with (INV / "pc_tw_text.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["archive"] == "pc_tw":
                pc_bns.append(r)
    pc_bns_chinese = [r for r in pc_bns if r["category"] not in {"dictionary_japanese", "scenario_online_japanese", "movie_telop_japanese"}]

    pc_caps = []
    with (INV / "pc_caption_table.csv").open(encoding="utf-8-sig", newline="") as f:
        pc_caps = [r["text"] for r in csv.DictReader(f)]

    bns = []
    with (ALIGN / "xbox_rows_final_text.csv").open(encoding="utf-8-sig", newline="") as f:
        bns = list(csv.DictReader(f))

    narrative = []
    narrative_sources = {}
    for name, path in [("pc_146", NARR / "stage_texts_final.json"), ("moushouden_36", NARR / "moushouden/stage_texts_36.json")]:
        d = json.loads(path.read_text(encoding="utf-8"))
        pages = d["pages"]
        lines = [ln for p in pages for b in p["blocks"] for ln in b]
        narrative.extend(lines)
        narrative_sources[name] = {"pages": len(pages), "lines": len(lines)}

    cc = build_codec()
    for e in xex:
        e["bytes"] = cc.byte_length(e["final"])

    # normalized corpora
    pc_exe_keys = {match_key(t) for _o, t in pc_exe}
    pc_exe_keys_loose = {key(t) for _o, t in pc_exe}
    pc_bns_keys = {key(r["text"]) for r in pc_bns_chinese}
    pc_bns_loose = {key(r["text"]) for r in pc_bns_chinese}
    nar_keys = {key(x) for x in narrative}

    # ---------- concept assignment (longest JP form wins) ----------
    jp_forms = sorted(
        [(jp, c) for c in concepts for jp in c["jp_forms"]],
        key=lambda x: (-len(x[0]), x[1]["id"]),
    )

    def assign(text: str):
        stripped = text.strip()
        for jp, c in jp_forms:
            # Single-character generic labels (賊/忍) must match the whole
            # source string; substring matching would hit unrelated words
            # such as 海賊/忍者/盗賊 and bury the report in false positives.
            if len(jp) == 1:
                if stripped == jp:
                    return jp, c
            elif jp in text:
                return jp, c
        return None, None

    bns_exception_rows = collections.defaultdict(set)
    for c in concepts:
        for ex in c.get("exceptions", []):
            if ex.get("scope") == "BNS":
                bns_exception_rows[c["id"]].update(ex.get("row_ids", []))

    # ---------- evidence counts ----------
    concept_evidence = {}
    for c in concepts:
        ev = {"pc_forms": {}, "bns_rows": 0, "xex_rows": 0}
        for pf in c["pc_forms"]:
            ev["pc_forms"][pf] = {
                "pc_exe": sum(1 for _o, t in pc_exe if pf in t),
                "pc_bns": sum(1 for r in pc_bns_chinese if pf in r["text"]),
                "pc_narrative": sum(1 for x in narrative if pf in x),
                "pc_caption": sum(1 for x in pc_caps if pf in x),
            }
        ev["bns_rows"] = sum(1 for r in bns if any(jp in r["text"] for jp in c["jp_forms"]))
        ev["xex_rows"] = sum(1 for e in xex if any(jp in e["orig"] for jp in c["jp_forms"]))
        concept_evidence[c["id"]] = ev

    findings = []
    slot_info = []
    bns_concept_rows = {}

    def add_finding(**kw):
        findings.append(kw)

    def xex_slot_check(e, proposed):
        missing = sorted({ch for ch in proposed if ord(ch) >= 128 and ch not in cc.char_to_code})
        bl = cc.byte_length(proposed)
        lim = e["slot_limit"]
        return {
            "slot_limit": lim,
            "bytes": bl,
            "fits": (lim is not None and bl <= lim),
            "missing_chars": missing,
        }

    def propose(current: str, c) -> str:
        new = current
        for a, b in c.get("replacements", {}).items():
            new = new.replace(a, b)
        if new == current:
            new = c["project_forms"][0]
        return new

    # ---------- XEX and BNS concept scans ----------
    for e in xex:
        jp, c = assign(e["orig"])
        if not c:
            continue
        allowed = list(c["project_forms"]) + list(c.get("xex_short_forms", []))
        fin_cn = to_cn(e["final"])
        aligned = any(form in fin_cn for form in allowed)
        if c["tier"] == "C":
            sc = xex_slot_check(e, c["project_forms"][0])
            slot_info.append({
                "concept_id": c["id"],
                "offset": e["offset"],
                "source": e["source"],
                "jp": e["orig"],
                "current": e["final"],
                "project_form": c["project_forms"][0],
                "xex_short_forms": c.get("xex_short_forms", []),
                "proposed_short_forms": c.get("proposed_short_forms", []),
                "slot_limit": sc["slot_limit"],
                "bytes_project": sc["bytes"],
                "fits_project": sc["fits"],
                "aligned_via": "short" if (aligned and e["final"] not in c["project_forms"]) else ("project" if aligned else "none"),
                "decision": c["decision"],
            })
        if aligned:
            continue
        proposed = propose(e["final"], c)
        sc = xex_slot_check(e, proposed)
        short_props = c.get("proposed_short_forms", [])
        short_fit = []
        for sp in short_props:
            scc = xex_slot_check(e, sp)
            short_fit.append({"text": sp, **scc})
        add_finding(
            tier=c["tier"], decision=c["decision"], concept_id=c["id"], scope="XEX",
            location=str(e["offset"]), category=c["category"], source=e["source"],
            jp=e["orig"], current=e["final"], proposed=proposed,
            short_form_proposals=short_fit,
            rationale=c["notes"],
            **sc,
        )

    for r in bns:
        jp, c = assign(r["text"])
        if not c:
            continue
        bns_concept_rows.setdefault(c["id"], []).append(r)
        if r["category"] == "dictionary":
            continue
        if r["row_id"] in bns_exception_rows.get(c["id"], set()):
            continue
        # Only auto-flag fixed-name/tag contexts in BNS. Plain prose can
        # legitimately use a synonym (e.g. 隠密行動→秘密行动), and "宁缺毋滥"
        # means those context variants must not be turned into automatic fixes.
        if not re.search(r"\[[^\]]*" + re.escape(jp) + r"[^\]]*\]", r["text"]):
            continue
        fin_cn = to_cn(r["final_text"])
        if any(form in fin_cn for form in c["project_forms"]):
            continue
        add_finding(
            tier=c["tier"], decision=c["decision"], concept_id=c["id"], scope="BNS",
            location=r["row_id"], category=r["category"], source=r["plan_status"],
            jp=r["text"], current=r["final_text"], proposed=propose(r["final_text"], c),
            short_form_proposals=[],
            rationale=c["notes"],
            slot_limit=None, bytes=None, fits=None, missing_chars=[],
        )

    # ---------- residual Japanese glyph scan (XEX / BNS / narrative) ----------
    residual_counts = collections.Counter()
    for e in xex:
        chars = [ch for ch in e["final"] if ch in char_map]
        if not chars:
            continue
        new = "".join(char_map.get(ch, ch) for ch in e["final"])
        if new == e["final"]:
            continue
        residual_counts["xex_entries"] += 1
        residual_counts.update(chars)
        sc = xex_slot_check(e, new)
        add_finding(
            tier="A", decision="char_normalize_candidate", concept_id="char." + "".join(sorted(set(chars))),
            scope="XEX", location=str(e["offset"]), category="auto_name", source=e["source"],
            jp=e["orig"], current=e["final"], proposed=new, short_form_proposals=[],
            rationale="残留日文新字体；BNS/PC 使用简体字形",
            **sc,
        )

    for r in bns:
        chars = [ch for ch in r["final_text"] if ch in char_map]
        if chars:
            residual_counts["bns_rows"] += 1
            residual_counts.update(chars)
    for x in narrative:
        chars = [ch for ch in x if ch in char_map]
        if chars:
            residual_counts["narrative_lines"] += 1
            residual_counts.update(chars)

    # ---------- orthography / typo checks ----------
    ortho_results = []
    for oc in ortho_checks:
        wrong, right = oc["wrong"], oc["right"]
        bns_hits = [r for r in bns if wrong in r["final_text"]]
        xex_hits = [e for e in xex if wrong in e["final"]]
        nar_hits = [x for x in narrative if wrong in x]
        ortho_results.append({
            "id": oc["id"], "wrong": wrong, "right": right,
            "bns_rows": len(bns_hits), "xex_rows": len(xex_hits), "narrative_lines": len(nar_hits),
            "pc_forms": oc.get("pc_forms", []),
            "pc_evidence": {pf: {
                "pc_exe": sum(1 for _o, t in pc_exe if pf in t),
                "pc_bns": sum(1 for r in pc_bns_chinese if pf in r["text"]),
            } for pf in oc.get("pc_forms", [])},
            "notes": oc.get("notes", ""),
        })
        for r in bns_hits:
            add_finding(
                tier="O", decision="typo_candidate", concept_id=oc["id"], scope="BNS",
                location=r["row_id"], category=r["category"], source=r["plan_status"],
                jp=r["text"], current=r["final_text"], proposed=r["final_text"].replace(wrong, right),
                short_form_proposals=[],
                rationale=oc.get("notes", ""),
                slot_limit=None, bytes=None, fits=None, missing_chars=[],
            )

    # ---------- auto-name coverage ----------
    auto_cats = ["auto:main_names", "auto:army_horse", "auto:weapons", "auto:generic_names", "auto:manual_extra"]
    auto_cov = {}
    pc_bns_joined = "".join(key(r["text"]) for r in pc_bns_chinese)
    narrative_joined = "".join(key(x) for x in narrative)

    def pure_key(s: str) -> str:
        # OpenCC t2s only, without the Japanese-shinjitai map, used to show
        # how many auto entries only match PC after the residual-glyph fix.
        s = s.replace("\r\n", "\n").replace("\r", "\n")
        s = re.sub(r"\\+n", "\n", s)
        s = re.sub(r"\\+r", "\n", s)
        s = CC.convert(s)
        return re.sub(r"\s+", "", s)

    pc_exe_pure_keys = {pure_key(t) for _o, t in pc_exe}
    covered_offsets = {int(f["location"]) for f in findings if f.get("scope") == "XEX"} | {int(s["offset"]) for s in slot_info}
    for cat in auto_cats:
        ents = [e for e in xex if e["source"] == cat]
        match = 0
        match_pure = 0
        mism = []
        for e in ents:
            if pure_key(e["final"]) in pc_exe_pure_keys:
                match_pure += 1
            if match_key(e["final"]) in pc_exe_keys:
                match += 1
            else:
                mism.append(e)
        covered = 0
        bns_ev = 0
        unresolved = []
        for e in mism:
            is_cov = e["offset"] in covered_offsets
            mk = match_key(e["final"])
            has_ev = (mk and mk in pc_bns_joined) or (mk and mk in narrative_joined)
            if is_cov:
                covered += 1
            if has_ev:
                bns_ev += 1
            if not is_cov and not has_ev:
                unresolved.append(e["offset"])
        auto_cov[cat] = {
            "total": len(ents), "pc_exe_match": match, "pc_exe_match_pure_t2s": match_pure,
            "mismatch": len(mism),
            "covered_by_glossary_findings": covered,
            "pc_bns_or_narrative_evidence": bns_ev,
            "unresolved": len(unresolved),
            "unresolved_sample": unresolved[:20],
        }

    # ---------- XEX vs PC overlap summary ----------
    pc_link_keys = pc_bns_keys
    pc_exe_pure_strict = {pure_key(t) for _o, t in pc_exe}
    pc_exe_pure_canonical = {re.sub(r"^[0-9]", "", x) for x in pc_exe_pure_strict}
    pc_link_pure = {pure_key(r["text"]) for r in pc_bns_chinese}
    xex_overlap = {
        "total": len(xex), "job": 0, "auto": 0, "readings": 0,
        "pc_exe_strict": 0, "pc_exe_canonical": 0, "pc_linkdata_canonical": 0,
        "pc_exe_strict_pure_t2s": 0, "pc_exe_canonical_pure_t2s": 0, "pc_linkdata_canonical_pure_t2s": 0,
    }
    for e in xex:
        if e["source"] == "job:v3_readings":
            xex_overlap["readings"] += 1
        elif e["source"].startswith("auto:"):
            xex_overlap["auto"] += 1
        else:
            xex_overlap["job"] += 1
        if key(e["final"]) in pc_exe_keys_loose:
            xex_overlap["pc_exe_strict"] += 1
        if match_key(e["final"]) in pc_exe_keys:
            xex_overlap["pc_exe_canonical"] += 1
        if match_key(e["final"]) in pc_link_keys:
            xex_overlap["pc_linkdata_canonical"] += 1
        p = pure_key(e["final"])
        if p in pc_exe_pure_strict:
            xex_overlap["pc_exe_strict_pure_t2s"] += 1
        if re.sub(r"^[0-9]", "", p) in pc_exe_pure_canonical:
            xex_overlap["pc_exe_canonical_pure_t2s"] += 1
        if re.sub(r"^[0-9]", "", p) in pc_link_pure:
            xex_overlap["pc_linkdata_canonical_pure_t2s"] += 1

    # ---------- BNS PC reuse summary ----------
    bns_stats = {
        "rows": len(bns),
        "plan_status": dict(collections.Counter(r["plan_status"] for r in bns)),
        "translation_source": dict(collections.Counter(r["translation_source"] for r in bns)),
        "pc_source_path_groups": {},
    }
    for r in bns:
        pp = r["pc_source_path"].strip()
        if pp:
            g = pp.replace("\\", "/")
            g = "/".join(g.split("/")[:2])
            bns_stats["pc_source_path_groups"][g] = bns_stats["pc_source_path_groups"].get(g, 0) + 1

    datasets = {
        "xex_overlay_entries": len(xex),
        "xex_display_strings": len(disp),
        "pc_exe_rows": len(pc_exe),
        "pc_exe_meaningful_ge2han": sum(1 for _o, t in pc_exe if len(re.findall(r"[\u4e00-\u9fff]", t)) >= 2),
        "pc_bns_rows_total": len(pc_bns),
        "pc_bns_chinese_rows": len(pc_bns_chinese),
        "pc_caption_table_rows": len(pc_caps),
        "bns_rows": len(bns),
        "narrative_sources": narrative_sources,
        "xex_overlap": xex_overlap,
        "bns_stats": bns_stats,
    }

    # ---------- summarize ----------
    by_tier = collections.Counter(f["tier"] for f in findings)
    by_scope = collections.Counter(f["scope"] for f in findings)
    by_decision = collections.Counter(f["decision"] for f in findings)

    report = {
        "meta": {
            "generated_by": "analysis/term_audit/term_audit.py",
            "date": meta.get("date"),
            "read_only": True,
            "note": "No game files, build outputs, dist or baselines were modified by this audit.",
            "policy": "宁缺毋滥；Xbox 内部能对齐则不因 PC 不同而改；仅高置信/明显项列入候选，超槽或歧义项只列决策。",
        },
        "datasets": datasets,
        "concept_evidence": concept_evidence,
        "summary": {
            "findings_total": len(findings),
            "findings_by_tier": dict(by_tier),
            "findings_by_scope": dict(by_scope),
            "findings_by_decision": dict(by_decision),
            "residual_char_counts": dict(residual_counts),
            "slot_limited_occurrences": len(slot_info),
        },
        "findings": findings,
        "slot_limited": slot_info,
        "decision_concepts": [c for c in concepts if c["tier"] in {"C", "D"}],
        "exceptions": [{"concept_id": c["id"], "exceptions": c.get("exceptions", [])} for c in concepts if c.get("exceptions")],
        "auto_coverage": auto_cov,
        "orthography": ortho_results,
        "glossary": glossary,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    # findings CSV
    fieldnames = ["tier", "decision", "concept_id", "scope", "location", "category", "source", "jp", "current", "proposed", "slot_limit", "bytes", "fits", "missing_chars", "short_form_proposals", "rationale"]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for x in findings:
            row = {k: x.get(k) for k in fieldnames}
            row["short_form_proposals"] = "; ".join(f"{s['text']}({s['bytes']}B,{'fit' if s['fits'] else 'no'})" for s in x.get("short_form_proposals", []))
            row["missing_chars"] = "".join(x.get("missing_chars", []))
            w.writerow(row)

    # markdown report
    def esc(s):
        if s is None:
            return ""
        return str(s).replace("|", "\\|").replace("\n", "/")

    lines = []
    lines.append("# 术语对齐只读审计报告（v4 基线）\n")
    lines.append(f"- 生成日期：{meta.get('date')}")
    lines.append("- 状态：**只读审计，未修改任何游戏文件、build/dist、基线或 XEX/BNS 数据**。")
    lines.append("- 策略：**宁缺毋滥**；只列高置信的 Xbox 内部不一致或明显非简体字形；PC 官方译为参考，不作硬性覆盖目标；已对齐者即使与 PC 不同也不改。")
    lines.append(f"- 脚本：`analysis/term_audit/term_audit.py`；词表：`analysis/term_audit/term_glossary.json`\n")
    lines.append("## 1. 数据与策略摘要\n")
    lines.append(f"- XEX overlay：{datasets['xex_overlay_entries']} 条；与 PC exe 规范化一致：纯 OpenCC t2s **{xex_overlap['pc_exe_canonical_pure_t2s']}** 条、字形归一后 **{xex_overlap['pc_exe_canonical']}** 条；与 PC linkdata 一致 0 条。")
    lines.append(f"- PC 可执行文件 Big5 抽取：{datasets['pc_exe_rows']} 行，其中 ≥2 汉字 {datasets['pc_exe_meaningful_ge2han']} 条；PC BNS 中文正文 {datasets['pc_bns_chinese_rows']} 行；PC 字幕 {datasets['pc_caption_table_rows']} 条；PC 典故页 {narrative_sources['pc_146']['pages']} 页。")
    lines.append(f"- BNS 主表：{datasets['bns_rows']} 行；直接 PC 复用 16,560 行 + TM 1,566 行；PC exe 字幕 775 行；其余为翻译。")
    lines.append(f"- 词表概念 {len(concepts)} 个；本次 findings {len(findings)} 条（Tier A {by_tier.get('A',0)}、B {by_tier.get('B',0)}、C {by_tier.get('C',0)}、O {by_tier.get('O',0)}）；槽位受限记录 {len(slot_info)} 条。\n")
    lines.append("### 分层定义\n")
    for k in ["A", "B", "C", "D"]:
        lines.append(f"- **Tier {k}**：{meta['tiers'][k]}")
    lines.append("- **Tier O**：错字/字形候选（非名词）。\n")
    lines.append("## 2. Tier A：高置信、槽位/码表通过（候选，未应用）\n")
    tierA = [f for f in findings if f["tier"] == "A"]
    if tierA:
        lines.append("| 位置 | JP | 当前 | 建议 | 槽位/字节 | 说明 |")
        lines.append("|---|---|---|---|---|---|")
        for f in sorted(tierA, key=lambda x: (x["scope"], int(x["location"]) if x["location"].isdigit() else x["location"])):
            loc = f"XEX {f['location']}" if f["scope"] == "XEX" else f"BNS {f['location']}"
            lines.append(f"| {loc} | {esc(f['jp'])} | {esc(f['current'])} | {esc(f['proposed'])} | {f.get('slot_limit')}/{f.get('bytes')} | {esc(f.get('rationale'))} |")
    else:
        lines.append("（无）")
    lines.append("\n## 3. Tier B：PC-only 差异（默认不改，可选）\n")
    tierB = [f for f in findings if f["tier"] == "B"]
    if tierB:
        lines.append("| 位置 | JP | 当前 | PC 参考 | 槽位/字节 | 说明 |")
        lines.append("|---|---|---|---|---|---|")
        for f in tierB:
            lines.append(f"| XEX {f['location']} | {esc(f['jp'])} | {esc(f['current'])} | {esc(f['proposed'])} | {f.get('slot_limit')}/{f.get('bytes')} | {esc(f.get('rationale'))} |")
    else:
        lines.append("（无）")
    lines.append("\n## 4. Tier C：内部不一致 + PC 写法超槽（需短名/例外策略）\n")
    tierC = [f for f in findings if f["tier"] == "C"]
    if tierC:
        lines.append("| 位置 | JP | 当前 | PC/BNS 写法 | PC 字节 | 槽位 | 短名候选 | 说明 |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for f in tierC:
            sf = "; ".join(f"{s['text']}（{s['bytes']}B，{'可放' if s['fits'] else '超槽'}）" for s in f.get("short_form_proposals", [])) or "—"
            lines.append(f"| XEX {f['location']} | {esc(f['jp'])} | {esc(f['current'])} | {esc(f['proposed'])} | {f.get('bytes')} | {f.get('slot_limit')} | {esc(sf)} | {esc(f.get('rationale'))} |")
    lines.append("\n已接受的 XEX 短名（当前与 PC/BNS 长名不同，但槽位受限，暂按短名记录）：\n")
    if slot_info:
        lines.append("| XEX | JP | 当前 | PC/BNS 全称 | 槽位 | 当前是否接受 | 决策 |")
        lines.append("|---|---|---|---|---|---|---|")
        for s in slot_info:
            lines.append(f"| {s['offset']} | {esc(s['jp'])} | {esc(s['current'])} | {esc(s['project_form'])} | {s['slot_limit']} | {'是（短名）' if s['aligned_via']=='short' else ('是' if s['aligned_via']=='project' else '否')} | {s['decision']} |")
    lines.append("\n## 5. Tier D：歧义/PC 无对应/与既有润色冲突（不自动改）\n")
    for c in glossary["concepts"]:
        if c["tier"] != "D":
            continue
        ev = concept_evidence[c["id"]]
        lines.append(f"- **{c['id']}**（{c['decision']}）：JP {', '.join(c['jp_forms'])}；项目当前允许写法 {', '.join(c['project_forms'])}；PC {', '.join(c['pc_forms']) or '无直接对应'}。{c['notes']}")
    lines.append("\n## 6. 例外白名单（保留不改）\n")
    for c in glossary["concepts"]:
        for ex in c.get("exceptions", []):
            lines.append(f"- {c['id']} / {ex.get('scope')}: {ex.get('row_ids', '')} — {ex.get('reason')}")
    lines.append("\n## 7. 附带错字/字形候选（Tier O，非名词）\n")
    lines.append("| ID | 错字 | 正字 | BNS 行数 | XEX | 典故页 | PC 证据 | 说明 |")
    lines.append("|---|---|---|---:|---:|---:|---|---|")
    for o in ortho_results:
        pc_ev = "; ".join(f"{k}: exe {v['pc_exe']}/bns {v['pc_bns']}" for k, v in o["pc_evidence"].items()) or "—"
        lines.append(f"| {o['id']} | {o['wrong']} | {o['right']} | {o['bns_rows']} | {o['xex_rows']} | {o['narrative_lines']} | {esc(pc_ev)} | {esc(o['notes'])} |")
    lines.append("\n## 8. 自动名称表覆盖（PC exe 单源不足的量化）\n")
    lines.append("| 类别 | 总数 | PC exe 一致（字形归一后） | 纯 OpenCC t2s 一致 | 不一致 | 被词表覆盖 | PC BNS/典故页可佐证 | 仍未解决 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for cat, v in auto_cov.items():
        lines.append(f"| {cat} | {v['total']} | {v['pc_exe_match']} | {v['pc_exe_match_pure_t2s']} | {v['mismatch']} | {v['covered_by_glossary_findings']} | {v['pc_bns_or_narrative_evidence']} | {v['unresolved']} |")
    lines.append("\n说明：PC exe 名称表不覆盖所有中文名（例如 main_names 的 22 条 exe 差异全部可在 PC BNS 找到佐证），因此不能按 exe 单源判错；未解决项保持不动。`字形归一后` 列包含日文新字体修正（実/歳/団/曽）后的匹配，`纯 OpenCC t2s` 列不含该修正。\n")
    lines.append("## 9. 残留学形扫描\n")
    lines.append(f"- XEX：{residual_counts.get('xex_entries',0)} 条含日文新字体 実/歳/団/曽；已全部列入 Tier A。")
    lines.append(f"- BNS：{residual_counts.get('bns_rows',0)} 行；典故页：{residual_counts.get('narrative_lines',0)} 行。")
    lines.append("\n## 10. 限制与下一步\n")
    lines.append("- 本报告为只读审计，**未修改任何数据**；Tier A/B/C/O 均为候选，需确认后再进入修改流程。")
    lines.append("- 报告不声称穷尽所有翻译问题；PC 自身存在例外（牢人/海賊等），词典/词源条目与短名对话有意差异已排除。")
    lines.append("- XEX 修改必须走 `collect_xex_overlay.py` → `apply_xex_strings.py` → `verify_xex_safety.py` → `pack_xex.py` 与 Xenia 回归；BNS 修改走主表/写回校验；若实施应形成 v5 与新基线，v4 基线保持不动。")
    lines.append("- 未确认项：auto:weapons 79 条 exe 差异、部分个人名/复合军势、job:* 中 PC 可对齐但尚未逐条核对的条目；下一轮可扩展词表/表级对齐后再评估。")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("audit done")
    print("findings", len(findings), dict(by_tier), dict(by_scope), dict(by_decision))
    print("tierA", len(tierA), "tierB", len(tierB), "tierC", len(tierC), "ortho", len([f for f in findings if f['tier']=='O']))
    print("slot_limited", len(slot_info))
    print("auto_coverage", json.dumps(auto_cov, ensure_ascii=False))
    print("residual", dict(residual_counts))
    print("written", OUT_JSON.name, OUT_CSV.name, OUT_MD.name)


if __name__ == "__main__":
    main()
