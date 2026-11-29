#!/usr/bin/env python3
# Generates a soft, warm ambient piano loop (royalty-free, synthesized).
import math, struct, wave, os

SR = 22050
BASE = os.path.join(os.path.dirname(__file__), "..", "src", "assets", "song.wav")

def note(f, n):  # f=semitone offset from A4(440); n frequency
    return 440.0 * (2 ** (f / 12.0))

# chord progression: Cmaj7, Am7, Fmaj7, G  (warm, hopeful)
# semitone offsets from A4=0
Cmaj7 = [-9, -5, -2, 2]     # C4 E4 G4 B4
Am7   = [-12, -9, -5, -2]   # A3 C4 E4 G4
Fmaj7 = [-16, -12, -9, -5]  # F3 A3 C4 E4
G     = [-14, -10, -7, -2]  # G3 B3 D4 G4
prog = [Cmaj7, Am7, Fmaj7, G]

BAR = 4.0                   # seconds per chord
total = BAR * len(prog)     # 16s loop
N = int(total * SR)
buf = [0.0] * N

def soft_voice(t, freq):
    # mellow timbre: fundamental + gentle harmonics
    return (math.sin(2*math.pi*freq*t)
            + 0.35*math.sin(2*math.pi*2*freq*t)
            + 0.12*math.sin(2*math.pi*3*freq*t))

def add(start, dur, freq, amp, attack=0.01):
    s = int(start*SR); e = min(N, int((start+dur)*SR))
    for i in range(s, e):
        t = (i - s)/SR
        env = (1 - math.exp(-t/attack)) * math.exp(-t*2.6)  # pluck
        buf[i] += amp * env * soft_voice((i)/SR, freq)

def add_pad(start, dur, freq, amp):
    s = int(start*SR); e = min(N, int((start+dur)*SR))
    for i in range(s, e):
        t = (i - s)/SR
        env = min(t/0.8, 1.0) * min((dur - t)/0.8, 1.0)
        env = max(env, 0)
        buf[i] += amp * env * (math.sin(2*math.pi*freq*i/SR) + 0.3*math.sin(2*math.pi*2*freq*i/SR))

for bar, chord in enumerate(prog):
    t0 = bar * BAR
    freqs = [note(x, 0) for x in chord]
    # soft sustained pad on the two lowest voices
    add_pad(t0, BAR, freqs[0]/2, 0.10)
    add_pad(t0, BAR, freqs[1]/2, 0.07)
    # gentle arpeggio, up then down, half-note feel
    pattern = [0,1,2,3,2,1,2,3]
    step = BAR/len(pattern)
    for k, idx in enumerate(pattern):
        add(t0 + k*step, step*2.2, freqs[idx], 0.16, attack=0.008)
    # a high sparkle each bar
    add(t0 + step*0.5, BAR*0.8, freqs[3]*2, 0.05, attack=0.01)

# simple reverb: a couple of attenuated delay taps (wrap for seamless loop)
rev = buf[:]
for delay, g in [(0.09, 0.22), (0.17, 0.14), (0.26, 0.08)]:
    d = int(delay*SR)
    for i in range(N):
        rev[i] += g * buf[i - d]  # negative index wraps = seamless
buf = rev

# normalize
peak = max(1e-6, max(abs(x) for x in buf))
scale = 0.82 / peak
# tiny crossfade at loop seam
xf = int(0.08*SR)
frames = bytearray()
for i in range(N):
    v = buf[i]*scale
    if i < xf:
        a = i/xf
        v = v*a + (buf[N-xf+i]*scale)*(1-a)
    v = max(-1.0, min(1.0, v))
    frames += struct.pack('<h', int(v*32767))

with wave.open(BASE, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(bytes(frames))
print("wrote", BASE, round(len(frames)/1024), "KB")
