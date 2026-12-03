"""已写成口语的一段旁白：保留音色，在动作入点之间调整停连与重音。"""
import subprocess


def render(audio, sample_rate, text):
    import numpy as np
    try:
        import parselmouth
        from parselmouth.praat import call
    except ImportError as error:
        raise ValueError('直播口语需要在配音 Python 环境安装 praat-parselmouth==0.4.7') from error

    # 只收短段内低电平间隙。画面等待在片段之间，由时间轴控制。
    block = max(1, round(sample_rate * .005))
    frames = len(audio) // block
    if frames < 12:
        return audio
    rms = np.sqrt((audio[:frames * block].reshape(frames, block) ** 2).mean(axis=1))
    voiced = np.flatnonzero(rms > max(rms.max() * .009, .00055))
    if len(voiced) < 4:
        return audio
    start = max(0, (voiced[0] - 4) * block)
    end = min(len(audio), (voiced[-1] + 6) * block)
    quiet = rms < max(np.percentile(rms[voiced], 90) * .033, .0016)
    gaps = np.flatnonzero(np.diff(np.r_[False, quiet, False].astype(int))).reshape(-1, 2)
    pieces = []
    for left, right in gaps:
        duration = (right - left) * block / sample_rate
        if duration < .145 or left * block <= start or right * block >= end:
            continue
        keep = .075 if duration < .36 else .13 if duration < .7 else .19
        shoulder = round(sample_rate * keep / 2)
        pieces.append(audio[start:left * block + shoulder])
        start = right * block - shoulder
    pieces.append(audio[start:end])
    speech = np.concatenate(pieces)
    if len(speech) < sample_rate * .1:
        return speech

    # 只扩展说话者自身的相对音域。慢变化的句调与原有汉语声调叠加。
    if '？' in text or '?' in text:
        contour, tempo = [1.35, 1.35, 0, .12, -.25, -.70, -.21], 1.16
    elif '、' in text or '；' in text:
        contour, tempo = [.48, -.41, 0, -.73, 1.35, 1.12, -.74], 1.15
    else:
        contour, tempo = [1.20, 0, .92, -1.07, -.78, -.14, .19], 1.10
    sound = parselmouth.Sound(speech, sample_rate)
    manipulation = call(sound, 'To Manipulation', .01, 65, 450)
    tier = call(manipulation, 'Extract pitch tier')
    count = call(tier, 'Get number of points')
    if count >= 3:
        points = range(1, count + 1)
        times = np.array([call(tier, 'Get time from index', i) for i in points])
        hz = np.array([call(tier, 'Get value at index', i) for i in points])
        notes = 12 * np.log2(hz)
        width = np.diff(np.percentile(notes, [10, 90]))[0]
        stretch = np.clip(12 / max(width, 1), 1, 1.48)
        lift = np.interp(times, np.linspace(0, sound.duration, len(contour)), contour)
        offset = np.clip((notes - np.median(notes)) * (stretch - 1) + lift, -2.9, 2.9)
        shaped = call('Create PitchTier', 'narrator', 0, sound.duration)
        for time, frequency in zip(times, hz * 2 ** (offset / 12)):
            call(shaped, 'Add point', time, frequency)
        call([manipulation, shaped], 'Replace pitch tier')
        speech = call(manipulation, 'Get resynthesis (overlap-add)').values[0]
    command = ['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sample_rate), '-ac', '1',
               '-i', 'pipe:0', '-af', f'atempo={tempo}', '-f', 'f32le', 'pipe:1']
    proc = subprocess.run(command, input=speech.astype('<f4').tobytes(), capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr.decode(errors='replace'))
    result = np.frombuffer(proc.stdout, dtype='<f4').copy()
    if not len(result) or not np.isfinite(result).all() or np.max(np.abs(result)) < 1e-5:
        raise ValueError('直播节奏处理没有有效人声')
    fade = min(round(sample_rate * .004), len(result) // 2)
    if fade:
        result[:fade] *= np.linspace(0, 1, fade)
        result[-fade:] *= np.linspace(1, 0, fade)
    return result
