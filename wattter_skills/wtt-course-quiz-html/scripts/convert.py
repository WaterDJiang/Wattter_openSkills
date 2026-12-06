"""Convert archived document bytes into readable Markdown without modifying originals."""
import csv
import io
import re
import shutil
import subprocess
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET


class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag in ("p", "div", "br", "tr", "section", "pre"):
            self.parts.append("\n")
        elif tag == "li":
            self.parts.append("\n- ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
        if tag in ("p", "div", "li") or re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def table(rows):
    if not rows:
        return ""
    width = max(map(len, rows))
    if not width:
        return ""
    def line(row):
        cells = [str(x).replace("|", "\\|").replace("\n", "<br>") for x in row]
        return "| " + " | ".join(cells + [""] * (width - len(cells))) + " |"
    return "\n".join([line(rows[0]), line(["---"] * width), *map(line, rows[1:])])


def ooxml(data):
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        if sum(i.file_size for i in book.infolist()) > 50_000_000:
            raise ValueError("文档展开后超过 50 MB")
        def xml(path):
            return ET.fromstring(book.read(path))
        def content(node):
            return "".join(t.text or "" for t in node.iterfind(".//{*}t"))
        def paragraphs(node):
            return "\n\n".join(filter(None, (content(p) for p in node.iterfind(".//{*}p"))))
        names = book.namelist()
        if "word/document.xml" in names:
            body = xml("word/document.xml").find("{*}body")
            blocks = []
            for item in body:
                if item.tag.endswith("}p"):
                    value = content(item)
                    style = item.find(".//{*}pStyle")
                    if style is not None:
                        level = re.search(r"(?:Heading|标题)\s*([1-6])", " ".join(style.attrib.values()), re.I)
                        if level:
                            value = "#" * int(level[1]) + " " + value
                    if value:
                        blocks.append(value)
                elif item.tag.endswith("}tbl"):
                    blocks.append(table([[paragraphs(cell) for cell in row.findall("{*}tc")] for row in item.findall("{*}tr")]))
            return "\n\n".join(blocks), []
        if "ppt/presentation.xml" in names:
            refs = {r.get("Id"): r.get("Target") for r in xml("ppt/_rels/presentation.xml.rels")}
            rel_id = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            targets = [refs[node.get(rel_id)] for node in xml("ppt/presentation.xml").iterfind(".//{*}sldId")]
            slides = [n.lstrip("/") if n.startswith("/") else "ppt/" + n for n in targets]
            return pages([paragraphs(xml(n)) for n in slides], "幻灯片")
        if "xl/workbook.xml" in names:
            strings = [content(s) for s in xml("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in names else []
            rels = {r.get("Id"): r.get("Target") for r in xml("xl/_rels/workbook.xml.rels")}
            sheets = []
            for sheet in xml("xl/workbook.xml").iterfind(".//{*}sheet"):
                target = rels[sheet.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")]
                path = target.lstrip("/") if target.startswith("/") else "xl/" + target
                rows = []
                for row in xml(path).iterfind(".//{*}row"):
                    values = []
                    for cell in row.iterfind("{*}c"):
                        col = 0
                        for char in re.match(r"[A-Z]+", cell.get("r", "A1"))[0]:
                            col = col * 26 + ord(char) - 64
                        values.extend([""] * max(0, col - 1 - len(values)))
                        value = cell.findtext("{*}v", "")
                        values.append(strings[int(value)] if cell.get("t") == "s" else content(cell) or value)
                    rows.append(values)
                sheets.append("## " + sheet.get("name", "") + "\n\n" + table(rows))
            return "\n\n".join(sheets), []
        raise ValueError("无法识别此压缩文档，可补录 Markdown")


def pages(parts, label):
    warnings = []
    blocks = []
    for number, part in enumerate(parts, 1):
        if part.strip():
            blocks.append(f"## {label} {number}\n\n{part.strip()}")
        else:
            warnings.append(f"{label} {number} 未提取到文字")
    return "\n\n".join(blocks), warnings


def image_text(data):
    program = shutil.which("tesseract") or next((p for p in (
        "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"
    ) if Path(p).is_file()), None)
    if not program:
        raise ValueError("图片文字识别需要 Tesseract 和简体中文字库，也可补录 Markdown")
    langs = subprocess.run([program, "--list-langs"], capture_output=True, timeout=5, check=True)
    if "chi_sim" not in langs.stdout.decode(errors="replace").splitlines():
        raise ValueError("图片文字识别缺少 Tesseract 简体中文字库 chi_sim，可安装后重试或补录 Markdown")
    result = subprocess.run(
        [program, "stdin", "stdout", "-l", "chi_sim", "--psm", "6"],
        input=data, capture_output=True, timeout=90,
    )
    if result.returncode:
        raise ValueError("无法读取这张图片，请检查原图，或补录 Markdown")
    # OCR retains screen-column gaps. Collapse those without changing line order.
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in result.stdout.decode().splitlines()]
    markdown = "\n".join(lines).strip()
    if not re.search(r"[\w]", markdown):
        raise ValueError("图片未识别出文字，请提供清晰截图或补录 Markdown")
    return markdown, []


def convert(data, ext):
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp") or data.startswith(
        (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"II*\x00", b"MM\x00*")
    ) or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        return image_text(data)
    if data.startswith(b"PK\x03\x04"):
        return ooxml(data)
    if data.startswith(b"%PDF"):
        program = shutil.which("pdftotext") or next((p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if Path(p).is_file()), None)
        if not program:
            raise ValueError("PDF 解析需要 pdftotext，可先补录 Markdown")
        result = subprocess.run([program, "-layout", "-", "-"], input=data, capture_output=True, timeout=25, check=True)
        return pages(result.stdout.decode().removesuffix("\f").split("\f"), "页")
    encodings = ["utf-16"] if data.startswith((b"\xff\xfe", b"\xfe\xff")) else ["utf-8-sig","gb18030"]
    for encoding in encodings:
        try:
            value = data.decode(encoding)
            break
        except UnicodeError:
            continue
    else:
        raise ValueError("未识别文本编码或文档格式，可补录 Markdown")
    if re.search(r"[\x00-\x08\x0b\x0e-\x1f]", value):
        raise ValueError("无法直接提取此文件的文字，可补录 Markdown")
    if ext in (".html", ".htm") or re.match(r"\s*<(?:!doctype html|html)\b", value, re.I):
        parser = HTMLText()
        parser.feed(value)
        value = "".join(parser.parts)
    if ext in (".csv", ".tsv"):
        value = table(list(csv.reader(io.StringIO(value), delimiter="," if ext == ".csv" else "\t")))
    return value.replace("\r\n", "\n").replace("\r", "\n").strip(), []
