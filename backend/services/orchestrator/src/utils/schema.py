from pydantic import BaseModel
from typing import Any, Dict, Optional

class BaseEvent(BaseModel):
    eventId: str
    type: str
    workflowId: Optional[str]
    instanceId: Optional[str]
    nodeId: Optional[str]
    payload: Optional[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]]