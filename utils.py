import os
import re
import subprocess
import asyncio
import logging
from typing import Dict, Optional, Tuple
import yt_dlp
from yt_dlp.utils import DownloadError

logger = logging.getLogger(__name__)

class YTDL:
    @staticmethod
    async def extract_info(url: str) -> Optional[Dict]:
        """Extract info from YouTube URL or search query"""
        loop = asyncio.get_event_loop()
        
        ytdl = yt_dlp.YoutubeDL({
            "format": "bestaudio/best",
            "quiet": True,
            "no_warnings": True,
            "default_search": "ytsearch",
            "source_address": "0.0.0.0",
            "noplaylist": True,
        })
        
        try:
            info = await loop.run_in_executor(
                None, 
                lambda: ytdl.extract_info(url, download=False)
            )
            
            if "entries" in info:
                info = info["entries"][0]
                
            return info
        except DownloadError as e:
            logger.error(f"YTDL DownloadError: {e}")
            return None
        except Exception as e:
            logger.error(f"YTDL Error: {e}")
            return None
            
    @staticmethod
    async def download_audio(url: str) -> Optional[str]:
        """Download audio file and return path"""
        loop = asyncio.get_event_loop()
        temp_dir = "downloads"
        os.makedirs(temp_dir, exist_ok=True)
        
        ytdl = yt_dlp.YoutubeDL({
            "format": "bestaudio/best",
            "outtmpl": os.path.join(temp_dir, "%(id)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "source_address": "0.0.0.0",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
        
        try:
            info = await loop.run_in_executor(
                None, 
                lambda: ytdl.extract_info(url, download=True)
            )
            
            if "entries" in info:
                info = info["entries"][0]
                
            filename = ytdl.prepare_filename(info)
            base, _ = os.path.splitext(filename)
            audio_file = base + ".mp3"
            
            return audio_file
        except DownloadError as e:
            logger.error(f"YTDL DownloadError: {e}")
            return None
        except Exception as e:
            logger.error(f"YTDL Error: {e}")
            return None

class FFmpeg:
    @staticmethod
    def get_ffmpeg_options(bitrate: int = 128) -> Dict:
        """Get FFmpeg options for streaming"""
        return {
            "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            "options": f"-vn -b:a {bitrate}k -ac 2 -ar 48000",
        }
        
    @staticmethod
    def convert_to_raw(audio_file: str) -> Tuple[str, subprocess.Popen]:
        """Convert audio file to raw PCM for streaming"""
        command = [
            "ffmpeg",
            "-i", audio_file,
            "-f", "s16le",
            "-ac", "2",
            "-ar", "48000",
            "-acodec", "pcm_s16le",
            "-"
        ]
        
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        
        return process.stdout.read(), process
        
    @staticmethod
    def get_duration(audio_file: str) -> float:
        """Get audio file duration in seconds"""
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", 
                 "-of", "default=noprint_wrappers=1:nokey=1", audio_file],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            return float(result.stdout)
        except Exception as e:
            logger.error(f"FFprobe error: {e}")
            return 0

class Helpers:
    @staticmethod
    def format_duration(seconds: int) -> str:
        """Format duration in seconds to HH:MM:SS"""
        seconds = int(seconds)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"
        
    @staticmethod
    def clean_filename(filename: str) -> str:
        """Clean filename to remove invalid characters"""
        return re.sub(r'[\\/*?:"<>|]', "", filename)
        
    @staticmethod
    def is_admin(chat_member) -> bool:
        """Check if user is admin in group"""
        if not chat_member:
            return False
        return chat_member.status in ("creator", "administrator")