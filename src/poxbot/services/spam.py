from collections import deque
from time import monotonic

from discord import Member, User

from ..services.database import DatabaseManager


class AntiSpamManager:
    def __init__(
        self,
        database_manager: DatabaseManager,
        time_window: int = 5,
        max_messages_per_window: int = 5,
    ):
        self.db = database_manager
        self.time_window = time_window
        self.max_messages_per_window = max_messages_per_window
        self.user_message_timestamps: dict[int, deque[float]] = {}

    def _prune(self, user_id: int, now: float) -> None:
        timestamps = self.user_message_timestamps.get(user_id)
        if timestamps is None:
            return

        while timestamps and now - timestamps[0] >= self.time_window:
            timestamps.popleft()

        if not timestamps:
            del self.user_message_timestamps[user_id]

    def record_message(self, user: User | Member):
        now = monotonic()

        self._prune(user.id, now)
        self.user_message_timestamps.setdefault(
            user.id,
            deque(),
        ).append(now)

    def is_spamming(self, user: User | Member) -> bool:
        self._prune(user.id, monotonic())
        return (
            len(self.user_message_timestamps.get(user.id, ()))
            > self.max_messages_per_window
        )

    def cleanup(self) -> None:
        now = monotonic()
        for user_id in tuple(self.user_message_timestamps):
            self._prune(user_id, now)
