from pathlib import Path

from file_validator import validate_upload

SUPPORTED_DOC_EXTENSIONS = [".txt", ".md", ".csv", ".json", ".pdf", ".png", ".jpg", ".jpeg"]
TEXT_READABLE_EXTENSIONS = {".txt", ".md", ".csv", ".json"}
MAX_EXTRACTED_CHARS = 4000


def extract_document_preview(file_path_str: str) -> dict:
    validation = validate_upload(file_path_str, SUPPORTED_DOC_EXTENSIONS)
    if not validation["ok"]:
        return {
            "ok": False,
            "status": "rejected_file",
            "reason": validation["reason"],
            "extracted_text": "",
        }

    path_obj = Path(file_path_str.strip())
    ext = path_obj.suffix.lower()

    if ext in TEXT_READABLE_EXTENSIONS:
        if path_obj.exists() and path_obj.is_file():
            raw_text = path_obj.read_text(encoding="utf-8", errors="replace")
            bounded_text = raw_text[:MAX_EXTRACTED_CHARS]
            return {
                "ok": True,
                "status": "extracted_text",
                "filename": path_obj.name,
                "extension": ext,
                "chars_returned": len(bounded_text),
                "extracted_text": bounded_text,
            }
        return {
            "ok": True,
            "status": "text_path_not_on_disk",
            "filename": path_obj.name,
            "extension": ext,
            "chars_returned": 0,
            "extracted_text": "",
            "note": "Valid text extension; supply raw text directly to RAG if file is not on disk.",
        }

    return {
        "ok": True,
        "status": "multimodal_stub_ready",
        "filename": path_obj.name,
        "extension": ext,
        "chars_returned": 0,
        "extracted_text": "",
        "note": "Low-RAM mode: heavy OCR engine not loaded locally; attach private/on-prem OCR worker when needed.",
    }

def _read_clean_text(path_obj: Path) -> str:
    raw_bytes = path_obj.read_bytes()
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw_bytes[:200]:
        text = raw_bytes.decode("utf-16", errors="replace")
    else:
        text = raw_bytes.decode("utf-8-sig", errors="replace")
    return text.replace("\x00", "")


if __name__ == "__main__":
    print(extract_document_preview("boiler_sop_check.pdf"))
    print(extract_document_preview("README.md"))