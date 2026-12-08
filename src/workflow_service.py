from approval_gate import check_action_permission
from database import init_db
from file_validator import validate_upload
from repository import create_task, list_audit_logs, list_tasks, log_audit_event
from task_router_logic import classify_task


def process_preflight_request(
    filename: str,
    prompt: str,
    action_name: str,
    human_approved: bool,
) -> dict:
    # Step 1: Ensure database & tables exist
    init_db()

    # Step 2: File validation check
    allowed_exts = [".pdf", ".png", ".jpg"]
    file_check = validate_upload(filename, allowed_exts)
    if not file_check["ok"]:
        # Rejected file ka audit log bina task_id (None) ke save karo
        log_audit_event(
            task_id=None,
            event_type="file_validation",
            outcome="rejected",
            details=file_check["reason"],
        )
        return {
            "proceed": False,
            "stage": "file_validation",
            "details": file_check,
        }

    # Step 3: Task classify karo
    task_info = classify_task(prompt)

    # Step 4: Human approval gate check karo
    permission_info = check_action_permission(action_name, human_approved)
    final_status = "ready_for_execution" if permission_info["allowed"] else permission_info["status"]

    # Step 5: Task ko database mein save karo aur task_id lo
    task_id = create_task(
        filename=filename.strip(),
        prompt=prompt.strip(),
        task_type=task_info["task_type"],
        status=final_status,
    )

    # Step 6: Har step ka audit trail save karo
    log_audit_event(
        task_id=task_id,
        event_type="file_validation",
        outcome="allowed",
        details=file_check["reason"],
    )
    log_audit_event(
        task_id=task_id,
        event_type="task_classification",
        outcome=task_info["task_type"],
        details=task_info["reason"],
    )
    log_audit_event(
        task_id=task_id,
        event_type="approval_gate",
        outcome=permission_info["status"],
        details=permission_info["reason"],
    )

    return {
        "proceed": permission_info["allowed"],
        "task_id": task_id,
        "status": final_status,
        "task": task_info,
        "permission": permission_info,
    }


if __name__ == "__main__":
    res1 = process_preflight_request(
        filename="compressor_report.pdf",
        prompt="Summarize this inspection report against SOP",
        action_name="generate_approval_note",
        human_approved=False,
    )
    print("Run 1:", res1)
    print("Audit Trail for Run 1:", list_audit_logs(res1["task_id"]))
    print("Total Tasks in DB:", len(list_tasks()))