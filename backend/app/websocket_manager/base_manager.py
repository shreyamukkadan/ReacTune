import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from typing import Any, Callable

from backend.utils.logger import get_logger
receive_logger = get_logger(f"receive_base")
send_logger = get_logger(f"send_base")


class BaseWebSocketManager:
    def __init__(
        self,
        client_data,
        websocket: WebSocket,
        send_stream_func: Callable[[dict], Any],
        should_start_stream: Callable[[], bool],
    ):
        self.client_data = client_data.model_dump()
        self.websocket = websocket
        self.send_stream_func = send_stream_func
        self.should_start_stream = should_start_stream

    async def receive_data(self) -> None:
        while True:
            try:
                data = await self.websocket.receive_json()
                self.client_data.update(data)
                receive_logger.debug(f"Receiving {data=}")
            except WebSocketDisconnect:
                if hasattr(self, "cleanup"):
                    await self.cleanup()
                break
            except Exception:
                break

    async def send_data(self) -> None:
        while True:
            try:
                if self.should_start_stream():
                    await self.send_stream_func(self.client_data)
                await asyncio.sleep(1)
            except WebSocketDisconnect:
                if hasattr(self, "cleanup"):
                    await self.cleanup()
                break
            except Exception:
                break