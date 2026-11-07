"""Audio helpers for ACE-Step placeholder music (run with ACE-Step's venv: needs numpy + soundfile).

trim  <in.wav> <out.wav> <bpm>          Cut the generated fade-out/silence at the end, at the last whole bar
                                        (4/4) before it, add 10 ms edge fades, write 16-bit PCM. Makes a clean loop.
head  <in.wav> <out.wav> <bpm> <bars> <repeats>
                                        Take the first <bars> bars and repeat them <repeats> times
                                        (30 ms crossfade). Used to build a source clip for cover/repaint.
"""
import sys
import numpy as np
import soundfile as sf


def rms_db(a):
    return 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)


def trim(src, dst, bpm):
    x, sr = sf.read(src)
    m = x.mean(1) if x.ndim > 1 else x
    w = sr // 4
    e = np.array([rms_db(m[i:i + w]) for i in range(0, len(m) - w, w)])
    k = len(e) - 1
    while k > 0 and e[k] < np.median(e) - 8:  # walk back over the quiet ending
        k -= 1
    bar = 240.0 / bpm
    bars = int(((k + 1) / 4) // bar)
    n = int(round(bars * bar * sr))
    y = x[:n].copy()
    f = int(0.01 * sr)
    y[-f:] *= np.linspace(1, 0, f)[:, None]
    y[:f] *= np.linspace(0, 1, f)[:, None]
    sf.write(dst, y.astype(np.float32), sr, subtype="PCM_16")
    print(f"{dst}: {bars} bars = {n / sr:.3f} s")


def head(src, dst, bpm, bars, repeats):
    x, sr = sf.read(src)
    seg = x[:int(round(bars * 240.0 / bpm * sr))]
    f = int(0.03 * sr)
    r = np.linspace(0, 1, f)[:, None]
    out = seg.copy()
    for _ in range(repeats - 1):
        out = np.concatenate([out[:-f], out[-f:] * (1 - r) + seg[:f] * r, seg[f:]])
    sf.write(dst, out, sr, subtype="FLOAT")
    print(f"{dst}: {len(out) / sr:.3f} s")


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "trim":
        trim(a[0], a[1], float(a[2]))
    elif cmd == "head":
        head(a[0], a[1], float(a[2]), int(a[3]), int(a[4]))
    else:
        sys.exit(__doc__)
