"""Create vertical YouTube Shorts video with TTS and text slides."""

from __future__ import annotations

import asyncio
import subprocess
import sys
import textwrap
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

from config import AUDIO_DIR, FPS, VIDEO_HEIGHT, VIDEO_WIDTH, VIDEOS_DIR, VOICE
from script_generator import VideoScript


GRADIENTS = [
    ((15, 32, 80), (45, 120, 200)),
    ((20, 20, 40), (120, 40, 160)),
    ((10, 50, 40), (30, 160, 120)),
    ((60, 20, 20), (200, 80, 40)),
    ((25, 25, 35), (80, 80, 120)),
]


def _get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        # macOS
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Bold.ttf" if bold else "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        # Windows
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _gradient_background(index: int) -> Image.Image:
    top, bottom = GRADIENTS[index % len(GRADIENTS)]
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), top)
    draw = ImageDraw.Draw(img)
    for y in range(VIDEO_HEIGHT):
        ratio = y / VIDEO_HEIGHT
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        draw.line([(0, y), (VIDEO_WIDTH, y)], fill=color)
    return img


def _wrap_text(text: str, width: int = 22) -> str:
    return "\n".join(textwrap.wrap(text, width=width))


def _render_slide(text: str, subtitle: str, slide_index: int, total: int) -> np.ndarray:
    img = _gradient_background(slide_index)
    draw = ImageDraw.Draw(img)

    title_font = _get_font(72, bold=True)
    sub_font = _get_font(36)
    badge_font = _get_font(28, bold=True)

    wrapped = _wrap_text(text, width=18)
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=title_font, spacing=12, align="center")
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (VIDEO_WIDTH - text_w) // 2
    y = (VIDEO_HEIGHT - text_h) // 2 - 80

    draw.multiline_text(
        (x, y),
        wrapped,
        font=title_font,
        fill=(255, 255, 255),
        spacing=12,
        align="center",
        stroke_width=3,
        stroke_fill=(0, 0, 0),
    )

    sub_wrapped = _wrap_text(subtitle, width=28)
    sub_bbox = draw.multiline_textbbox((0, 0), sub_wrapped, font=sub_font, spacing=8, align="center")
    sub_w = sub_bbox[2] - sub_bbox[0]
    draw.multiline_text(
        ((VIDEO_WIDTH - sub_w) // 2, y + text_h + 40),
        sub_wrapped,
        font=sub_font,
        fill=(220, 230, 255),
        spacing=8,
        align="center",
    )

    badge = f"USA JOB TREND  {slide_index + 1}/{total}"
    badge_bbox = draw.textbbox((0, 0), badge, font=badge_font)
    badge_w = badge_bbox[2] - badge_bbox[0] + 40
    badge_h = badge_bbox[3] - badge_bbox[1] + 20
    draw.rounded_rectangle(
        [(60, 80), (60 + badge_w, 80 + badge_h)],
        radius=20,
        fill=(255, 255, 255, 180),
    )
    draw.text((80, 90), badge, font=badge_font, fill=(20, 30, 60))

    draw.text((60, VIDEO_HEIGHT - 100), "Google Trends • USA", font=sub_font, fill=(200, 210, 230))

    return np.array(img)


async def _generate_tts_edge(text: str, output_path: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(str(output_path))


def _generate_tts_macos_say(text: str, output_path: Path) -> None:
    aiff_path = output_path.with_suffix(".aiff")
    subprocess.run(
        ["say", "-v", "Samantha", "-r", "175", "-o", str(aiff_path), text],
        check=True,
    )
    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "LEI16", str(aiff_path), str(output_path)],
        check=True,
    )
    aiff_path.unlink(missing_ok=True)


def _generate_tts_offline(text: str, output_path: Path) -> None:
    import pyttsx3

    engine = pyttsx3.init()
    voices = engine.getProperty("voices")
    for voice in voices:
        name = voice.name.lower()
        if sys.platform == "darwin":
            if "samantha" in name or "english" in name or "us" in name:
                engine.setProperty("voice", voice.id)
                break
        elif "english" in name or "zira" in name:
            engine.setProperty("voice", voice.id)
            break
    engine.setProperty("rate", 165)
    engine.save_to_file(text, str(output_path))
    engine.runAndWait()
    engine.stop()


def _is_valid_audio(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0


async def _generate_tts(text: str, base_path: Path) -> Path:
    mp3_path = base_path.with_suffix(".mp3")
    wav_path = base_path.with_suffix(".wav")

    try:
        await _generate_tts_edge(text, mp3_path)
        if _is_valid_audio(mp3_path):
            print(f"  Audio via Edge TTS: {mp3_path.name}")
            return mp3_path
    except Exception as exc:
        print(f"  Edge TTS failed ({exc})")

    if sys.platform == "darwin":
        try:
            _generate_tts_macos_say(text, wav_path)
            if _is_valid_audio(wav_path):
                print(f"  Audio via macOS say: {wav_path.name}")
                return wav_path
        except Exception as exc:
            print(f"  macOS say failed ({exc})")

    try:
        _generate_tts_offline(text, wav_path)
        if _is_valid_audio(wav_path):
            print(f"  Audio via pyttsx3: {wav_path.name}")
            return wav_path
    except Exception as exc:
        print(f"  pyttsx3 failed ({exc})")

    raise FileNotFoundError(
        "Audio file generate nahi ho payi. Edge TTS, macOS say, aur pyttsx3 sab fail ho gaye."
    )


def create_short_video(script: VideoScript, output_name: str | None = None) -> Path:
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in script.title[:50])
    video_path = VIDEOS_DIR / (output_name or f"{safe_name}.mp4")
    audio_path = asyncio.run(_generate_tts(script.full_narration, AUDIO_DIR / safe_name))
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    all_texts = [script.hook, *script.slides, script.cta]
    subtitles = ["Daily USA job trend update", "Google Trends data", "Explore verified vacancies", "Check employer websites", "Career information", "Subscribe for more"]
    with tempfile.TemporaryDirectory(prefix="agent-render-") as tmp:
        root = Path(tmp)
        # Decode once to PCM so duration is derived from actual audio samples.
        wav = root / "audio.wav"
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)], check=True, timeout=120)
        with wave.open(str(wav), "rb") as audio:
            duration = audio.getnframes() / audio.getframerate()
        if not 0 < duration <= 180:
            raise ValueError("Audio duration outside supported range")
        per_slide = duration / len(all_texts)
        lines = []
        for i, text in enumerate(all_texts):
            name = f"slide{i}.png"
            frame = _render_slide(text, subtitles[min(i, len(subtitles)-1)], i, len(all_texts))
            Image.fromarray(frame).save(root / name)
            lines.extend([f"file {name}", f"duration {per_slide:.9f}"])
        lines.append(f"file slide{len(all_texts)-1}.png")
        manifest = root / "slides.txt"
        manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1", "-i", str(manifest), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "-threads", "2", "-shortest", str(video_path)], check=True, timeout=600)
    return video_path
