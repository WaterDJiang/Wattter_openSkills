"""合成按成片动作定时的短拨弦乐句，音符允许重叠构成和弦。"""
from array import array
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import wave


RATE = 48000


def write_music(score, output):
    if output.suffix.lower() != ".wav" or output.exists() or output.is_symlink():
        raise ValueError("请指定一个尚不存在的 WAV 输出路径")
    data = json.loads(score.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.keys() - {"duration", "notes"}:
        raise ValueError("乐句需要 duration 和 notes")
    duration = data.get("duration")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("乐句时长须为正数")
    notes = data.get("notes")
    if not isinstance(notes, list) or not notes:
        raise ValueError("notes 须有至少一个音符")
    mix = array("f", [0]) * round(duration * RATE)
    for note in notes:
        if not isinstance(note, list) or len(note) != 4 or any(
            type(v) not in (int, float) or not math.isfinite(v) for v in note
        ):
            raise ValueError("每个音符须为 [起始秒, MIDI音高, 持续秒, 力度]")
        at, pitch, seconds, strength = note
        start, count = round(at * RATE), round(seconds * RATE)
        if (at < 0 or count < 2 or start + count > len(mix) or type(pitch) is not int
                or not 0 <= pitch <= 127 or not 0 < strength <= 1):
            raise ValueError(f"音符越界或力度、音高无效：{note}")
        freq = 440 * 2 ** ((pitch - 69) / 12)
        step = math.tau * freq / RATE
        for i in range(count):
            phase = i * step
            tone = math.sin(phase)
            if freq * 2 < RATE / 2:
                tone += .34 * math.sin(phase * 2)
            if freq * 3 < RATE / 2:
                tone += .12 * math.sin(phase * 3)
            t = i / RATE
            envelope = min(1, i / 220, (count-1-i) / 1000) * math.exp(-4 * t)
            mix[start + i] += strength * envelope * tone
    level = .84 / max(1, max(map(abs, mix)))
    pcm = array("h", (round(v * level * 32767) for v in mix))
    if sys.byteorder != "little":
        pcm.byteswap()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        candidate = Path(directory) / "score.wav"
        with wave.open(str(candidate), "wb") as out:
            out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            out.writeframes(pcm.tobytes())
        os.link(candidate, output)
    return {"output": str(output), "notes": len(notes), "seconds": len(pcm)/RATE}
