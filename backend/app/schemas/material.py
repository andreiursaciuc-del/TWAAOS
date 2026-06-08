from datetime import datetime

from pydantic import BaseModel


class EventMaterialRead(BaseModel):
    id: int
    event_id: int
    file_name: str
    content_type: str | None
    file_size: int
    uploaded_at: datetime
    download_url: str
