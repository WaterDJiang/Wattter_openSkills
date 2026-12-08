"""按成片帧生成稀疏的透明文字图层，供 FFmpeg overlay 使用。"""
from dataclasses import dataclass
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DEFAULT_FONTS = (
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
)
# 短促弹入、轻微过冲、落稳。以秒指定，横竖屏共用。
POP = ((0, .78), (.045, .96), (.085, 1.08), (.13, 1.04), (.18, 1.0))


def fraction(value, label):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{label} 需要 0 到 1 的画幅比例")
    return value


def lettering(text, font, style):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("字幕需要非空文本")
    lines = text.split("\n")
    if len(lines) > (1 if style == "split" else 2) or any(not s.strip() for s in lines):
        raise ValueError("分置花字每侧一行，其他字幕最多两行；请按语义拆分")
    size = font.size
    edge = max(1, round(size * (.055 if style == "subtitle" else .085)))
    outer = edge + max(1, round(size * .035)) if style == "pop" else edge
    shift = max(1, round(size * .055))
    margin = outer + shift + 2
    paint = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    opts = dict(font=font, spacing=round(size * .18), align="center")
    x0, y0, x1, y1 = paint.multiline_textbbox((0, 0), text, **opts)
    sprite = Image.new("RGBA", (math.ceil(x1-x0)+2*margin, math.ceil(y1-y0)+2*margin))
    draw = ImageDraw.Draw(sprite)
    pos = (margin-x0, margin-y0)
    if style == "pop":
        draw.multiline_text((pos[0]+shift, pos[1]+shift), text, **opts, fill="#482056",
                            stroke_width=outer, stroke_fill="#482056")
        draw.multiline_text(pos, text, **opts, fill="white", stroke_width=outer, stroke_fill="#fff7ea")
    ink = {"pop": "#34214c", "split": "#214742", "subtitle": "#21202a"}[style]
    draw.multiline_text(pos, text, **opts, fill="#ffeb64" if style == "pop" else "white",
                        stroke_width=edge, stroke_fill=ink)
    if style != "subtitle":
        fill = "#ffeb64" if style == "pop" else "white"
        draw.multiline_text(pos, text, **opts, fill=fill, stroke_width=max(1, round(size*.023)), stroke_fill=fill)
    if style == "subtitle":
        return sprite
    accent = max(6, round(size * .46))
    tag = Image.new("RGBA", (sprite.width+accent, max(sprite.height, accent+2)))
    tag.alpha_composite(sprite, (accent, 0))
    draw = ImageDraw.Draw(tag)
    mid = sprite.height//2
    if style == "split":
        draw.polygon([(1, mid-accent//3), (accent-2, mid), (1, mid+accent//3)],
                     fill="#47e8bd", outline=ink)
        return tag
    r = accent//2
    arm = max(2, r//3)
    draw.polygon([(r, 1), (r+arm, r-arm), (2*r-1, r), (r+arm, r+arm),
                  (r, 2*r-1), (r-arm, r+arm), (1, r), (r-arm, r-arm)],
                 fill="#fff6bd", outline=ink)
    return tag.rotate(4, Image.Resampling.BICUBIC, expand=True)


@dataclass
class Cue:
    start: int
    end: int
    x: int
    y: int
    image: Image.Image


def make_cue(entry, font_path, width, height, fps, frames):
    if not isinstance(entry, dict):
        raise ValueError("每条字幕须为对象")
    style = entry.get("style", "subtitle")
    if style not in ("subtitle", "pop", "split"):
        raise ValueError("style 可用 subtitle、pop、split")
    fields = {"start", "end", "style", "x", "y", "note"}
    fields.update(("left", "right", "gap") if style == "split" else ("text",))
    if entry.keys() - fields:
        raise ValueError(f"未知字幕字段 {entry.keys() - fields}")
    times = [entry.get(k) for k in ("start", "end")]
    if any(type(t) not in (int, float) or not math.isfinite(t) or t < 0 for t in times):
        raise ValueError("start、end 须为非负秒数")
    start, end = (round(t * fps) for t in times)
    if not 0 <= start < end <= frames:
        raise ValueError("字幕时间需至少一帧且落在成片内")
    x = round(width * fraction(entry.get("x", .5), "x"))
    y = round(height * fraction(entry.get("y", .86 if style == "subtitle" else .24), "y"))
    size = max(1, round(min(width, height) * {"subtitle": .062, "split": .085, "pop": .105}[style]))
    font = ImageFont.truetype(str(font_path), size)
    if style == "split":
        left, right = (lettering(entry.get(k), font, style) for k in ("left", "right"))
        gap = round(width * fraction(entry.get("gap", .22), "gap"))
        sprite = Image.new("RGBA", (left.width + gap + right.width, max(left.height, right.height)))
        sprite.alpha_composite(left, (0, (sprite.height-left.height)//2))
        sprite.alpha_composite(right, (left.width+gap, (sprite.height-right.height)//2))
        x += (right.width-left.width)//2  # x 指空隙中心
    else:
        sprite = lettering(entry.get("text"), font, style)
    peak = max(s for _, s in POP) if style == "pop" else 1
    if (sprite.width*peak/2 > min(x, width-x) - .04*width or
            sprite.height*peak/2 > min(y, height-y) - .04*height):
        raise ValueError("文字超出 4% 安全边距；请拆句、换行或调整坐标和间距")
    return Cue(start, end, x, y, sprite)


def prepare(config, parent, directory, width, height, fps, frames):
    if not isinstance(config, dict) or config.keys() - {"font", "cues"}:
        raise ValueError("captions 可用字段为 font、cues")
    entries = config.get("cues")
    if not isinstance(entries, list) or not entries:
        raise ValueError("captions.cues 需要非空数组")
    if "font" in config:
        if not isinstance(config["font"], str) or not config["font"]:
            raise ValueError("captions.font 需要字体文件路径")
        font_path = parent / config["font"]
    else:
        font_path = next((Path(f) for f in DEFAULT_FONTS if Path(f).is_file()), None)
    if not font_path or not font_path.is_file():
        raise ValueError("未找到字体，请设置 captions.font 为能覆盖文案的本地字体文件")
    cues, report, changes = [], [], {0: [], frames: []}
    for i, entry in enumerate(entries):
        try:
            cue = make_cue(entry, font_path, width, height, fps, frames)
        except (ValueError, OSError) as error:
            raise ValueError(f"captions.cues[{i}] {error}") from error
        cues.append(cue)
        report.append(dict(entry, start_frame=cue.start, end_frame=cue.end))
        steps = POP if entry.get("style") == "pop" else ((0, 1),)
        for at, scale in steps:
            frame = cue.start + round(at*fps)
            if frame < cue.end:
                changes.setdefault(frame, []).append((i, scale))
        changes.setdefault(cue.end, []).append((i, 0))

    # 保持段只写一张 PNG；concat 的每张输入图均使用成片时基。
    active = {}
    events = sorted(changes)
    manifest = ["ffconcat version 1.0"]
    for frame, following in zip(events, events[1:]):
        for i, scale in changes[frame]:
            if scale:
                active[i] = scale
            else:
                active.pop(i, None)
        canvas = Image.new("RGBA", (width, height))
        for i in sorted(active):
            cue, scale = cues[i], active[i]
            layer = cue.image
            if scale != 1:
                layer = layer.resize((max(1, round(layer.width*scale)), max(1, round(layer.height*scale))),
                                     Image.Resampling.LANCZOS)
            canvas.alpha_composite(layer, (cue.x-layer.width//2, cue.y-layer.height//2))
        name = f"text-{frame}.png"
        canvas.save(directory/name, compress_level=1)
        manifest.extend((f"file {name}", f"option framerate {fps}", f"duration {(following-frame)/fps:.9f}"))
    path = directory/"captions.ffconcat"
    path.write_text("\n".join(manifest)+"\n", encoding="ascii")
    return path, report
