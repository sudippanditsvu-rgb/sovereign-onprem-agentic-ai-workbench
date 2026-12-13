from datetime import datetime, timezone
from pathlib import Path
import re

from approval_gate import check_action_permission

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SANDBOX_DIR = PROJECT_ROOT / "data" / "sandbox_outputs"
ALLOWED_DELIVERABLE_EXTS = {".txt", ".md"}
MAX_CONTENT_CHARS = 8000


def _sanitize_filename(filename: str) -> str:
    base_name = Path(filename.strip()).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name)
    if not cleaned:
        cleaned = "deliverable.txt"
    path_obj = Path(cleaned)
    ext = path_obj.suffix.lower()
    if ext not in ALLOWED_DELIVERABLE_EXTS:
        cleaned = f"{path_obj.stem or 'deliverable'}.txt"
    return cleaned


def is_inside_sandbox(target_path: Path, sandbox_root: Path = SANDBOX_DIR) -> bool:
    resolved_root = sandbox_root.resolve()
    resolved_target = target_path.resolve()
    return resolved_root == resolved_target or resolved_root in resolved_target.parents


def write_sandbox_deliverable(
    filename: str,
    content: str,
    action_name: str = "generate_approval_note",
    human_approved: bool = False,
    sandbox_root: Path = SANDBOX_DIR,
) -> dict:
    permission = check_action_permission(action_name, human_approved=human_approved)
    if not permission["allowed"]:
        return {
            "ok": False,
            "status": permission["status"],
            "reason": permission["reason"],
            "path": None,
        }

    if not content or not content.strip():
        return {
            "ok": False,
            "status": "empty_content",
            "reason": "Deliverable content cannot be empty",
            "path": None,
        }

    safe_name = _sanitize_filename(filename)
    sandbox_root.mkdir(parents=True, exist_ok=True)
    target_path = sandbox_root / safe_name

    if not is_inside_sandbox(target_path, sandbox_root):
        return {
            "ok": False,
            "status": "blocked_sandbox_escape",
            "reason": "Target path escapes the allowed sandbox directory",
            "path": None,
        }

    bounded_content = content.strip()[:MAX_CONTENT_CHARS]
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    header = f"# Sovereign Workbench Deliverable\nGenerated: {timestamp}\nFile: {safe_name}\n\n"

    target_path.write_text(header + bounded_content + "\n", encoding="utf-8")

    return {
        "ok": True,
        "status": "written",
        "filename": safe_name,
        "path": str(target_path),
        "bytes_written": target_path.stat().st_size,
    }


if __name__ == "__main__":
    print("Unapproved test:", write_sandbox_deliverable("note.txt", "Draft content", human_approved=False))
    print("Approved test:", write_sandbox_deliverable("../../evil.md", "Approved boiler check note", human_approved=True))