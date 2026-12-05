"""从粘贴文本中提取链接和可确认的作品 ID，全程离线。"""

import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


LINK = re.compile(
    r"""(?:https?://|(?<![\w./@-])(?:v\.douyin\.com|xhslink\.com)/)[^\s<>"'，。；！？、（）【】《》「」]+""",
    re.IGNORECASE,
)


def identify(url):
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.username is not None or parsed.password is not None or not host:
        return None
    if host == "douyin.com" or host.endswith(".douyin.com") or host == "www.iesdouyin.com":
        platform = "douyin"
        match = re.fullmatch(r"/(?:share/)?(?:video|note|slides)/([0-9]+)/?", parsed.path)
        modal = parse_qs(parsed.query).get("modal_id", [])
        if not match and len(modal) == 1 and re.fullmatch(r"[0-9]+", modal[0]):
            return platform, modal[0]
    elif host in {"xhslink.com", "xiaohongshu.com"} or host.endswith(".xiaohongshu.com"):
        platform = "xiaohongshu"
        match = re.fullmatch(
            r"/(?:explore|discovery/item|search_result)/([a-fA-F0-9]{24})/?", parsed.path
        )
    else:
        return "web", None
    return platform, match.group(1) if match else None


def extract(content):
    seen = set()
    links = []
    for match in LINK.finditer(content):
        url = html.unescape(match.group()).rstrip(".,;!?")
        # Markdown 包裹和正文括号；保留 URL 里成对的括号。
        for opening, closing in [("(", ")"), ("[", "]")]:
            while url.endswith(closing) and url.count(closing) > url.count(opening):
                url = url[:-1]
        if "://" not in url:
            url = "https://" + url
        if url in seen:
            continue
        try:
            identity = identify(url)
        except ValueError:
            continue
        if identity is not None:
            platform, item_id = identity
            links.append({"url": url, "platform": platform, "item_id": item_id})
            seen.add(url)
    return links


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", help="UTF-8 文本文件，默认读取标准输入")
    args = parser.parse_args()
    content = args.file.read_text(encoding="utf-8-sig") if args.file else sys.stdin.read()
    print(json.dumps(extract(content), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
