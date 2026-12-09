import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import wave
from script_generator import VideoScript
import video_creator


class RenderTest(unittest.TestCase):
    def test_real_ffmpeg_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audio = root / "test.wav"
            with wave.open(str(audio), "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(44100)
                out.writeframes(bytes(44100 * 2))
            async def fake_tts(*args):
                return audio
            script = VideoScript(title="Test", description="", tags=[], hook="Test", slides=["Example"], cta="End", full_narration="Test")
            with patch.object(video_creator, "_generate_tts", fake_tts), patch.object(video_creator, "VIDEOS_DIR", root), patch.object(video_creator, "AUDIO_DIR", root):
                result = video_creator.create_short_video(script)
                self.assertGreater(result.stat().st_size, 0)
