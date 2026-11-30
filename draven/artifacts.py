"""Genuine downloadable artifacts (no placeholder files)."""
from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import config


class ArtifactEngine:
    def __init__(self) -> None:
        config.ensure_dirs()

    def _path(self, filename: str) -> Path:
        name = Path(filename).name  # prevent traversal
        p = config.artifacts_dir / name
        return p

    def save(self, filename: str, content: str | bytes, kind: str = "text") -> dict:
        data = content.encode("utf-8") if isinstance(content, str) else content
        p = self._path(filename)
        p.write_bytes(data)
        return {
            "name": p.name,
            "kind": kind,
            "bytes": len(data),
            "path": str(p),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def text(self, filename: str, content: str) -> dict:
        return self.save(filename, content, "text")

    def markdown(self, filename: str, content: str) -> dict:
        return self.save(filename, content, "markdown")

    def html(self, filename: str, title: str, body: str) -> dict:
        doc = (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{title}</title><style>body{{background:#07060a;color:#e8e6f0;"
            "font:16px/1.6 system-ui;max-width:820px;margin:6vh auto;padding:0 24px}}"
            "h1{color:#b06bff}h2{color:#ff3b5c}pre{background:#121017;padding:16px;"
            "border-radius:8px;overflow:auto}</style></head>"
            f"<body><h1>{title}</h1>{body}</body></html>"
        )
        return self.save(filename, doc, "html")

    def csv(self, filename: str, rows: list[dict[str, Any]]) -> dict:
        if not rows:
            return self.save(filename, "", "csv")
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        return self.save(filename, buf.getvalue(), "csv")

    def json(self, filename: str, data: Any) -> dict:
        return self.save(filename, json.dumps(data, indent=2, ensure_ascii=False), "json")

    def chart_svg(self, filename: str, values: list[float], title: str = "Chart") -> dict:
        """Render a real SVG bar chart (no external dependency)."""
        w, h, pad = 800, 400, 60
        if not values:
            values = [0]
        mx = max(abs(v) for v in values) or 1
        bw = (w - 2 * pad) / len(values)
        bars = []
        for i, v in enumerate(values):
            bh = (abs(v) / mx) * (h - 2 * pad)
            x = pad + i * bw + 4
            y = h - pad - bh
            color = "#b06bff" if v >= 0 else "#ff3b5c"
            bars.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-8:.1f}" height="{bh:.1f}" '
                f'fill="{color}" rx="3"/><text x="{x+bw/2-4:.1f}" y="{h-pad+20}" '
                f'fill="#8b879a" font-size="12" text-anchor="middle">{i+1}</text>'
            )
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#07060a"/>'
            f'<text x="{pad}" y="34" fill="#e8e6f0" font-size="20" '
            f'font-family="sans-serif">{title}</text>'
            f'<line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" '
            f'stroke="#2a2733"/>{"".join(bars)}</svg>'
        )
        return self.save(filename, svg, "svg")

    def docx(self, filename: str, title: str, paragraphs: list[str]) -> dict:
        """Create a real .docx (Office Open XML) without external libraries."""
        import html

        def para(text: str, bold: bool = False) -> str:
            run_props = "<w:rPr><w:b/></w:rPr>" if bold else ""
            return (
                f"<w:p><w:r>{run_props}<w:t xml:space='preserve'>"
                f"{html.escape(text)}</w:t></w:r></w:p>"
            )

        body = para(title, True) + "".join(para(p) for p in paragraphs)
        document = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>"
            f"<w:body>{body}<w:sectPr/></w:body></w:document>"
        )
        content_types = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
            "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
            "<Default Extension='xml' ContentType='application/xml'/>"
            "<Override PartName='/word/document.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/>"
            "</Types>"
        )
        rels = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='word/document.xml'/>"
            "</Relationships>"
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", content_types)
            z.writestr("_rels/.rels", rels)
            z.writestr("word/document.xml", document)
        return self.save(filename, buf.getvalue(), "docx")

    def xlsx(self, filename: str, rows: list[list[str]], sheet: str = "Data") -> dict:
        """Create a real .xlsx with inline strings (Office Open XML)."""
        import html

        def cell(ref: str, value: str) -> str:
            try:
                num = float(value)
                return f'<c r="{ref}"><v>{num:g}</v></c>'
            except ValueError:
                return (
                    f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">'
                    f"{html.escape(value)}</t></is></c>"
                )

        def col_name(i: int) -> str:
            name = ""
            i += 1
            while i:
                i, rem = divmod(i - 1, 26)
                name = chr(65 + rem) + name
            return name

        sheet_rows = []
        for r, row in enumerate(rows, start=1):
            cells = "".join(cell(f"{col_name(c)}{r}", str(v)) for c, v in enumerate(row))
            sheet_rows.append(f'<row r="{r}">{cells}</row>')
        sheet_xml = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
            f"<sheetData>{''.join(sheet_rows)}</sheetData></worksheet>"
        )
        workbook = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' "
            "xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>"
            f'<sheets><sheet name="{html.escape(sheet)}" sheetId="1" r:id="rId1"/></sheets></workbook>'
        )
        workbook_rels = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet1.xml'/>"
            "</Relationships>"
        )
        root_rels = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='xl/workbook.xml'/>"
            "</Relationships>"
        )
        content_types = (
            "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
            "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
            "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
            "<Default Extension='xml' ContentType='application/xml'/>"
            "<Override PartName='/xl/workbook.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'/>"
            "<Override PartName='/xl/worksheets/sheet1.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'/>"
            "</Types>"
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", content_types)
            z.writestr("_rels/.rels", root_rels)
            z.writestr("xl/workbook.xml", workbook)
            z.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
            z.writestr("xl/worksheets/sheet1.xml", sheet_xml)
        return self.save(filename, buf.getvalue(), "xlsx")

    def pdf(self, filename: str, title: str, paragraphs: list[str]) -> dict:
        """Create a real PDF with PyMuPDF if available."""
        try:
            import fitz  # type: ignore

            doc = fitz.open()
            page = doc.new_page()
            y = 60
            page.insert_text((60, y), title, fontsize=22, fontname="helv")
            y += 40
            for para in paragraphs:
                # wrap at ~95 chars
                lines = [para[i : i + 95] for i in range(0, len(para), 95)] or [""]
                for line in lines:
                    if y > 780:
                        page = doc.new_page()
                        y = 60
                    page.insert_text((60, y), line, fontsize=11, fontname="helv")
                    y += 16
                y += 10
            data = doc.tobytes()
            doc.close()
            return self.save(filename, data, "pdf")
        except ImportError:
            raise RuntimeError("PyMuPDF is not installed; cannot create PDF artifacts.")

    def project_zip(self, filename: str, files: dict[str, str]) -> dict:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                safe = Path(name).name
                z.writestr(safe, content)
        return self.save(filename, buf.getvalue(), "zip")

    def list(self) -> list[dict]:
        out = []
        for p in sorted(config.artifacts_dir.iterdir()):
            if p.is_file():
                out.append(
                    {
                        "name": p.name,
                        "bytes": p.stat().st_size,
                        "created_at": datetime.fromtimestamp(
                            p.stat().st_ctime, timezone.utc
                        ).isoformat(),
                    }
                )
        return out

    def read(self, filename: str) -> bytes:
        return self._path(filename).read_bytes()
