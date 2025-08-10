import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Telegram API credentials
    API_ID = int(os.getenv("API_ID", 0))
    API_HASH = os.getenv("API_HASH", "")
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    
    # Bot owner and logging
    OWNER_ID = int(os.getenv("OWNER_ID", 0))
    LOG_CHAT_ID = int(os.getenv("LOG_CHAT_ID", 0))
    
    # Optional Redis URL for persistent queue
    REDIS_URL = os.getenv("REDIS_URL", "")
    
    # Other settings
    MAX_PLAYLIST_SIZE = int(os.getenv("MAX_PLAYLIST_SIZE", 50))
    SESSION_NAME = os.getenv("SESSION_NAME", "musicbot")
    
    # Audio quality settings
    AUDIO_QUALITY = os.getenv("AUDIO_QUALITY", "high")  # low, medium, high
    BITRATE = int(os.getenv("BITRATE", 128))  # 64, 96, 128, 192, 256, 320

config = Config()