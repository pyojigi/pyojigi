# 릴스 효과음 만들기: HTML 의 window.SFX=[[초,"tok|send|pop|key|del|tap|swoosh"],...] 와 const D(길이)를 읽어 wav 생성
# 사용: python3 tools/reel_sfx.py <reel.html> <out.wav>  → ffmpeg 로 mp4 에 합치기
import numpy as np, wave, re, sys, json
html, out = sys.argv[1], sys.argv[2]
src = open(html, encoding="utf-8").read()
ev = json.loads(re.search(r"window\.SFX=(\[.*?\]\]);", src, re.S).group(1).replace("\n", ""))
D = float(re.search(r"const D=([\d.]+)", src).group(1))
SR = 44100; buf = np.zeros(int(SR * D) + SR)
rng = np.random.default_rng(7)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def tone(f0, f1, dur, d, amp):
    n = int(SR * dur); t = np.arange(n) / SR; f = np.linspace(f0, f1, n)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, d)
def noise(dur, d, amp, lp=0.3):
    n = int(SR * dur); x = rng.standard_normal(n); y = np.zeros(n); a = 0
    for i in range(n): a += lp * (x[i] - a); y[i] = a
    return amp * y * env(n, 0.001, d)
def mix(*a):
    n=max(len(x) for x in a); o=np.zeros(n)
    for x in a: o[:len(x)]+=x
    return o
S = {
 "tok": lambda: mix(tone(1500, 900, 0.09, 0.025, 0.55), tone(2200, 1800, 0.05, 0.012, 0.2)),
 "send": lambda: tone(900, 1400, 0.1, 0.03, 0.45),
 "pop": lambda: tone(600, 1300, 0.14, 0.05, 0.45),
 "key": lambda: mix(noise(0.03, 0.006, 0.9, 0.5), tone(3000, 2500, 0.02, 0.004, 0.15)),
 "del": lambda: noise(0.03, 0.005, 0.7, 0.35),
 "tap": lambda: mix(tone(500, 350, 0.05, 0.012, 0.6), noise(0.02, 0.003, 0.3, 0.6)),
 "swoosh": lambda: noise(0.35, 0.12, 1.2, 0.08) * np.sin(np.linspace(0, np.pi, int(SR * 0.35))),
}
for t, k in ev:
    s = S[k](); i = int(t * SR); buf[i:i + len(s)] += s
buf = buf[:int(SR * D)]; buf = buf / max(1e-9, np.abs(buf).max()) * 0.8
pcm = (np.repeat(buf[:, None], 2, 1) * 32767).astype("<i2")
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
print("events", len(ev))
