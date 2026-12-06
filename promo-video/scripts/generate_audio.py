"""Generate synced voiceover (edge-tts), ambient music bed, SFX, and -14 LUFS master mix.

All timing targets match the 40.0-second (1200 frames @ 30fps) storyboard:
  Shot 1 (0.0s - 4.0s):   Hook
  Shot 2 (4.0s - 9.0s):   Problem
  Shot 3 (9.0s - 14.0s):  Solution
  Shot 4 (14.0s - 20.0s): Feature 1 (Report Reading & Confirm)
  Shot 5 (20.0s - 26.0s): Feature 2 (Explained Risk & What-If)
  Shot 6 (26.0s - 32.0s): Feature 3 (Trends, Hindi & Privacy)
  Shot 7 (32.0s - 36.0s): Architecture
  Shot 8 (36.0s - 40.0s): Closing
"""

from __future__ import annotations

import asyncio
import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

import edge_tts
import numpy as np

PROMO_DIR = Path(__file__).resolve().parent.parent
AUDIO_OUT = PROMO_DIR / "public" / "audio"
TMP_DIR = PROMO_DIR / "scripts" / "_audio_tmp"

SAMPLE_RATE = 44100
TOTAL_DURATION = 40.0

VOICE = "en-US-AndrewNeural"

SEGMENTS = [
    {"id": "01_hook", "start": 0.25, "max_dur": 3.5, "text": "Sparkers Health. Your lab report, read carefully."},
    {"id": "02_problem", "start": 4.20, "max_dur": 4.5, "text": "Most lab sheets hand you raw numbers, with no clue which values matter."},
    {"id": "03_solution", "start": 9.20, "max_dur": 4.5, "text": "Sparkers turns any report into a calibrated screening estimate across five conditions."},
    {"id": "04_feat1", "start": 14.20, "max_dur": 5.5, "text": "Upload a PDF or photo. Verify every extracted value beside its original report line."},
    {"id": "05_feat2", "start": 20.20, "max_dur": 5.5, "text": "See your risk scale, top contributing factors, and test changes live with What-If sliders."},
    {"id": "06_feat3", "start": 26.20, "max_dur": 5.5, "text": "Track trends over time, switch to Hindi anytime, and export or erase data."},
    {"id": "07_arch", "start": 32.15, "max_dur": 3.6, "text": "React talks to FastAPI and local models, backed by Supabase."},
    {"id": "08_close", "start": 36.20, "max_dur": 3.5, "text": "Sparkers Health. Screening support, built by Aditya and Akshat."},
]

CUT_TIMES = [4.0, 9.0, 14.0, 20.0, 26.0, 32.0, 36.0]
CLICK_TIMES = [15.4, 17.6, 22.8, 24.4, 28.5, 30.2]


def find_ffmpeg() -> str:
    for p in (PROMO_DIR / "node_modules").rglob("ffmpeg.exe"):
        return str(p)
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise FileNotFoundError("ffmpeg.exe not found in promo-video/node_modules or PATH")


