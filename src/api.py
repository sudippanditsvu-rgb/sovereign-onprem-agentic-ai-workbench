from fastapi import FastAPI
from pydantic import BaseModel, Field

from repository import list_audit_logs, list_tasks
from workflow_service import process_preflight_request

app = FastAPI(
    title="Sovereign On-Premise Agentic AI Workbench API",
    version="0.1.0",
)


# pydantic schema : incoming request ka exact structure aur validation rules
class PreflightRequest(BaseModel):
    filename: str = Field(..., min_length=1, description="Uploaded file name.")
    prompt: str = Field(..., min_length=1, description="User instruction or query")
    action_name: str = Field(..., min_length=1, description="Target action name")
    human_approved: bool = Field(default=False, description="Explicit human approval flag")

@app.get("/")
def root_info() -> dict:
    return {
        "project": "Sovereign On-Premise Agentic AI Workbench",
        "status": "running",
        "docs_url": "/docs",
        "health_url": "/health",
    }

@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "mode": "local_on_premise",
        "external_calls": False,
    }

@app.post("/preflight")
def run_preflight(payload: PreflightRequest) -> dict:
    return process_preflight_request(
        filename=payload.filename,
        prompt=payload.prompt,
        action_name=payload.action_name,
        human_approved=payload.human_approved
    )


@app.get("/tasks")
def get_tasks() -> dict:
    return {"tasks": list_tasks()}

@app.get("/audit-logs")
def get_audit_logs(task_id: int | None = None) -> dict:
    return {"audit_logs": list_audit_logs(task_id)}
