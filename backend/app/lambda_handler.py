"""AWS Lambda ASGI entrypoint for FastAPI REST endpoints using Mangum.

Note: Stateful in-memory WebSockets (/ws/events/{event_id}) require either
a persistent uvicorn process (EC2/ECS/Render) or API Gateway WebSocket API + DynamoDB.
"""

from __future__ import annotations

try:
    from mangum import Mangum
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "mangum is required for AWS Lambda ASGI execution. Install backend/requirements-aws.txt."
    ) from exc

from app.main import app

handler = Mangum(app, lifespan="on")
