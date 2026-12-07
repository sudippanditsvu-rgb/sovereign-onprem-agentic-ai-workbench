from file_validator import validate_upload
from task_router_logic import classify_task
from approval_gate import check_action_permission


def run_preflight_check(
    filename: str,
    prompt: str,
    action_name: str,
    human_approved: bool,
) -> dict:
    # Step 1: File validation check
    allowed_exts = [".pdf", ".png", ".jpg"]
    file_check = validate_upload(filename, allowed_exts)
    if not file_check["ok"]:
        return {
            "stage": "file_validation",
            "proceed": False,
            "details": file_check,
        }

    # Step 2: Task classification
    task_info = classify_task(prompt)

    # Step 3: Human approval gate check
    permission_info = check_action_permission(action_name, human_approved)
    if not permission_info["allowed"]:
        return {
            "stage": "approval_gate",
            "proceed": False,
            "task": task_info,
            "details": permission_info,
        }

    # Sab checks pass hone par final summary return karo
    return {
        "stage": "ready_for_execution",
        "proceed": True,
        "file": file_check,
        "task": task_info,
        "permission": permission_info,
    }


if __name__ == "__main__":
    print(
        run_preflight_check(
            filename="boiler_inspection.pdf",
            prompt="Summarize this inspection report against safety SOP",
            action_name="generate_approval_note",
            human_approved=False,
        )
    )
    print(
        run_preflight_check(
            filename="boiler_inspection.pdf",
            prompt="Summarize this inspection report against safety SOP",
            action_name="generate_approval_note",
            human_approved=True,
        )
    )