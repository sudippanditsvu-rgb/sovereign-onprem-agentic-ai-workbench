import os

from llm_client import DEFAULT_BASE_URL, DEFAULT_MODEL, is_local_or_private_host
from task_router_logic import classify_task


def route_request(prompt: str, base_url: str = DEFAULT_BASE_URL) -> dict:
    task_info = classify_task(prompt)
    task_type = task_info["task_type"]

    if not is_local_or_private_host(base_url):
        return {
            "allowed": False,
            "status": "blocked_external_endpoint",
            "task_type": task_type,
            "model": None,
            "max_prompt_chars": 0,
            "reason": f"Sovereignty block: untrusted endpoint '{base_url}'",
        }

    if task_type == "coding":
        model = os.getenv("WORKBENCH_CODING_MODEL", DEFAULT_MODEL)
        max_chars = 1800
        reason = "Routed coding task to low-RAM quantized profile with code-focused budget"
    elif task_type == "document_analysis":
        model = os.getenv("WORKBENCH_DOC_MODEL", DEFAULT_MODEL)
        max_chars = 2000
        reason = "Routed document analysis task to local quantized profile for chunked/bounded input"
    else:
        model = os.getenv("WORKBENCH_GENERAL_MODEL", DEFAULT_MODEL)
        max_chars = 1500
        reason = "Routed general task to lightweight default quantized profile"

    return {
        "allowed": True,
        "status": "routed",
        "task_type": task_type,
        "model": model,
        "base_url": base_url,
        "max_prompt_chars": max_chars,
        "reason": reason,
    }


if __name__ == "__main__":
    print(route_request("Write a Python function to parse CSV rows"))
    print(route_request("Summarize this safety inspection report"))