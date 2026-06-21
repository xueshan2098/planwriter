from pydantic import BaseModel

class GenerateRequest(BaseModel):
    session_id: str
    template_id: str
    project_name: str
    version: int = 1

class TaskStatus(BaseModel):
    id: str
    status: str
    progress: float
    result_path: str | None
    error: str | None
