"""从一份或多份讲义提取可引用的段落，供命题与逐字校验共用。"""
import argparse
import json
import re
import sys
from pathlib import Path

from convert import convert


def sections(markdown):
    title = "正文"
    lines = []
    for line in markdown.splitlines():
        heading = re.match(r"^#{1,6}\s+(.+)", line)
        if not line.strip() or heading:
            if lines:
                yield title, "\n".join(lines)
                lines = []
            if heading:
                title = heading[1].strip()
        else:
            lines.append(line)
    if lines:
        yield title, "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.resolve() in {f.resolve() for f in args.files}:
        parser.error("输出位置与输入资料相同")
    sources = []
    for number, file in enumerate(args.files, 1):
        try:
            if file.stat().st_size > 12 * 1024 * 1024:
                raise ValueError("文件超过 12 MB，请分章提供")
            markdown, warnings = convert(file.read_bytes(), file.suffix.lower())
            if len(markdown) > 2_000_000:
                raise ValueError("正文超过 200 万字，请分章提供")
            for warning in warnings:
                print(f"{file.name}：{warning}", file=sys.stderr)
            parts = list(sections(markdown))
            if not parts:
                raise ValueError("未提取到正文，请提供可读文字或 OCR 校订稿")
        except Exception as error:
            parser.exit(1, f"{file.name}：{error}\n")
        for index, (title, text) in enumerate(parts, 1):
            sources.append(dict(key=f"d{number}-p{index}", name=file.name,
                                title=title, index=index, text=text))
    args.output.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(args.files)} 份文件，{len(sources)} 段正文")


if __name__ == "__main__":
    main()
