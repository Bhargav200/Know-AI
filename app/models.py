from pydantic import BaseModel
from typing import List, Optional


class QueryIn(BaseModel):
    query: str


class ReportOut(BaseModel):
    id: int
    query: str
    title: Optional[str]
    summary: Optional[str]
    created_at: str
    sources: Optional[List[dict]] = None
