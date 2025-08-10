import os
import logging
from typing import Optional
from pyrogram import Client, filters, enums
from pyrogram.types import (
    Message, 
    InlineKeyboardMarkup, 
    InlineKeyboardButton,
    CallbackQuery
)

from .player import MusicPlayer
from .queue import MusicQueue
from .utils import Helpers, YTDL
from .config import config

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize bot and player
app = Client(
    config.SESSION_NAME,
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN
)
player = MusicPlayer(app)

# Helper functions
async def is_admin(_, __, message: Message) -> bool:
    """Check if user is admin in group"""
    if message.chat.type not in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP):
        return True
        
    user = await app.get_chat_member(message.chat.id, message.from_user.id)
    return Helpers.is_admin(user)

admin_filter = filters.create(is_admin)

async def log_error(error: str):
    """Log error to configured log chat"""
    if config.LOG_CHAT_ID:
        try:
            await app.send_message(config.LOG_CHAT_ID, f

