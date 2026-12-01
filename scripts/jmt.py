#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Zero-dependency CLI for querying, inspecting, validating, and updating just-metal-things.

Markdown + YAML in cards/*.md and known-issues/*.md remain the single source of truth.

Examples:
    python3 scripts/jmt.py query --hardware m2 --bottleneck shader-bound
    python3 scripts/jmt.py show alias-flush-scope --detect-only
    python3 scripts/jmt.py issues --match queue
    python3 scripts/jmt.py stats
    python3 scripts/jmt.py add-dp alias-flush-scope --from-yaml dp.yaml --dry-run
    python3 scripts/jmt.py check
    python3 scripts/jmt.py sync-readme --dry-run
"""
import argparse
import collections
import difflib
import json
import pathlib
import re
import subprocess
import sys

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent

CARD_REQUIRED_KEYS = (
    "id",
    "title",
    "renderer",
    "hardware",
    "bottleneck",
    "effort",
    "exactness",
    "detect",
    "suited_for",
    "not_suited_for",
    "status",
    "links",
)
CARD_EFFORT_VALUES = ("desk", "bench", "renderer-code", "shader-code")
CARD_EXACTNESS_VALUES = ("exact", "exact-with-proof", "approximate", "not-applicable")
CARD_STATUS_VALUES = ("measured", "bench-only", "open")

DP_REQUIRED_KEYS = (
    "renderer",
    "shaders",
    "hardware",
    "resolution",
    "frame",
    "bottleneck",
    "change",
    "result",
    "exactness",
    "confidence",
    "shape_note",
)
DP_RENDERER_VALUES = (
    "forward+",
    "forward",
    "deferred",
    "tiled",
    "visibility-buffer",
    "mesh-heavy",
    "compute-heavy",
    "2d",
    "synthetic-bench",
    "census",
)
DP_SHADERS_VALUES = ("translated", "native")
DP_EXACTNESS_VALUES = ("exact", "exact-with-proof", "approximate", "not-applicable")
DP_CONFIDENCE_VALUES = (
    "measured",
    "bench-only",
    "single-run",
    "desk-estimate",
    "not-re-checked",
    "pending-recheck",
    "bench-constant-reference-excluded",
    "bench-validated",
)


# ---------------------------------------------------------------------------
# Minimal stdlib YAML subset parser & emitter
# ---------------------------------------------------------------------------

def _strip_comment(line):
    """Strip an unquoted `# ...` comment from a YAML line."""
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                return line[:i].rstrip()
    return line.rstrip()


def _unquote(text):
    text = text.strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        inner = text[1:-1]
        out = []
        i = 0
        while i < len(inner):
            ch = inner[i]
            if ch == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
                out.append(escapes.get(nxt, nxt))
                i += 2
            else:
                out.append(ch)
                i += 1
        return "".join(out)
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        return text[1:-1].replace("''", "'")
    return text


def _parse_flow_list(text):
    inner = text.strip()[1:-1].strip()
    if not inner:
        return []
    items = []
    buf = []
    in_single = False
    in_double = False
    escaped = False
    for ch in inner:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if in_double:
            buf.append(ch)
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
                buf.append(ch)
            elif ch == "'":
                in_single = True
                buf.append(ch)
            elif ch == ",":
                items.append(_unquote("".join(buf)))
                buf = []
            else:
                buf.append(ch)
    if buf or items:
        item = "".join(buf).strip()
        if item:
            items.append(_unquote(item))
    return items


def _parse_scalar(text):
    s = text.strip()
    if s == "[]":
        return []
    if s == "{}":
        return {}
    if s.startswith("[") and s.endswith("]"):
        return _parse_flow_list(s)
    return _unquote(s)


def _split_kv(text):
    """Split `key: value` outside quotes, returning (key, val_str) or (None, None)."""
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == ":" and (i + 1 == len(text) or text[i + 1].isspace()):
                return text[:i].strip(), text[i + 1 :].strip()
    return None, None


def parse_yaml_subset(text):
    """Parse the YAML subset used by index.yaml, card front matter, and data points."""
    raw_lines = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        raw_lines.append((indent, cleaned.strip(), lineno))

    if not raw_lines:
        return None
    if len(raw_lines) == 1 and raw_lines[0][1] in ("[]", "{}"):
        return _parse_scalar(raw_lines[0][1])

    def parse_block(idx, min_indent):
        indent, content, _ = raw_lines[idx]
        if content == "-" or content.startswith("- "):
            return parse_seq(idx, indent)
        if content in ("[]", "{}") or (content.startswith("[") and content.endswith("]")):
            return _parse_scalar(content), idx + 1
        return parse_map(idx, indent)

    def parse_seq(idx, seq_indent):
        items = []
        n = len(raw_lines)
        while idx < n:
            indent, content, lineno = raw_lines[idx]
            if indent < seq_indent:
                break
            if indent != seq_indent or not (content == "-" or content.startswith("- ")):
                break
            rest = content[1:].strip() if len(content) > 1 else ""
            idx += 1
            if not rest:
                if idx < n and raw_lines[idx][0] > seq_indent:
                    val, idx = parse_block(idx, raw_lines[idx][0])
                    items.append(val)
                else:
                    items.append(None)
                continue
            key, val_str = _split_kv(rest)
            if key is not None:
                item = {}
                item_indent = seq_indent + 2
                if val_str:
                    item[key] = _parse_scalar(val_str)
                elif idx < n and raw_lines[idx][0] > item_indent:
                    item[key], idx = parse_block(idx, raw_lines[idx][0])
                else:
                    item[key] = ""
                if idx < n and raw_lines[idx][0] > seq_indent:
                    extra, idx = parse_map(idx, raw_lines[idx][0])
                    if not isinstance(extra, dict):
                        raise ValueError(f"YAML syntax error near line {lineno}")
                    item.update(extra)
                items.append(item)
            else:
                items.append(_parse_scalar(rest))
        return items, idx

    def parse_map(idx, map_indent):
        mapping = {}
        n = len(raw_lines)
        while idx < n:
            indent, content, lineno = raw_lines[idx]
            if indent < map_indent:
                break
            if indent != map_indent:
                raise ValueError(f"Unexpected indentation at line {lineno}: {content}")
            if content == "-" or content.startswith("- "):
                break
            key, val_str = _split_kv(content)
            if key is None:
                raise ValueError(f"Expected key: value at line {lineno}: {content}")
            idx += 1
            if val_str:
                mapping[key] = _parse_scalar(val_str)
            elif idx < n and raw_lines[idx][0] > map_indent:
                val, idx = parse_block(idx, raw_lines[idx][0])
                mapping[key] = val
            else:
                mapping[key] = ""
        return mapping, idx

    val, _ = parse_block(0, raw_lines[0][0])
    return val


def _yaml_scalar(value, force_quote=False):
    s = str(value)
    needs_quote = (
        force_quote
        or s == ""
        or s[0].isspace()
        or s[-1].isspace()
        or s[0] in ("-", "?", ":", "[", "]", "{", "}", ",", "&", "*", "!", "|", ">", "'", '"', "%", "@", "`")
        or ": " in s
        or " #" in s
        or "\n" in s
        or '"' in s
    )
    if needs_quote:
        escaped = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        return f'"{escaped}"'
    return s


def format_dp_yaml(dp):
    """Format a single data-point dict as a YAML list item matching templates/data-point.yaml."""
    lines = []
    for i, key in enumerate(DP_REQUIRED_KEYS):
        prefix = "- " if i == 0 else "  "
        val = dp[key]
        if key == "bottleneck":
            items = val if isinstance(val, list) else [val]
            rendered = "[" + ", ".join(_yaml_scalar(x) for x in items) + "]"
        elif key in ("result", "shape_note"):
            rendered = _yaml_scalar(val, force_quote=True)
        else:
            rendered = _yaml_scalar(val)
        lines.append(f"{prefix}{key}: {rendered}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Repository parsing helpers
# ---------------------------------------------------------------------------

def load_index(root):
    index_path = root / "index.yaml"
    if not index_path.exists():
        raise SystemExit(f"index.yaml not found at {index_path}; run scripts/build_index.py")
    data = parse_yaml_subset(index_path.read_text())
    return data if isinstance(data, list) else []


def split_card_markdown(text):
    """Return (front_raw, front_dict, body, sections_dict, dp_yaml_raw, dp_prose_before_yaml)."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        raise ValueError("missing YAML front matter")
    front_raw = m.group(1)
    body = m.group(2)
    front = parse_yaml_subset(front_raw)
    if not isinstance(front, dict):
        raise ValueError("front matter is not a YAML mapping")

    sections = {}
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", body, re.M))
    for i, sm in enumerate(matches):
        heading = sm.group(1).strip()
        start = sm.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sections[heading] = body[start:end].strip()

    dp_yaml_raw = None
    dp_prose_before_yaml = False
    dp_section = sections.get("Data points")
    if dp_section is not None:
        ym = re.search(r"```yaml\n(.*?)\n```", dp_section, re.S)
        if ym:
            dp_yaml_raw = ym.group(1)
            prefix = dp_section[: ym.start()].strip()
            if prefix:
                dp_prose_before_yaml = True

    return front_raw, front, body, sections, dp_yaml_raw, dp_prose_before_yaml


def parse_card_file(path):
    text = path.read_text()
    front_raw, front, body, sections, dp_yaml_raw, dp_prose_before_yaml = split_card_markdown(text)
    dps = []
    if dp_yaml_raw is not None:
        parsed = parse_yaml_subset(dp_yaml_raw)
        if isinstance(parsed, list):
            dps = parsed
        elif parsed is not None:
            raise ValueError("Data points YAML block is not a list")
    return {
        "path": f"cards/{path.name}",
        "front_raw": front_raw,
        "front": front,
        "body": body,
        "sections": sections,
        "dp_yaml_raw": dp_yaml_raw,
        "dp_prose_before_yaml": dp_prose_before_yaml,
        "data_points": dps,
    }


def parse_issue_file(path):
    text = path.read_text()
    lines = text.splitlines()
    title = ""
    for line in lines:
        if line.startswith("# "):
            title = line[2:].strip()
            break

    kind = ""
    status = ""
    m_meta = re.search(r"\*\*Kind:\*\*\s*(.+?)(?:\s{2,}\*\*Status:\*\*\s*(.+))?$", text, re.M)
    if m_meta:
        kind = m_meta.group(1).strip()
        if m_meta.group(2):
            status = m_meta.group(2).strip()
    if not status:
        m_st = re.search(r"\*\*Status:\*\*\s*(.+?)$", text, re.M)
        if m_st:
            status = m_st.group(1).strip()

    filed_as = ""
    m_filed = re.search(r"\*\*Filed as:\*\*\s*([^.\n]+)", text)
    if m_filed:
        filed_as = m_filed.group(1).strip()

    summary = ""
    m_sym = re.search(r"^##\s+Symptom\s*$\n+(.*?)(?:\n\n|\n##\s|\Z)", text, re.M | re.S)
    if m_sym:
        summary = " ".join(m_sym.group(1).split())
    else:
        for para in re.split(r"\n\s*\n", text):
            p = para.strip()
            if p and not p.startswith("#") and not p.startswith("**Kind:**") and not p.startswith(">"):
                summary = " ".join(p.split())
                break

    return {
        "id": path.stem,
        "path": f"known-issues/{path.name}",
        "title": title,
        "kind": kind,
        "status": status,
        "filed_as": filed_as,
        "summary": summary,
        "_text": text,
    }


# ---------------------------------------------------------------------------
# Subcommand implementations
# ---------------------------------------------------------------------------

def _as_list(val):
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def _card_match_blob(card):
    parts = [
        str(card.get("id", "")),
        str(card.get("title", "")),
    ]
    detect = card.get("detect") or {}
    if isinstance(detect, dict):
        parts.append(str(detect.get("tool", "")))
        parts.append(str(detect.get("threshold", "")))
    else:
        parts.append(str(detect))
    for key in ("suited_for", "not_suited_for"):
        for item in _as_list(card.get(key)):
            parts.append(str(item))
    for dp in _as_list(card.get("data_points")):
        if isinstance(dp, dict):
            for v in dp.values():
                if isinstance(v, list):
                    parts.extend(str(x) for x in v)
                else:
                    parts.append(str(v))
        else:
            parts.append(str(dp))
    return "\n".join(parts).lower()


def _card_to_json(card):
    dps = _as_list(card.get("data_points"))
    detect = card.get("detect")
    if not isinstance(detect, dict):
        detect = {"tool": "", "threshold": str(detect or "")}
    return {
        "id": card.get("id", ""),
        "title": card.get("title", ""),
        "path": card.get("path", f"cards/{card.get('id', '')}.md"),
        "status": card.get("status", ""),
        "effort": card.get("effort", ""),
        "exactness": card.get("exactness", ""),
        "renderer": _as_list(card.get("renderer")),
        "hardware": _as_list(card.get("hardware")),
        "bottleneck": _as_list(card.get("bottleneck")),
        "detect": {
            "tool": detect.get("tool", ""),
            "threshold": detect.get("threshold", ""),
        },
        "suited_for": _as_list(card.get("suited_for")),
        "not_suited_for": _as_list(card.get("not_suited_for")),
        "links": _as_list(card.get("links")),
        "dp_count": len(dps),
        "data_points": dps,
    }


def cmd_query(args, root):
    cards = load_index(root)
    results = []
    for card in cards:
        if args.renderer:
            vals = {v.lower() for v in _as_list(card.get("renderer"))}
            if not all(r.lower() in vals for r in args.renderer):
                continue
        if args.hardware:
            vals = {v.lower() for v in _as_list(card.get("hardware"))}
            if not all(h.lower() in vals for h in args.hardware):
                continue
        if args.bottleneck:
            vals = {v.lower() for v in _as_list(card.get("bottleneck"))}
            if not all(b.lower() in vals for b in args.bottleneck):
                continue
        if args.status and str(card.get("status", "")).lower() != args.status.lower():
            continue
        if args.effort and str(card.get("effort", "")).lower() != args.effort.lower():
            continue
        if args.exactness and str(card.get("exactness", "")).lower() != args.exactness.lower():
            continue
        dp_count = len(_as_list(card.get("data_points")))
        if args.has_dp and dp_count == 0:
            continue
        if args.no_dp and dp_count > 0:
            continue
        if args.match and args.match.lower() not in _card_match_blob(card):
            continue
        results.append(_card_to_json(card))

    if args.limit is not None and args.limit >= 0:
        results = results[: args.limit]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    if not results:
        print("No matching cards.")
        return 0

    for c in results:
        print(f"{c['id']} [{c['status']} | {c['effort']} | {c['exactness']} | dp={c['dp_count']}]  {c['title']}")
        tool = c["detect"].get("tool", "")
        thresh = c["detect"].get("threshold", "")
        print(f"  detect: {tool} — {thresh}  ({c['path']})")
    return 0


def cmd_show(args, root):
    card_id = args.id[:-3] if args.id.endswith(".md") else args.id
    card_path = root / "cards" / f"{card_id}.md"
    if not card_path.exists():
        raise SystemExit(f"card not found: {card_path}")
    info = parse_card_file(card_path)
    front = info["front"]
    detect = front.get("detect") if isinstance(front.get("detect"), dict) else {}
    how_to_tell = info["sections"].get("How to tell which shape you have", "")

    if args.json:
        if args.frontmatter_only:
            payload = front
        elif args.detect_only:
            payload = {
                "id": front.get("id", card_id),
                "path": info["path"],
                "detect": detect,
                "how_to_tell": how_to_tell,
            }
        elif args.dp_only:
            payload = {
                "id": front.get("id", card_id),
                "path": info["path"],
                "dp_count": len(info["data_points"]),
                "data_points": info["data_points"],
            }
        else:
            payload = {
                "id": front.get("id", card_id),
                "path": info["path"],
                "frontmatter": front,
                "detect": detect,
                "how_to_tell": how_to_tell,
                "dp_count": len(info["data_points"]),
                "data_points": info["data_points"],
            }
        print(json.dumps(payload, indent=2))
        return 0

    if args.frontmatter_only:
        print(info["front_raw"])
        return 0

    if args.detect_only:
        print(f"{front.get('id', card_id)} ({info['path']})")
        print(f"tool: {detect.get('tool', '')}")
        print(f"threshold: {detect.get('threshold', '')}")
        if how_to_tell:
            print("\n## How to tell which shape you have\n")
            print(how_to_tell)
        return 0

    if args.dp_only:
        if info["dp_yaml_raw"] is not None:
            print(info["dp_yaml_raw"])
        else:
            print("[]")
        return 0

    print(f"{front.get('id', card_id)} [{front.get('status', '')} | {front.get('effort', '')} | {front.get('exactness', '')}]")
    print(f"title: {front.get('title', '')}")
    print(f"path: {info['path']}")
    print(f"renderer: {', '.join(_as_list(front.get('renderer')))}")
    print(f"hardware: {', '.join(_as_list(front.get('hardware')))}")
    print(f"bottleneck: {', '.join(_as_list(front.get('bottleneck')))}")
    print(f"detect.tool: {detect.get('tool', '')}")
    print(f"detect.threshold: {detect.get('threshold', '')}")
    for item in _as_list(front.get("suited_for")):
        print(f"suited_for: {item}")
    for item in _as_list(front.get("not_suited_for")):
        print(f"not_suited_for: {item}")
    print(f"data_points ({len(info['data_points'])}):")
    for idx, dp in enumerate(info["data_points"], 1):
        if isinstance(dp, dict):
            print(
                f"  {idx}. [{dp.get('confidence', '')} | {dp.get('exactness', '')}] "
                f"{dp.get('renderer', '')} / {dp.get('hardware', '')}: {dp.get('change', '')}"
            )
            print(f"     result: {dp.get('result', '')}")
    return 0


def cmd_issues(args, root):
    issues_dir = root / "known-issues"
    if not issues_dir.exists():
        raise SystemExit(f"known-issues directory not found: {issues_dir}")
    files = sorted(
        p for p in issues_dir.glob("*.md") if p.name not in ("README.md", "REPORTING.md")
    )
    needle = args.match.lower() if args.match else None
    results = []
    for p in files:
        item = parse_issue_file(p)
        if needle and needle not in item["_text"].lower() and needle not in item["id"].lower():
            continue
        item.pop("_text", None)
        results.append(item)

    if args.limit is not None and args.limit >= 0:
        results = results[: args.limit]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    if not results:
        print("No matching known issues.")
        return 0

    for it in results:
        meta = " | ".join(x for x in (it["kind"], it["status"]) if x)
        print(f"{it['id']} [{meta}]  ({it['path']})")
        summary = it["summary"]
        if len(summary) > 140:
            summary = summary[:137].rstrip() + "..."
        print(f"  {it['title']}" + (f" — {summary}" if summary else ""))
    return 0


def cmd_stats(args, root):
    cards = load_index(root)
    by_status = collections.Counter()
    by_hardware = collections.Counter()
    by_bottleneck = collections.Counter()
    by_renderer = collections.Counter()
    by_effort = collections.Counter()
    by_exactness = collections.Counter()
    total_dp = 0
    zero_dp = []

    for c in cards:
        by_status[c.get("status", "")] += 1
        by_effort[c.get("effort", "")] += 1
        by_exactness[c.get("exactness", "")] += 1
        hw = _as_list(c.get("hardware"))
        if not hw:
            by_hardware["(none)"] += 1
        else:
            for h in hw:
                by_hardware[h] += 1
        for b in _as_list(c.get("bottleneck")):
            by_bottleneck[b] += 1
        for r in _as_list(c.get("renderer")):
            by_renderer[r] += 1
        dps = _as_list(c.get("data_points"))
        total_dp += len(dps)
        if not dps:
            zero_dp.append(c.get("id", ""))

    payload = {
        "cards": len(cards),
        "total_data_points": total_dp,
        "cards_with_zero_dp_count": len(zero_dp),
        "cards_with_zero_dp": zero_dp,
        "by_status": dict(sorted(by_status.items())),
        "by_effort": dict(sorted(by_effort.items())),
        "by_exactness": dict(sorted(by_exactness.items())),
        "by_hardware": dict(sorted(by_hardware.items())),
        "by_bottleneck": dict(sorted(by_bottleneck.items())),
        "by_renderer": dict(sorted(by_renderer.items())),
    }

    if args.json:
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Cards: {payload['cards']} | Data points (in index.yaml): {payload['total_data_points']} | Cards with 0 dp: {payload['cards_with_zero_dp_count']}")
    for label, key in (
        ("Status", "by_status"),
        ("Hardware", "by_hardware"),
        ("Bottleneck", "by_bottleneck"),
        ("Renderer", "by_renderer"),
        ("Effort", "by_effort"),
        ("Exactness", "by_exactness"),
    ):
        pairs = ", ".join(f"{k}={v}" for k, v in payload[key].items())
        print(f"  {label}: {pairs}")
    if zero_dp:
        print(f"  Zero-dp cards: {', '.join(zero_dp)}")
    return 0


def validate_dp(dp):
    """Return a list of validation error strings for a data-point dict."""
    errors = []
    if not isinstance(dp, dict):
        return ["data point must be a YAML mapping"]
    missing = [k for k in DP_REQUIRED_KEYS if k not in dp or dp[k] in ("", None, [])]
    if missing:
        errors.append(f"missing required fields: {', '.join(missing)}")
    if dp.get("renderer") and dp["renderer"] not in DP_RENDERER_VALUES:
        errors.append(
            f"invalid renderer {dp['renderer']!r}; expected one of: {', '.join(DP_RENDERER_VALUES)}"
        )
    if dp.get("shaders") and dp["shaders"] not in DP_SHADERS_VALUES:
        errors.append(
            f"invalid shaders {dp['shaders']!r}; expected one of: {', '.join(DP_SHADERS_VALUES)}"
        )
    if dp.get("exactness") and dp["exactness"] not in DP_EXACTNESS_VALUES:
        errors.append(
            f"invalid exactness {dp['exactness']!r}; expected one of: {', '.join(DP_EXACTNESS_VALUES)}"
        )
    if dp.get("confidence") and dp["confidence"] not in DP_CONFIDENCE_VALUES:
        errors.append(
            f"invalid confidence {dp['confidence']!r}; expected one of: {', '.join(DP_CONFIDENCE_VALUES)}"
        )
    bn = dp.get("bottleneck")
    if bn is not None and not isinstance(bn, list):
        errors.append("bottleneck must be a list")
    return errors


def append_dp_to_markdown(text, formatted_entries):
    """Insert formatted YAML data-point entries into the ## Data points section of a card."""
    block = "\n".join(formatted_entries)
    sec_match = re.search(r"^##\s+Data points\s*$", text, re.M)
    if not sec_match:
        sep = "\n\n" if text.endswith("\n") else "\n\n"
        return text.rstrip("\n") + f"{sep}## Data points\n\n```yaml\n{block}\n```\n"

    after_heading = sec_match.end()
    next_sec = re.search(r"^##\s+", text[after_heading:], re.M)
    sec_end = after_heading + next_sec.start() if next_sec else len(text)
    sec_body = text[after_heading:sec_end]

    yaml_match = re.search(r"(```yaml\n)(.*?)(\n```)", sec_body, re.S)
    if yaml_match:
        existing = yaml_match.group(2)
        if existing.strip() in ("", "[]"):
            new_inner = block
        else:
            new_inner = existing.rstrip("\n") + "\n" + block
        new_sec_body = (
            sec_body[: yaml_match.start(2)]
            + new_inner
            + sec_body[yaml_match.end(2) :]
        )
        return text[:after_heading] + new_sec_body + text[sec_end:]

    # No yaml code block inside ## Data points yet
    prefix = sec_body.rstrip("\n")
    suffix = "\n" if next_sec else "\n"
    if next_sec:
        new_sec_body = f"{prefix}\n\n```yaml\n{block}\n```\n\n"
    else:
        new_sec_body = f"{prefix}\n\n```yaml\n{block}\n```{suffix}"
    return text[:after_heading] + new_sec_body + text[sec_end:]


def cmd_add_dp(args, root):
    card_id = args.card_id[:-3] if args.card_id.endswith(".md") else args.card_id
    card_path = root / "cards" / f"{card_id}.md"
    if not card_path.exists():
        raise SystemExit(f"card not found: {card_path}")

    dps = []
    if args.from_yaml:
        raw = pathlib.Path(args.from_yaml).read_text()
        parsed = parse_yaml_subset(raw)
        if isinstance(parsed, dict):
            dps = [parsed]
        elif isinstance(parsed, list) and parsed:
            dps = parsed
        else:
            raise SystemExit(f"{args.from_yaml}: expected a YAML mapping or non-empty list of mappings")
    else:
        bottlenecks = []
        for item in args.bottleneck or []:
            for part in item.split(","):
                p = part.strip()
                if p:
                    bottlenecks.append(p)
        dp = {
            "renderer": args.renderer,
            "shaders": args.shaders,
            "hardware": args.hardware,
            "resolution": args.resolution,
            "frame": args.frame,
            "bottleneck": bottlenecks,
            "change": args.change,
            "result": args.result,
            "exactness": args.exactness,
            "confidence": args.confidence,
            "shape_note": args.shape_note,
        }
        dps = [dp]

    all_errors = []
    for idx, dp in enumerate(dps, 1):
        errs = validate_dp(dp)
        for e in errs:
            prefix = f"entry {idx}: " if len(dps) > 1 else ""
            all_errors.append(prefix + e)
    if all_errors:
        for e in all_errors:
            print(f"error: {e}", file=sys.stderr)
        return 1

    formatted = [format_dp_yaml(dp) for dp in dps]
    new_text = append_dp_to_markdown(card_path.read_text(), formatted)

    if args.dry_run:
        print(f"# dry-run: would append {len(formatted)} data point(s) to cards/{card_id}.md")
        print("\n".join(formatted))
        return 0

    card_path.write_text(new_text)
    print(f"appended {len(formatted)} data point(s) to cards/{card_id}.md")

    if not args.no_rebuild:
        build_script = root / "scripts" / "build_index.py"
        if build_script.exists():
            proc = subprocess.run(
                [sys.executable, str(build_script)],
                cwd=str(root),
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                print(proc.stderr or proc.stdout, file=sys.stderr)
                return proc.returncode
            if proc.stdout.strip():
                print(proc.stdout.strip())
    return 0


# ---------------------------------------------------------------------------
# README table parsing & syncing
# ---------------------------------------------------------------------------

README_ROW_RE = re.compile(
    r"^\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$"
)


def parse_cards_readme_table(readme_text):
    """Return dict mapping card id -> {effort, exactness, status, link}."""
    rows = {}
    in_written = False
    for line in readme_text.splitlines():
        if re.match(r"^##\s+Written\s*$", line):
            in_written = True
            continue
        if in_written and line.startswith("## "):
            break
        if in_written:
            m = README_ROW_RE.match(line.strip())
            if m:
                cid, link, effort, exactness, status = m.groups()
                rows[cid.strip()] = {
                    "link": link.strip(),
                    "effort": effort.strip(),
                    "exactness": exactness.strip(),
                    "status": status.strip(),
                }
    return rows


def build_synced_readme(readme_text, cards_info):
    """Return updated cards/README.md text with the ## Written table synced from cards/*.md."""
    lines = readme_text.splitlines(keepends=True)
    header_idx = None
    for i, line in enumerate(lines):
        if re.match(r"^##\s+Written\s*$", line.strip()):
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("cards/README.md has no '## Written' section")

    # Find table header (`| Card | ...`) and separator (`|---|---|...`)
    sep_idx = None
    for i in range(header_idx + 1, len(lines)):
        if lines[i].strip().startswith("## "):
            break
        if lines[i].strip().startswith("|---"):
            sep_idx = i
            break
    if sep_idx is None:
        raise ValueError("cards/README.md has no markdown table under '## Written'")

    row_end = sep_idx + 1
    while row_end < len(lines) and lines[row_end].strip().startswith("|"):
        row_end += 1

    new_rows = []
    for info in sorted(cards_info, key=lambda c: c["front"].get("id", "")):
        f = info["front"]
        cid = f["id"]
        new_rows.append(
            f"| [{cid}]({cid}.md) | {f.get('effort', '')} | {f.get('exactness', '')} | {f.get('status', '')} |\n"
        )

    return "".join(lines[: sep_idx + 1] + new_rows + lines[row_end:])


def cmd_check(args, root):
    errors = []
    warnings = []
    readme_drift = []

    # 1. Check index.yaml via build_index.py --check
    build_script = root / "scripts" / "build_index.py"
    if build_script.exists():
        proc = subprocess.run(
            [sys.executable, str(build_script), "--check"],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            msg = (proc.stderr or proc.stdout).strip() or "index.yaml is stale"
            errors.append(f"index: {msg}")
    else:
        warnings.append("scripts/build_index.py not found; skipped index freshness check")

    # 2. Validate every card's front matter & data points
    card_paths = sorted(p for p in (root / "cards").glob("*.md") if p.name != "README.md")
    cards_by_id = {}
    for p in card_paths:
        try:
            info = parse_card_file(p)
        except Exception as exc:
            errors.append(f"{p.name}: parse error: {exc}")
            continue

        f = info["front"]
        cid = f.get("id", "")
        cards_by_id[cid or p.stem] = info

        missing = [k for k in CARD_REQUIRED_KEYS if k not in f]
        if missing:
            errors.append(f"{p.name}: missing front-matter keys: {', '.join(missing)}")
        if cid and cid != p.stem:
            errors.append(f"{p.name}: front-matter id {cid!r} does not match filename stem {p.stem!r}")
        if f.get("effort") and f["effort"] not in CARD_EFFORT_VALUES:
            errors.append(f"{p.name}: invalid effort {f['effort']!r}")
        if f.get("exactness") and f["exactness"] not in CARD_EXACTNESS_VALUES:
            errors.append(f"{p.name}: invalid exactness {f['exactness']!r}")
        if f.get("status") and f["status"] not in CARD_STATUS_VALUES:
            errors.append(f"{p.name}: invalid status {f['status']!r}")
        detect = f.get("detect")
        if not isinstance(detect, dict) or not detect.get("tool") or not detect.get("threshold"):
            errors.append(f"{p.name}: detect must define non-empty tool and threshold")

        if "Data points" in info["sections"] and info["dp_yaml_raw"] is None:
            warnings.append(
                f"{p.name}: '## Data points' section has no ```yaml block"
            )

        for idx, dp in enumerate(info["data_points"], 1):
            for e in validate_dp(dp):
                errors.append(f"{p.name} data_point[{idx}]: {e}")

    # 3. Check cards/README.md table drift
    readme_path = root / "cards" / "README.md"
    if readme_path.exists():
        table = parse_cards_readme_table(readme_path.read_text())
        for cid, info in sorted(cards_by_id.items()):
            f = info["front"]
            if cid not in table:
                readme_drift.append(f"cards/README.md: missing row for {cid}")
                continue
            row = table[cid]
            for field in ("effort", "exactness", "status"):
                expected = str(f.get(field, ""))
                actual = row[field]
                if actual != expected:
                    readme_drift.append(
                        f"cards/README.md: {cid}.{field} is {actual!r}, card front matter has {expected!r}"
                    )
        for cid in sorted(table):
            if cid not in cards_by_id:
                readme_drift.append(f"cards/README.md: extra row for non-existent card {cid}")
    else:
        warnings.append("cards/README.md not found; skipped README table check")

    ok = not errors and not readme_drift
    if args.json:
        print(
            json.dumps(
                {
                    "ok": ok,
                    "cards_checked": len(card_paths),
                    "errors": errors,
                    "readme_drift": readme_drift,
                    "warnings": warnings,
                },
                indent=2,
            )
        )
        return 0 if ok else 1

    print(
        f"Checked {len(card_paths)} cards: {len(errors)} error(s), "
        f"{len(readme_drift)} README drift item(s), {len(warnings)} warning(s)."
    )
    for e in errors:
        print(f"  ERROR: {e}")
    for d in readme_drift:
        print(f"  DRIFT: {d}")
    for w in warnings:
        print(f"  WARN:  {w}")
    return 0 if ok else 1


def cmd_sync_readme(args, root):
    readme_path = root / "cards" / "README.md"
    if not readme_path.exists():
        raise SystemExit(f"cards/README.md not found: {readme_path}")
    card_paths = sorted(p for p in (root / "cards").glob("*.md") if p.name != "README.md")
    cards_info = [parse_card_file(p) for p in card_paths]

    old_text = readme_path.read_text()
    new_text = build_synced_readme(old_text, cards_info)

    if old_text == new_text:
        print("cards/README.md is already up to date")
        return 0

    if args.dry_run:
        diff = difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile="cards/README.md (current)",
            tofile="cards/README.md (synced)",
        )
        sys.stdout.writelines(diff)
        return 0

    readme_path.write_text(new_text)
    print("updated cards/README.md")
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser():
    p = argparse.ArgumentParser(
        prog="jmt.py",
        description="Query, inspect, validate, and update just-metal-things cards and known issues.",
    )
    p.add_argument(
        "--root",
        default=str(DEFAULT_ROOT),
        help="Repository root directory (defaults to parent of scripts/).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # query (alias list)
    pq = sub.add_parser("query", aliases=["list"], help="Filter and list technique cards from index.yaml.")
    pq.add_argument("--renderer", action="append", help="Filter by renderer tag (repeatable).")
    pq.add_argument("--hardware", action="append", help="Filter by hardware tag (repeatable).")
    pq.add_argument("--bottleneck", action="append", help="Filter by bottleneck tag (repeatable).")
    pq.add_argument("--status", help="Filter by card status.")
    pq.add_argument("--effort", help="Filter by effort level.")
    pq.add_argument("--exactness", help="Filter by exactness class.")
    dp_grp = pq.add_mutually_exclusive_group()
    dp_grp.add_argument("--has-dp", action="store_true", help="Only cards with >= 1 data point.")
    dp_grp.add_argument("--no-dp", action="store_true", help="Only cards with 0 data points.")
    pq.add_argument("--match", help="Case-insensitive substring across id, title, detect, suited/not_suited, data_points.")
    pq.add_argument("--limit", type=int, help="Maximum number of results to print.")
    pq.add_argument("--json", action="store_true", help="Output JSON.")
    pq.set_defaults(func=cmd_query)

    # show
    ps = sub.add_parser("show", help="Show targeted sections of a technique card.")
    ps.add_argument("id", help="Card ID (with or without .md).")
    mode = ps.add_mutually_exclusive_group()
    mode.add_argument("--detect-only", action="store_true", help="Show only detect metadata and 'How to tell' section.")
    mode.add_argument("--dp-only", action="store_true", help="Show only the Data points YAML block.")
    mode.add_argument("--frontmatter-only", action="store_true", help="Show only YAML front matter.")
    ps.add_argument("--json", action="store_true", help="Output JSON.")
    ps.set_defaults(func=cmd_show)

    # issues
    pi = sub.add_parser("issues", help="Search and list known-issues/*.md.")
    pi.add_argument("--match", help="Case-insensitive substring match.")
    pi.add_argument("--limit", type=int, help="Maximum number of results.")
    pi.add_argument("--json", action="store_true", help="Output JSON.")
    pi.set_defaults(func=cmd_issues)

    # stats
    pst = sub.add_parser("stats", help="Show summary counts across index.yaml.")
    pst.add_argument("--json", action="store_true", help="Output JSON.")
    pst.set_defaults(func=cmd_stats)

    # add-dp
    pa = sub.add_parser("add-dp", help="Validate and append a data point to a technique card.")
    pa.add_argument("card_id", help="Target card ID (with or without .md).")
    pa.add_argument("--from-yaml", help="Path to a YAML file containing one or more data-point entries.")
    pa.add_argument("--renderer", help="Data-point renderer enum.")
    pa.add_argument("--shaders", help="Data-point shaders enum (translated | native).")
    pa.add_argument("--hardware", help="Hardware class (e.g. 'M2-class Mac').")
    pa.add_argument("--resolution", help="Resolution string (e.g. 'not stated', 'bench').")
    pa.add_argument("--frame", help="Frame time and bottleneck summary.")
    pa.add_argument("--bottleneck", action="append", help="Bottleneck tag(s), comma-separated or repeatable.")
    pa.add_argument("--change", help="One-line description of the applied change.")
    pa.add_argument("--result", help="Measured result with unit, A/A spread, and runs.")
    pa.add_argument("--exactness", help="Exactness enum.")
    pa.add_argument("--confidence", help="Confidence enum.")
    pa.add_argument("--shape-note", dest="shape_note", help="Why it paid or did not, in terms of shape.")
    pa.add_argument("--dry-run", action="store_true", help="Validate and print formatted YAML without writing.")
    pa.add_argument("--no-rebuild", action="store_true", help="Do not run scripts/build_index.py after appending.")
    pa.set_defaults(func=cmd_add_dp)

    # check
    pc = sub.add_parser("check", help="Validate index.yaml, card schemas, and cards/README.md table drift.")
    pc.add_argument("--json", action="store_true", help="Output JSON.")
    pc.set_defaults(func=cmd_check)

    # sync-readme
    pr = sub.add_parser("sync-readme", help="Sync cards/README.md summary table from cards/*.md front matter.")
    pr.add_argument("--dry-run", action="store_true", help="Show diff without modifying cards/README.md.")
    pr.set_defaults(func=cmd_sync_readme)

    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    return args.func(args, root)


if __name__ == "__main__":
    sys.exit(main())
