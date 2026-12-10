import json
import os
from urllib import error, request

DEFAULT_BASE_URL = os.getenv("WORKBENCH_LLM_BASE_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.getenv("WORKBENCH_LLM_MODEL", "qwen2.5:1.5b")
MAX_PROMPT_CHARS = 2000  # 8 GB RAM safety guard against huge single prompts




def is_local_or_private_host(url: str) -> bool:
    cleaned = url.strip().lower()
    allowed_prefixes = (
        "http://127.0.0.1",
        "https://127.0.0.1",
        "http://localhost",
        "https://localhost",
    )
    return cleaned.startswith(allowed_prefixes)


def generate_local_response(
    prompt: str,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_BASE_URL,
    max_chars: int = MAX_PROMPT_CHARS,
) -> dict:
    if not is_local_or_private_host(base_url):
        return {
            "ok": False,
            "status": "blocked_external_endpoint",
            "reason": f"Sovereignty block: untrusted endpoint '{base_url}'",
        }

    safe_prompt = prompt.strip()[:max_chars]
    payload = {
        "model": model,
        "prompt": safe_prompt,
        "stream": False,
    }

    req = request.Request(
        url=f"{base_url.rstrip('/')}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return {
                "ok": True,
                "status": "completed",
                "model": model,
                "response": body.get("response", ""),
            }
    except error.URLError as exc:
        return {
            "ok": False,
            "status": "runtime_unavailable",
            "model": model,
            "reason": f"Local LLM runtime not reachable at {base_url}: {exc.reason}",
        }

def select_model_for_task(task_type: str) -> str:
    # Low-RAM (8 GB) friendly small quantized model defaults via env override
    if task_type == "coding":
        return os.getenv("WORKBENCH_CODING_MODEL", DEFAULT_MODEL)
    if task_type == "document_analysis":
        return os.getenv("WORKBENCH_DOC_MODEL", DEFAULT_MODEL)
    return DEFAULT_MODEL


def check_runtime_status(base_url: str = DEFAULT_BASE_URL) -> dict:
    if not is_local_or_private_host(base_url):
        return {
            "reachable": False,
            "status": "blocked_external_endpoint",
            "reason": f"Sovereignty block: untrusted endpoint '{base_url}'",
        }

    req = request.Request(
        url=f"{base_url.rstrip('/')}/api/tags",
        method="GET",
    )
    try:
        with request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            return {
                "reachable": True,
                "status": "online",
                "base_url": base_url,
                "installed_models": models,
            }
    except error.URLError as exc:
        return {
            "reachable": False,
            "status": "offline",
            "base_url": base_url,
            "reason": f"Local runtime not reachable: {exc.reason}",
        }


if __name__ == "__main__":
    print(generate_local_response("Give a 2-line safety summary for boiler check."))