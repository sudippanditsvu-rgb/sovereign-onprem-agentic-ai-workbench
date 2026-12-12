from approval_gate import check_action_permission
from file_validator import validate_upload
from repository import list_audit_logs, list_tasks

DEFAULT_ALLOWED_EXTENSIONS = [".pdf", ".jpg", ".png", ".txt", ".csv"]


def tool_inspect_file(filename: str) -> dict:
    return validate_upload(filename, DEFAULT_ALLOWED_EXTENSIONS)


def tool_system_snapshot(task_id: int | None = None) -> dict:
    tasks = list_tasks()
    logs = list_audit_logs(task_id=task_id)
    return {
        "total_tasks": len(tasks),
        "matching_audit_logs": len(logs),
        "latest_task": tasks[0] if tasks else None,
        "latest_log": logs[0] if logs else None,
    }


def tool_generate_approval_note(filename: str, summary: str) -> dict:
    return {
        "document_type": "industrial_approval_note",
        "target_file": filename,
        "draft_note": f"APPROVAL REQUEST: Verified '{filename}'. Summary: {summary.strip()}",
    }


ALLOWED_TOOLS = {
    "read_sop": {
        "description": "Inspect file safety and metadata before reading SOP/document",
        "requires_approval": False,
    },
    "system_snapshot": {
        "description": "Read current SQLite task and audit log counts",
        "requires_approval": False,
    },
    "generate_approval_note": {
        "description": "Draft a formal approval note for industrial review",
        "requires_approval": True,
    },
}


def select_agent_tool(goal: str) -> str:
    text = goal.lower()
    if "approval" in text or "note" in text or "approve" in text:
        return "generate_approval_note"
    if "audit" in text or "status" in text or "history" in text or "snapshot" in text:
        return "system_snapshot"
    return "read_sop"


def execute_agent_step(
    goal: str,
    filename: str = "inspection_report.pdf",
    human_approved: bool = False,
    task_id: int | None = None,
) -> dict:
    chosen_tool = select_agent_tool(goal)
    permission = check_action_permission(chosen_tool, human_approved=human_approved)

    if not permission["allowed"]:
        return {
            "ok": False,
            "status": permission["status"],
            "selected_tool": chosen_tool,
            "reason": permission["reason"],
            "output": None,
        }

    if chosen_tool == "read_sop":
        tool_output = tool_inspect_file(filename)
    elif chosen_tool == "system_snapshot":
        tool_output = tool_system_snapshot(task_id=task_id)
    elif chosen_tool == "generate_approval_note":
        tool_output = tool_generate_approval_note(filename=filename, summary=goal)
    else:
        return {
            "ok": False,
            "status": "blocked_unknown_tool",
            "selected_tool": chosen_tool,
            "reason": "Tool is not in ALLOWED_TOOLS",
            "output": None,
        }

    return {
        "ok": True,
        "status": "executed",
        "selected_tool": chosen_tool,
        "reason": permission["reason"],
        "output": tool_output,
    }


if __name__ == "__main__":
    print("Test 1 (Read-only snapshot):", execute_agent_step("Show audit status snapshot"))
    print("Test 2 (Unapproved note):", execute_agent_step("Generate approval note", human_approved=False))
    print("Test 3 (Approved note):", execute_agent_step("Generate approval note", human_approved=True))