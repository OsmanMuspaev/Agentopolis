import json
import uuid
from typing import Dict, Set
from fastapi import WebSocket
from app.domain.world.events import WorldEvent


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.client_subscriptions: Dict[str, Set[str]] = {}
        self._running = False

    async def startup(self):
        self._running = True

    async def shutdown(self):
        self._running = False
        for ws in self.active_connections.values():
            await ws.close()
        self.active_connections.clear()

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.client_subscriptions[client_id] = set()

    def disconnect(self, client_id: str):
        self.active_connections.pop(client_id, None)
        self.client_subscriptions.pop(client_id, None)

    async def send_personal(self, client_id: str, message: dict):
        ws = self.active_connections.get(client_id)
        if ws:
            await ws.send_text(json.dumps(message))

    async def broadcast(self, message: dict, exclude: str | None = None):
        dead = []
        for client_id, ws in self.active_connections.items():
            if client_id == exclude:
                continue
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                dead.append(client_id)
        for client_id in dead:
            self.disconnect(client_id)

    async def send_to_subscribers(self, topic: str, message: dict):
        for client_id, topics in self.client_subscriptions.items():
            if topic in topics:
                await self.send_personal(client_id, message)

    def subscribe(self, client_id: str, topic: str):
        if client_id in self.client_subscriptions:
            self.client_subscriptions[client_id].add(topic)

    def unsubscribe(self, client_id: str, topic: str):
        if client_id in self.client_subscriptions:
            self.client_subscriptions[client_id].discard(topic)

    def create_envelope(self, msg_type: str, payload: dict) -> dict:
        return {
            "id": str(uuid.uuid4()),
            "timestamp": __import__("datetime").datetime.utcnow().isoformat() + "Z",
            "message": {"type": msg_type, "payload": payload},
        }