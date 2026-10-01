from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.infrastructure.websocket.manager import connection_manager
from app.domain.agents.service import AgentService
from app.domain.world.service import WorldService


router = APIRouter()

agent_service = AgentService()
world_service = WorldService()


@router.websocket("/connect")
async def websocket_endpoint(
    websocket: WebSocket,
    client_id: str = Query(default=None),
):
    if not client_id:
        import uuid
        client_id = str(uuid.uuid4())

    await connection_manager.connect(websocket, client_id)

    try:
        await connection_manager.send_personal(
            client_id,
            connection_manager.create_envelope("sync:full", world_service.get_snapshot()),
        )

        while True:
            data = await websocket.receive_text()
            await handle_message(client_id, data)

    except WebSocketDisconnect:
        connection_manager.disconnect(client_id)
    except Exception as e:
        print(f"WebSocket error: {e}")
        connection_manager.disconnect(client_id)


async def handle_message(client_id: str, raw_data: str):
    import json
    try:
        envelope = json.loads(raw_data)
        message = envelope.get("message", {})
        msg_type = message.get("type")
        payload = message.get("payload", {})

        if msg_type == "user:inject":
            await handle_user_inject(client_id, payload)
        elif msg_type == "sync:request":
            await connection_manager.send_personal(
                client_id,
                connection_manager.create_envelope("sync:full", world_service.get_snapshot()),
            )
        elif msg_type == "subscribe":
            topic = payload.get("topic")
            if topic:
                connection_manager.subscribe(client_id, topic)
        elif msg_type == "unsubscribe":
            topic = payload.get("topic")
            if topic:
                connection_manager.unsubscribe(client_id, topic)

    except json.JSONDecodeError:
        await connection_manager.send_personal(
            client_id,
            connection_manager.create_envelope("error", {"code": "INVALID_JSON", "message": "Invalid JSON"}),
        )
    except Exception as e:
        await connection_manager.send_personal(
            client_id,
            connection_manager.create_envelope("error", {"code": "HANDLER_ERROR", "message": str(e)}),
        )


async def handle_user_inject(client_id: str, payload: dict):
    event_text = payload.get("event", "")
    params = payload.get("params", {})

    event = world_service.inject_event(event_text, params)

    await connection_manager.broadcast(
        connection_manager.create_envelope("world:event", event.model_dump(mode="json"))
    )