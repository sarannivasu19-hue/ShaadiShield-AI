"""Event-isolated WebSocket connection manager for real-time broadcasts & private chat."""

from __future__ import annotations

import asyncio
from typing import Any, Dict, Set

from fastapi import WebSocket


class EventConnectionManager:
    """Maintains active Guest & Organizer WebSocket connections per event_id."""

    def __init__(self) -> None:
        self._guest_sockets: Dict[str, Dict[str, Set[WebSocket]]] = {}
        self._organizer_sockets: Dict[str, Dict[str, Set[WebSocket]]] = {}
        self._lock = asyncio.Lock()

    async def connect_guest(self, event_id: str, guest_id: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._guest_sockets.setdefault(event_id, {}).setdefault(guest_id, set()).add(ws)

    async def disconnect_guest(self, event_id: str, guest_id: str, ws: WebSocket) -> None:
        async with self._lock:
            event_map = self._guest_sockets.get(event_id, {})
            sockets = event_map.get(guest_id)
            if sockets and ws in sockets:
                sockets.remove(ws)
                if not sockets:
                    event_map.pop(guest_id, None)

    async def connect_organizer(self, event_id: str, organizer_id: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._organizer_sockets.setdefault(event_id, {}).setdefault(organizer_id, set()).add(ws)

    async def disconnect_organizer(self, event_id: str, organizer_id: str, ws: WebSocket) -> None:
        async with self._lock:
            event_map = self._organizer_sockets.get(event_id, {})
            sockets = event_map.get(organizer_id)
            if sockets and ws in sockets:
                sockets.remove(ws)
                if not sockets:
                    event_map.pop(organizer_id, None)

    def get_connected_guest_ids(self, event_id: str) -> Set[str]:
        return set(self._guest_sockets.get(event_id, {}).keys())

    async def _send_to_map(
        self,
        store: Dict[str, Dict[str, Set[WebSocket]]],
        event_id: str,
        target_id: str,
        payload: Dict[str, Any],
    ) -> bool:
        event_map = store.get(event_id, {})
        sockets = list(event_map.get(target_id, set()))
        if not sockets:
            return False

        delivered = False
        stale: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_json(payload)
                delivered = True
            except Exception:
                stale.append(ws)

        if stale:
            async with self._lock:
                for ws in stale:
                    event_map.get(target_id, set()).discard(ws)
        return delivered

    async def send_to_guest(
        self, event_id: str, guest_id: str, payload: Dict[str, Any]
    ) -> bool:
        return await self._send_to_map(self._guest_sockets, event_id, guest_id, payload)

    async def send_to_organizer(
        self, event_id: str, organizer_id: str, payload: Dict[str, Any]
    ) -> bool:
        return await self._send_to_map(self._organizer_sockets, event_id, organizer_id, payload)


ws_manager = EventConnectionManager()
