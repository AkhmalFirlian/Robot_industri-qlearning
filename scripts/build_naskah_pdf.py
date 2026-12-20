#!/usr/bin/env python3
"""Convert docs/naskah_presentasi.md into a styled A4 PDF."""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "naskah_presentasi.md"
OUT = ROOT / "docs" / "naskah_presentasi.pdf"


def inline_md(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return text


def md_to_html(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("# "):
            out.append(f"<h1>{inline_md(stripped[2:].strip())}</h1>")
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f"<h2>{inline_md(stripped[3:].strip())}</h2>")
            i += 1
            continue
        if stripped.startswith("### "):
            out.append(f"<h3>{inline_md(stripped[4:].strip())}</h3>")
            i += 1
            continue

        if stripped == "---":
            out.append("<hr/>")
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < n and set(lines[i + 1].replace("|", "").replace(":", "").replace("-", "").strip()) == set():
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><thead><tr>")
            for h in header:
                out.append(f"<th>{inline_md(h)}</th>")
            out.append("</tr></thead><tbody>")
            for row in rows:
                out.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in row) + "</tr>")
            out.append("</tbody></table>")
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                content = lines[i].strip()[1:].lstrip()
                quote_lines.append(content)
                i += 1
            # Split quote into paragraphs at blank quoted lines
            paragraphs: list[list[str]] = [[]]
            for qline in quote_lines:
                if not qline.strip():
                    if paragraphs[-1]:
                        paragraphs.append([])
                else:
                    paragraphs[-1].append(qline)
            paragraphs = [p for p in paragraphs if p]
            out.append("<blockquote>")
            for para in paragraphs:
                out.append(f"<p>{inline_md(' '.join(para))}</p>")
            out.append("</blockquote>")
            continue

        # Bullet list
        if re.match(r"^\s*[-*]\s+", line):
            out.append("<ul>")
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item = re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()
                out.append(f"<li>{inline_md(item)}</li>")
                i += 1
            out.append("</ul>")
            continue

        # Numbered list
        if re.match(r"^\s*\d+\.\s+", line):
            out.append("<ol>")
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item = re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()
                out.append(f"<li>{inline_md(item)}</li>")
                i += 1
            out.append("</ol>")
            continue

        # Paragraph (join consecutive plain lines)
        para: list[str] = [stripped]
        i += 1
        while i < n:
            s = lines[i].strip()
            if (not s or s.startswith("#") or s.startswith(">") or s == "---"
                    or s.startswith("|") or re.match(r"^\s*[-*]\s+", lines[i])
                    or re.match(r"^\s*\d+\.\s+", lines[i])):
                break
            para.append(s)
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")

    css = """
    @page { size: A4; margin: 1.7cm 1.7cm 1.7cm 1.7cm; }
    body { font-family: "Liberation Sans", Arial, sans-serif; font-size: 10.5pt;
           color: #0F172A; line-height: 1.42; }
    h1 { font-size: 21pt; color: #0F172A; margin: 0 0 6pt 0; }
    h2 { font-size: 15pt; color: #0E7490; margin: 16pt 0 5pt 0;
         border-bottom: 1.5pt solid #CBD5E1; padding-bottom: 3pt; }
    h3 { font-size: 12pt; color: #0F172A; margin: 10pt 0 3pt 0; }
    p { margin: 3pt 0 5pt 0; }
    blockquote { background: #F8FAFC; border-left: 4pt solid #06B6D4;
                 margin: 5pt 0 7pt 0; padding: 6pt 9pt; color: #1E293B; }
    blockquote p { margin: 2pt 0; }
    ul, ol { margin: 3pt 0 6pt 0; padding-left: 18pt; }
    li { margin: 1pt 0; }
    table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9.5pt; }
    th { background: #0F172A; color: #FFFFFF; padding: 5pt 6pt; text-align: left; }
    td { border: 0.6pt solid #CBD5E1; padding: 4pt 6pt; }
    code { font-family: "DejaVu Sans Mono", monospace; font-size: 9pt;
           background: #F1F5F9; padding: 1pt 2pt; }
    hr { border: none; border-top: 1pt solid #E2E8F0; margin: 10pt 0; }
    strong { color: #0F172A; }
    """
    body = "\n".join(out)
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8"/>
<title>Naskah Presentasi Q-Learning</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""


def main() -> None:
    md = SRC.read_text(encoding="utf-8")
    html_doc = md_to_html(md)
    tmpdir = Path(tempfile.mkdtemp(prefix="naskah_pdf_"))
    html_path = tmpdir / "naskah_presentasi.html"
    html_path.write_text(html_doc, encoding="utf-8")
    profile = tmpdir / "profile"
    cmd = [
        "soffice", "--headless", "--norestore", "--nologo", "--nodefault",
        f"-env:UserInstallation={profile.as_uri()}",
        "--convert-to", "pdf:writer_pdf_Export",
        "--outdir", str(tmpdir), str(html_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    produced = tmpdir / "naskah_presentasi.pdf"
    if not produced.exists():
        raise RuntimeError("PDF gagal dibuat")
    shutil.copy2(produced, OUT)
    print(f"PDF berhasil dibuat: {OUT}")
    print(f"Ukuran: {OUT.stat().st_size / 1024:.1f} KB")
    shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