def write_wav_mono(path: Path, samples: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    clipped = np.clip(samples, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32767.0
        if wf.getnchannels() == 2:
            arr = arr.reshape(-1, 2).mean(axis=1)
        return arr


async def synth_voice_segments() -> list[dict]:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for seg in SEGMENTS:
        mp3_path = TMP_DIR / f"{seg['id']}.mp3"
        comm = edge_tts.Communicate(seg["text"], VOICE, rate="-3%")
        await comm.save(str(mp3_path))
        results.append({**seg, "mp3": str(mp3_path)})
    return results


def build_music_bed() -> np.ndarray:
    """Warm, calm minimalist clinical bed at 120 BPM (0.5s beat) with gentle pulse + chord progression."""
    n = int(TOTAL_DURATION * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    bed = np.zeros(n, dtype=np.float32)

    # Calm warm chord progression (Dm9 -> Bbmaj7 -> Fmaj7 -> C6, 4s per chord = 16s loop)
    chords = [
        [146.83, 220.00, 261.63, 329.63],  # Dm9-ish
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [130.81, 196.00, 220.00, 261.63],  # C6
    ]
    chord_dur = 4.0
    for idx in range(int(TOTAL_DURATION / chord_dur)):
        c_freqs = chords[idx % len(chords)]
        s0 = int(idx * chord_dur * SAMPLE_RATE)
        s1 = min(n, int((idx + 1) * chord_dur * SAMPLE_RATE))
        lt = np.arange(s1 - s0, dtype=np.float32) / SAMPLE_RATE
        env = np.sin(np.pi * lt / chord_dur) ** 0.35
        chord_sig = np.zeros_like(lt)
        for f in c_freqs:
            chord_sig += 0.18 * np.sin(2.0 * np.pi * f * lt) + 0.04 * np.sin(4.0 * np.pi * f * lt)
        bed[s0:s1] += chord_sig * env * 0.25

    # Soft muted marimba/kalimba pulse every 0.5s (120 BPM)
    arp_notes = [293.66, 329.63, 440.00, 329.63, 261.63, 329.63, 392.00, 329.63]
    beat = 0.5
    for b_idx in range(int(TOTAL_DURATION / beat) - 2):
        start_s = int(b_idx * beat * SAMPLE_RATE)
        dur_s = int(0.32 * SAMPLE_RATE)
        end_s = min(n, start_s + dur_s)
        lt = np.arange(end_s - start_s, dtype=np.float32) / SAMPLE_RATE
        freq = arp_notes[b_idx % len(arp_notes)]
        pluck = np.sin(2.0 * np.pi * freq * lt) * np.exp(-lt * 11.0)
        # Fade in gentle
        amp = 0.09 if (b_idx % 2 == 0) else 0.05
        bed[start_s:end_s] += pluck * amp

    # Soft fade-in (0.4s) & fade-out (1.2s)
    fade_in = int(0.4 * SAMPLE_RATE)
    fade_out = int(1.2 * SAMPLE_RATE)
    bed[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    bed[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
    return bed


def build_sfx_track() -> np.ndarray:
    """Soft transition whooshes, crisp UI clicks, and a gentle logo sting at 36.0s."""
    n = int(TOTAL_DURATION * SAMPLE_RATE)
    sfx = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(42)

    # Soft filtered whoosh on cuts
    for ct in CUT_TIMES:
        dur = 0.26
        s0 = max(0, int((ct - 0.13) * SAMPLE_RATE))
        s1 = min(n, int((ct + 0.13) * SAMPLE_RATE))
        lt = np.arange(s1 - s0, dtype=np.float32) / SAMPLE_RATE
        noise = rng.normal(0, 1, size=len(lt)).astype(np.float32)
        # Smooth moving-average low-pass for gentle air sound
        kernel = np.ones(28, dtype=np.float32) / 28.0
        soft_noise = np.convolve(noise, kernel, mode="same")
        env = np.maximum(0.0, np.sin(np.pi * lt / dur)) ** 1.6
        sfx[s0:s1] += soft_noise * env * 0.16

    # Subtle UI click on cursor interactions
    for clk in CLICK_TIMES:
        s0 = int(clk * SAMPLE_RATE)
        s1 = min(n, s0 + int(0.04 * SAMPLE_RATE))
        lt = np.arange(s1 - s0, dtype=np.float32) / SAMPLE_RATE
        tick = (np.sin(2.0 * np.pi * 1350.0 * lt) + 0.5 * np.sin(2.0 * np.pi * 2400.0 * lt)) * np.exp(-lt * 160.0)
        sfx[s0:s1] += tick * 0.14

    # Clean harmonic logo sting at 36.0s
    sting_s0 = int(36.0 * SAMPLE_RATE)
    sting_s1 = min(n, sting_s0 + int(1.6 * SAMPLE_RATE))
    lt = np.arange(sting_s1 - sting_s0, dtype=np.float32) / SAMPLE_RATE
    sting = (
        0.55 * np.sin(2.0 * np.pi * 440.0 * lt)
        + 0.45 * np.sin(2.0 * np.pi * 659.25 * lt)
        + 0.35 * np.sin(2.0 * np.pi * 880.0 * lt)
    ) * np.exp(-lt * 2.6) * np.minimum(1.0, lt / 0.02)
    sfx[sting_s0:sting_s1] += sting * 0.18
    return sfx


def main() -> int:
    ffmpeg = find_ffmpeg()
    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    segments = asyncio.run(synth_voice_segments())

    # Convert each VO mp3 to wav, check duration, and place onto master VO timeline
    n_total = int(TOTAL_DURATION * SAMPLE_RATE)
    vo_track = np.zeros(n_total, dtype=np.float32)
    timing_report = []

    for seg in segments:
        wav_path = TMP_DIR / f"{seg['id']}.wav"
        subprocess.run(
            [ffmpeg, "-y", "-i", seg["mp3"], "-ar", str(SAMPLE_RATE), "-ac", "1", str(wav_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        samples = read_wav_mono(wav_path)
        dur = len(samples) / SAMPLE_RATE
        # If slightly longer than max_dur, speed up gently via atempo
        if dur > seg["max_dur"]:
            ratio = min(1.35, dur / seg["max_dur"] * 1.03)
            adj_wav = TMP_DIR / f"{seg['id']}_fit.wav"
            subprocess.run(
                [ffmpeg, "-y", "-i", str(wav_path), "-filter:a", f"atempo={ratio:.3f}", str(adj_wav)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            samples = read_wav_mono(adj_wav)
            dur = len(samples) / SAMPLE_RATE

        start_idx = int(seg["start"] * SAMPLE_RATE)
        end_idx = min(n_total, start_idx + len(samples))
        vo_track[start_idx:end_idx] += samples[: end_idx - start_idx]
        timing_report.append(
            {
                "id": seg["id"],
                "start": seg["start"],
                "end": round(seg["start"] + dur, 2),
                "duration": round(dur, 2),
                "text": seg["text"],
            }
        )

    # Normalize VO peak cleanly before ducking
    vo_peak = float(np.max(np.abs(vo_track))) or 1.0
    vo_track = vo_track / vo_peak * 0.78

    # Compute smooth voice-activity envelope for automatic music ducking (-10 dB under voice)
    abs_vo = np.abs(vo_track)
    win = int(0.18 * SAMPLE_RATE)
    kernel = np.ones(win, dtype=np.float32) / win
    env = np.convolve(abs_vo, kernel, mode="same")
    duck_gain = np.where(env > 0.015, 0.34, 1.0).astype(np.float32)
    # Smooth ducking transitions (~0.25s)
    smooth_k = np.ones(int(0.25 * SAMPLE_RATE), dtype=np.float32) / int(0.25 * SAMPLE_RATE)
    duck_gain = np.convolve(duck_gain, smooth_k, mode="same")

    music = build_music_bed() * duck_gain
    sfx = build_sfx_track()

    vo_wav = TMP_DIR / "master_vo.wav"
    bg_wav = TMP_DIR / "master_bg.wav"
    mix_raw = TMP_DIR / "master_raw.wav"
    master_mp3 = AUDIO_OUT / "master-audio.mp3"

    write_wav_mono(vo_wav, vo_track)
    write_wav_mono(bg_wav, music + sfx)
    write_wav_mono(mix_raw, vo_track + music + sfx)

    # Normalize final stereo master to -14 LUFS with true-peak ceiling -1.5 dBTP
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(mix_raw),
            "-ac",
            "2",
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=9",
            "-b:a",
            "192k",
            str(master_mp3),
        ],
        check=True,
    )

    (AUDIO_OUT / "vo-timings.json").write_text(json.dumps(timing_report, indent=2), encoding="utf-8")
    print("Generated audio timings:")
    for item in timing_report:
        print(f"  {item['id']}: {item['start']:.2f}s -> {item['end']:.2f}s ({item['duration']:.2f}s)")
    print(f"Master audio written to: {master_mp3}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
