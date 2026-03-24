#!/usr/bin/env python3
"""Evidence retrieval layer.

Priority:
1) alphaXiv MCP via mcporter (if configured/auth works)
2) arXiv API fallback (no auth)
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Dict, List


def _run(cmd: List[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p.stdout


def _try_alphaxiv_mcp(query: str, limit: int = 5) -> List[Dict[str, str]]:
    # Uses ad-hoc URL selector. Requires compatible OAuth setup.
    out = _run(
        [
            "mcporter",
            "call",
            "https://api.alphaxiv.org/mcp/v1.full_text_papers_search",
            f"query={query}",
            "--output",
            "json",
        ]
    )
    data = json.loads(out)
    text = data.get("result") or data.get("content") or ""
    if isinstance(text, list):
        text = "\n".join(str(x) for x in text)
    lines = [ln.strip() for ln in str(text).splitlines() if ln.strip()]

    # best-effort parse: keep lines with arXiv ids/links or title-like bullets
    hits: List[Dict[str, str]] = []
    for ln in lines:
        if "arxiv" in ln.lower() or "http" in ln.lower():
            hits.append({"title": ln[:240], "url": "", "source": "alphaxiv-mcp"})
        if len(hits) >= limit:
            break
    return hits


def _arxiv_search(query: str, limit: int = 5) -> List[Dict[str, str]]:
    q = urllib.parse.quote(query)
    url = (
        "https://export.arxiv.org/api/query?search_query=all:"
        + q
        + f"&start=0&max_results={limit}&sortBy=relevance&sortOrder=descending"
    )
    xml = urllib.request.urlopen(url, timeout=25).read().decode("utf-8", errors="ignore")

    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(xml)
    out: List[Dict[str, str]] = []
    for entry in root.findall("a:entry", ns):
        title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
        summary = (entry.findtext("a:summary", default="", namespaces=ns) or "").strip()
        link = ""
        for l in entry.findall("a:link", ns):
            href = l.attrib.get("href", "")
            if href.startswith("http"):
                link = href
                break
        year = ""
        published = (entry.findtext("a:published", default="", namespaces=ns) or "")
        if re.match(r"\d{4}-", published):
            year = published[:4]
        out.append(
            {
                "title": title,
                "url": link,
                "year": year,
                "summary": summary[:500],
                "source": "arxiv-api",
            }
        )
    return out


def evidence_for_hypotheses(hypotheses: List[Dict], limit_per_hypothesis: int = 3) -> Dict[str, List[Dict]]:
    bundle: Dict[str, List[Dict]] = {}
    for h in hypotheses:
        name = h.get("name", "Unnamed hypothesis")
        q = f"{name} biomarkers mechanism review"

        hits: List[Dict] = []
        try:
            mcp_hits = _try_alphaxiv_mcp(q, limit=limit_per_hypothesis)
            if mcp_hits:
                hits = mcp_hits
        except Exception as e:
            hits = [{"title": f"alphaXiv MCP unavailable: {str(e)[:200]}", "url": "", "source": "alphaxiv-mcp"}]

        if len(hits) < limit_per_hypothesis:
            arx = _arxiv_search(q, limit=limit_per_hypothesis)
            hits.extend(arx[: max(0, limit_per_hypothesis - len(hits))])

        bundle[name] = hits[:limit_per_hypothesis]
    return bundle
