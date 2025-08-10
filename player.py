import os
import asyncio
import logging
from typing import Optional, Dict, Union
from pyrogram import Client
from pyrogram.types import Message, Chat
from pytgcalls import PyTgCalls
from pytgcalls.types import Update
from pytgcalls.types.input_stream import AudioPiped, AudioParameters
from pytgcalls.exceptions import GroupCallNotFound, NotInGroupCallError

from .queue import MusicQueue, QueueItem
from .utils import YTDL, FFmpeg, Helpers
from .config import config

logger = logging.getLogger(__name__)

class MusicPlayer:
    def __init__(self, client: Client):
        self.client = client
        self.calls = PyTgCalls(client)
        self.queues: Dict[int, MusicQueue] = {}  # chat_id: MusicQueue
        self.current_chats: Dict[int, int] = {}  # user_id: chat_id
        self.active_chats = set()
        
        # Register PyTgCalls event handlers
        self.calls.on_stream_end(self.stream_end_handler)
        self.calls.on_closed_voice_chat(self.voice_chat_closed)
        
    def get_queue(self, chat_id: int) -> MusicQueue:
        """Get or create queue for chat"""
        if chat_id not in self.queues:
            self.queues[chat_id] = MusicQueue()
        return self.queues[chat_id]
        
    async def start(self):
        """Start the PyTgCalls client"""
        await self.calls.start()
        
    async def stream_end_handler(self, _, update: Update):
        """Handler for when stream ends"""
        chat_id = update.chat_id
        queue = self.get_queue(chat_id)
        
        # Clean up current track
        if queue.length() > 0 or queue.repeat_mode != "off":
            await self.play_next(chat_id)
            
    async def voice_chat_closed(self, _, chat_id: int):
        """Handler for when voice chat is closed"""
        self.active_chats.discard(chat_id)
        if chat_id in self.queues:
            self.queues[chat_id].clear()
            
    async def play_next(self, chat_id: int):
        """Play next track in queue"""
        queue = self.get_queue(chat_id)
        
        if queue.is_empty() and queue.repeat_mode == "off":
            self.active_chats.discard(chat_id)
            return
            
        item = queue.get()
        if not item:
            return
            
        try:
            # Try streaming directly first
            if item.url:
                await self.calls.join_group_call(
                    chat_id,
                    AudioPiped(
                        item.url,
                        AudioParameters(
                            bitrate=config.BITRATE,
                        ),
                        **FFmpeg.get_ffmpeg_options(config.BITRATE)
                    )
                )
                self.active_chats.add(chat_id)
                return
                
            # Fallback to downloaded file
            if item.audio_file and os.path.exists(item.audio_file):
                await self.calls.join_group_call(
                    chat_id,
                    AudioPiped(
                        item.audio_file,
                        AudioParameters(
                            bitrate=config.BITRATE,
                        ),
                        **FFmpeg.get_ffmpeg_options(config.BITRATE)
                    )
                )
                self.active_chats.add(chat_id)
                
        except GroupCallNotFound:
            logger.error(f"No active group call in chat {chat_id}")
        except Exception as e:
            logger.error(f"Error playing track in chat {chat_id}: {e}")
            # Try with next track
            await self.play_next(chat_id)
            
    async def play(
        self,
        chat: Chat,
        requester: Dict,
        query: str,
        reply_to_message: Message = None
    ) -> Union[QueueItem, str]:
        """Add track to queue and start playing"""
        chat_id = chat.id
        queue = self.get_queue(chat_id)
        
        # Check if query is a reply to audio file
        if reply_to_message and reply_to_message.audio:
            audio = reply_to_message.audio
            item = QueueItem({
                "title": audio.title or audio.file_name,
                "duration": audio.duration,
                "url": None,
                "yt_url": None,
                "requester": requester,
                "audio_file": None,  # Telegram audio files are streamable directly
                "thumbnail": None,
            })
            queue.add(item)
            
            if chat_id not in self.active_chats:
                await self.play_next(chat_id)
                
            return item
            
        # Handle YouTube URLs or search queries
        info = await YTDL.extract_info(query)
        if not info:
            return "Sorry, I couldn't find or download that track."
            
        item = QueueItem({
            "title": info.get("title", "Unknown Title"),
            "duration": info.get("duration", 0),
            "url": info.get("url"),
            "yt_url": info.get("webpage_url"),
            "requester": requester,
            "audio_file": None,
            "thumbnail": info.get("thumbnail"),
        })
        
        # If no direct stream URL, download the audio
        if not item.url:
            item.audio_file = await YTDL.download_audio(item.yt_url)
            if not item.audio_file:
                return "Sorry, I couldn't download that track."
                
        queue.add(item)
        
        if chat_id not in self.active_chats:
            await self.play_next(chat_id)
            
        return item
        
    async def pause(self, chat_id: int) -> bool:
        """Pause playback"""
        try:
            await self.calls.pause_stream(chat_id)
            return True
        except (GroupCallNotFound, NotInGroupCallError):
            return False
            
    async def resume(self, chat_id: int) -> bool:
        """Resume playback"""
        try:
            await self.calls.resume_stream(chat_id)
            return True
        except (GroupCallNotFound, NotInGroupCallError):
            return False
            
    async def stop(self, chat_id: int) -> bool:
        """Stop playback and clear queue"""
        try:
            await self.calls.leave_group_call(chat_id)
            self.get_queue(chat_id).clear()
            self.active_chats.discard(chat_id)
            return True
        except (GroupCallNotFound, NotInGroupCallError):
            return False
            
    async def skip(self, chat_id: int) -> bool:
        """Skip current track"""
        try:
            await self.calls.change_stream(
                chat_id,
                AudioPiped("")  # Empty stream to trigger end handler
            )
            return True
        except (GroupCallNotFound, NotInGroupCallError):
            return False
            
    async def set_volume(self, chat_id: int, volume: int) -> bool:
        """Set playback volume (0-200)"""
        try:
            await self.calls.change_volume_call(chat_id, volume)
            return True
        except (GroupCallNotFound, NotInGroupCallError):
            return False
            
    async def get_current_playback(self, chat_id: int) -> Optional[QueueItem]:
        """Get currently playing track"""
        queue = self.get_queue(chat_id)
        if not queue.is_empty():
            return queue.get_queue_list()[0]
        return None
        
    def is_playing(self, chat_id: int) -> bool:
        """Check if currently playing in chat"""
        return chat_id in self.active_chats