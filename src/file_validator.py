from pathlib import Path

def validate_upload(filename: str, allowed_extensions: list[str]) -> dict:
    if not filename or not filename.strip():
        return{"ok": False, "reason": "Empty filename"}

    ext = Path(filename.strip()).suffix.lower()

    normalized_allowed =[e.lower() for e in allowed_extensions]
    if ext in normalized_allowed:
        return {"ok": True, "reason": "Allowed file type"}
    return {"ok": False, "reason": f"Unsupported file type: {ext or 'none'}"}

if __name__ == "__main__":
    allowed = [".pdf", ".jpg", ".png"]
    print(validate_upload("inspection.PDF", allowed))  # Should return ok: True
    print(validate_upload("malware.exe", allowed))  # Should return ok: False
    print(validate_upload("", allowed))  # Should return ok: False