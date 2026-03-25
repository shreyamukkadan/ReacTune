import asyncio
import pandas as pd

from fastapi import WebSocket

from backend.models.datamodels import ClientData
from backend.utils.logger import get_logger
from processing.mood_processor import MoodProcessor, EEGCaps

from .base_manager import BaseWebSocketManager
from .message_sender import send_audio_feature_data, send_queue_data, send_brain_data
from .recommendation import rank_tracks
from .streaming_loop import stream_loop

send_logger = get_logger(f"send_websocket")


class WebsocketManager(BaseWebSocketManager):
    def __init__(self, websocket: WebSocket):

        super().__init__(
            client_data=ClientData(
                stopPlayback=False,
                accessToken=None,
                tempo=None,
                checked=[],
                markets=None,
            ),
            websocket=websocket,
            send_stream_func=self.send_streaming_data,
            should_start_stream=lambda: self.client_data["accessToken"] is not None,
        )

        self.stream_started = False
        self.streaming_task = None

        self.mood_processor = MoodProcessor(EEGCaps.NeurosityCrown)
        self.mood_processor.__enter__()

    # Delegation wrappers used by streaming_loop.py
    async def send_audio_feature_data(self, df):
        return await send_audio_feature_data(self.websocket, df)

    async def send_queue_data(self, data):
        return await send_queue_data(self.websocket, data)

    async def send_brain_data(self, a, b, t, affected=None, sensors=None):
        return await send_brain_data(self.websocket, a, b, t, affected, sensors)

    def get_feedback_df(self, ft, df):
        return rank_tracks(ft, df)

    async def send_streaming_data(self, client_data):
        if self.stream_started:
            return

        self.stream_started = True
        self.streaming_task = asyncio.create_task(
            stream_loop(self, client_data)
        )

    async def cleanup(self):
        if self.streaming_task is not None:
            self.streaming_task.cancel()
            try:
                await self.streaming_task
            except asyncio.CancelledError:
                pass

        if self.mood_processor is not None:
            self.mood_processor.__exit__(None, None, None)

        send_logger.debug("Cleanup done.")
