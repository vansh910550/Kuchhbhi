from typing import List, Dict, Optional
import random
import logging

logger = logging.getLogger(__name__)

class QueueItem:
    def __init__(self, data: Dict):
        self.title = data.get("title", "Unknown Title")
        self.duration = data.get("duration", 0)
        self.url = data.get("url", "")
        self.yt_url = data.get("yt_url", "")
        self.requester = data.get("requester", {})
        self.audio_file = data.get("audio_file", "")
        self.thumbnail = data.get("thumbnail", "")

class MusicQueue:
    def __init__(self):
        self._queue: List[QueueItem] = []
        self.repeat_mode = "off"  # 'off', 'track', 'queue'
        
    def add(self, item: QueueItem) -> None:
        """Add item to the end of the queue"""
        self._queue.append(item)
        
    def get(self) -> Optional[QueueItem]:
        """Get next item from queue based on repeat mode"""
        if not self._queue:
            return None
            
        if self.repeat_mode == "track":
            return self._queue[0]
        elif self.repeat_mode == "queue":
            item = self._queue.pop(0)
            self._queue.append(item)
            return item
        else:
            return self._queue.pop(0)
            
    def clear(self) -> None:
        """Clear the queue"""
        self._queue.clear()
        
    def remove(self, index: int) -> bool:
        """Remove item at index"""
        try:
            self._queue.pop(index)
            return True
        except IndexError:
            return False
            
    def shuffle(self) -> None:
        """Shuffle the queue"""
        random.shuffle(self._queue)
        
    def toggle_repeat(self) -> str:
        """Cycle through repeat modes"""
        modes = ["off", "track", "queue"]
        current_index = modes.index(self.repeat_mode)
        next_index = (current_index + 1) % len(modes)
        self.repeat_mode = modes[next_index]
        return self.repeat_mode
        
    def is_empty(self) -> bool:
        """Check if queue is empty"""
        return len(self._queue) == 0
        
    def length(self) -> int:
        """Get queue length"""
        return len(self._queue)
        
    def get_queue_list(self) -> List[QueueItem]:
        """Get copy of current queue"""
        return self._queue.copy()