from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from approval_gate import check_action_permission
from llm_client import DEFAULT_BASE_URL, check_runtime_status, generate_local_response
from model_router import route_request
from repository import list_audit_logs, list_tasks, log_audit_event
from workflow_service import process_preflight_request
from task_router_logic import classify_task


from pathlib import Path
from fastapi.staticfiles import StaticFiles

from agent_tools import execute_agent_step
from local_rag import build_rag_context
from deliverable_sandbox import write_sandbox_deliverable

from pathlib import Path
import tempfile

from fastapi import File, HTTPException, UploadFile
from ocr_extractor import extract_document_preview

from fastapi import Query

app = FastAPI(
    title="Sovereign On-Premise Agentic AI Workbench API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")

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
def get_audit_logs(
    task_id: int | None = None,
    event_type: str | None = None,
    outcome: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict:
    logs = list_audit_logs(task_id=task_id)  # existing helper in your repo

    if event_type:
        et = event_type.strip().lower()
        logs = [row for row in logs if str(row.get("event_type", "")).lower() == et]

    if outcome:
        oc = outcome.strip().lower()
        logs = [row for row in logs if str(row.get("outcome", "")).lower() == oc]

    logs = logs[:limit]
    return {"count": len(logs), "audit_logs": logs}


class RoutePreviewRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Prompt to classify and route")
    base_url: str = Field(default=DEFAULT_BASE_URL, min_length=1, description="Target local or private LLM endpoint")


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Prompt for local model")
    document_text: str | None = Field(default=None, description="Optional raw document text for local RAG")
    action_name: str = Field(default="local_draft", min_length=1, description="Action being performed")
    human_approved: bool = Field(default=True, description="Explicit human approval flag")
    task_id: int | None = Field(default=None, description="Optional linked task ID")
    base_url: str = Field(default=DEFAULT_BASE_URL, min_length=1, description="Target local or private LLM endpoint")


@app.get("/llm/status")
def llm_status() -> dict:
    return check_runtime_status()


@app.post("/route-preview")
def preview_route(payload: RoutePreviewRequest) -> dict:
    return route_request(prompt=payload.prompt, base_url=payload.base_url)


@app.post("/generate")
def generate_text(payload: GenerateRequest) -> dict:
    permission = check_action_permission(payload.action_name, payload.human_approved)
    if not permission["allowed"]:
        log_audit_event(
            task_id=payload.task_id,
            event_type="llm_generate",
            outcome=permission["status"],
            details=permission["reason"],
        )
        return {
            "ok": False,
            "status": permission["status"],
            "reason": permission["reason"],
        }

    route_info = route_request(prompt=payload.prompt, base_url=payload.base_url)
    if not route_info["allowed"]:
        log_audit_event(
            task_id=payload.task_id,
            event_type="model_routing",
            outcome=route_info["status"],
            details=route_info["reason"],
        )
        return {
            "ok": False,
            **route_info,
        }

    rag_info = {"chunks_used": 0, "top_score": 0, "context_text": ""}
    final_prompt = payload.prompt
    if payload.document_text and payload.document_text.strip():
        rag_info = build_rag_context(
            document_text=payload.document_text,
            query=payload.prompt,
            top_k=2,
            max_context_chars=min(1000, route_info["max_prompt_chars"] // 2),
        )
        if rag_info["context_text"]:
            final_prompt = (
                f"Context:\n{rag_info['context_text']}\n\n"
                f"Question/Instruction:\n{payload.prompt}"
            )

    result = generate_local_response(
        prompt=final_prompt,
        model=route_info["model"],
        base_url=route_info["base_url"],
        max_chars=route_info["max_prompt_chars"],
    )

    log_audit_event(
        task_id=payload.task_id,
        event_type="llm_generate",
        outcome=result["status"],
        details=(
            f"task_type={route_info['task_type']}; model={route_info['model']}; "
            f"chunks_used={rag_info['chunks_used']}; top_score={rag_info['top_score']}; "
            f"max_chars={route_info['max_prompt_chars']}; ok={result['ok']}"
        ),
    )

    return {
        "task_type": route_info["task_type"],
        "model": route_info["model"],
        "max_prompt_chars": route_info["max_prompt_chars"],
        "routing_reason": route_info["reason"],
        "rag": {
            "chunks_used": rag_info["chunks_used"],
            "top_score": rag_info["top_score"],
        },
        **result,
    }

    result = generate_local_response(
        prompt=payload.prompt,
        model=route_info["model"],
        base_url=route_info["base_url"],
        max_chars=route_info["max_prompt_chars"],
    )

    log_audit_event(
        task_id=payload.task_id,
        event_type="llm_generate",
        outcome=result["status"],
        details=(
            f"task_type={route_info['task_type']}; model={route_info['model']}; "
            f"max_chars={route_info['max_prompt_chars']}; ok={result['ok']}"
        ),
    )

    return {
        "task_type": route_info["task_type"],
        "model": route_info["model"],
        "max_prompt_chars": route_info["max_prompt_chars"],
        "routing_reason": route_info["reason"],
        **result,
    }




class AgentRunRequest(BaseModel):
    goal: str = Field(..., min_length=1, description="Agent goal or instruction")
    filename: str = Field(default="inspection_report.pdf", min_length=1, description="Target document filename")
    human_approved: bool = Field(default=False, description="Explicit human approval flag")
    task_id: int | None = Field(default=None, description="Optional linked task ID")


@app.post("/agent/run")
def run_agent(payload: AgentRunRequest) -> dict:
    result = execute_agent_step(
        goal=payload.goal,
        filename=payload.filename,
        human_approved=payload.human_approved,
        task_id=payload.task_id,
    )

    log_audit_event(
        task_id=payload.task_id,
        event_type="agent_tool_execution",
        outcome=result["status"],
        details=f"tool={result['selected_tool']}; ok={result['ok']}; reason={result['reason']}",
    )

    return result





class DeliverableRequest(BaseModel):
    filename: str = Field(..., min_length=1, description="Target deliverable filename (.txt or .md)")
    content: str = Field(..., min_length=1, description="Deliverable body content")
    action_name: str = Field(default="generate_approval_note", min_length=1, description="Action requiring gate check")
    human_approved: bool = Field(default=False, description="Explicit human approval flag")
    task_id: int | None = Field(default=None, description="Optional linked task ID")


@app.post("/deliverable")
def create_deliverable(payload: DeliverableRequest) -> dict:
    result = write_sandbox_deliverable(
        filename=payload.filename,
        content=payload.content,
        action_name=payload.action_name,
        human_approved=payload.human_approved,
    )

    log_audit_event(
        task_id=payload.task_id,
        event_type="deliverable_export",
        outcome=result["status"],
        details=f"file={result.get('filename', payload.filename)}; ok={result['ok']}; reason={result.get('reason', 'written')}",
    )

    return result



MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB limit for low-RAM safety


@app.post("/ocr/upload")
async def upload_document_for_ocr(
    file: UploadFile = File(...),
    task_id: int | None = None,
) -> dict:
    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max allowed size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    suffix = Path(file.filename or "upload.txt").suffix.lower()
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(raw_bytes)
            tmp_path = Path(tmp_file.name)

        result = extract_document_preview(str(tmp_path))
        result["original_filename"] = file.filename or "upload.txt"
        result["size_bytes"] = len(raw_bytes)
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    log_audit_event(
        task_id=task_id,
        event_type="ocr_upload",
        outcome=result["status"],
        details=(
            f"file={file.filename}; bytes={len(raw_bytes)}; "
            f"chars={result.get('chars_returned', 0)}; ok={result['ok']}"
        ),
    )

    return result
