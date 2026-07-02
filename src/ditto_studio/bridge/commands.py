from pydantic import BaseModel, Field, Discriminator
from typing import Literal, Annotated

class PingCommand(BaseModel):
    type: Literal["core.ping"] = "core.ping"
    client: str

class Pong(BaseModel):
    server_version: str
    uptime_ms: float
    received_at: str

Command = Annotated[
    PingCommand,
    Discriminator("type")   
]
     