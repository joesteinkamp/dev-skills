"""Minimal YAML-frontmatter reader for SKILL.md (no PyYAML dependency)."""
import re
def parse(text):
    text = text.lstrip("﻿")
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m: return {}
    lines = m.group(1).split("\n"); out = {}; i = 0
    while i < len(lines):
        ln = lines[i]; km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", ln)
        if not km: i += 1; continue
        k, v = km.group(1), km.group(2).strip()
        if v in ("|", ">", "|-", ">-", "|+", ">+", ""):
            buf = []; i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                buf.append(lines[i].strip()); i += 1
            if v == "" and buf and all(b.startswith("- ") or not b for b in buf):
                out[k] = [b[2:].strip() for b in buf if b]
            else:
                out[k] = (" " if v.startswith(">") or v == "" else "\n").join(b for b in buf).strip()
            continue
        i += 1
        # plain or quoted scalar continued on following indented lines (YAML line folding)
        q = v[0] if v[:1] in ("'", '"') else ""
        if not (q and len(v) >= 2 and v.endswith(q)):
            while i < len(lines) and lines[i].startswith((" ", "\t")) and lines[i].strip() and not re.match(r"^\s*- ", lines[i]):
                v += " " + lines[i].strip(); i += 1
                if q and v.endswith(q): break
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"": v = v[1:-1]
        out[k] = v
    return out
