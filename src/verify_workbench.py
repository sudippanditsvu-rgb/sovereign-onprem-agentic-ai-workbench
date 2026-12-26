from pathlib import Path
import tempfile

from agent_tools import execute_agent_step
from deliverable_sandbox import write_sandbox_deliverable
from local_rag import retrieve_relevant_chunks
from model_router import route_request
from ocr_extractor import extract_document_preview


def run_offline_checks() -> dict:
    results = {}

    # 1. Model Router: local allowed vs external blocked
    local_route = route_request("Summarize boiler safety inspection report")
    external_route = route_request(
        "Summarize boiler safety inspection report",
        base_url="https://api.openai.com",
    )
    results["router_local_allowed"] = local_route["allowed"] is True
    results["router_external_blocked"] = external_route["status"] == "blocked_external_endpoint"

    # 2. Local RAG: chunking & keyword retrieval
    sample_doc = (
        "Boiler SOP: verify pressure gauge before startup. "
        "If pressure exceeds limit, open relief valve immediately. "
        "Shift log records bearing temperature and vibration."
    )
    hits = retrieve_relevant_chunks(sample_doc, "What if pressure exceeds limit?", top_k=1)
    results["rag_hit_found"] = len(hits) == 1 and hits[0]["score"] >= 1

    # 3. Agentic Tool + Human Approval Gate
    blocked_agent = execute_agent_step("Generate approval note", human_approved=False)
    approved_agent = execute_agent_step("Generate approval note", human_approved=True)
    results["agent_blocks_unapproved"] = blocked_agent["status"] == "pending_approval"
    results["agent_allows_approved"] = approved_agent["ok"] is True

    # 4. OCR / Document Preview (multimodal stub + UTF-8 text)
    pdf_preview = extract_document_preview("boiler_sop_check.pdf")
    with tempfile.TemporaryDirectory() as tmp_dir:
        sample_md = Path(tmp_dir) / "sop.md"
        sample_md.write_text("# SOP\nCheck valves daily.", encoding="utf-8")
        md_preview = extract_document_preview(str(sample_md))

        # 5. Sandbox Deliverable (path traversal sanitized + inside temp sandbox)
        sandbox_root = Path(tmp_dir) / "sandbox_outputs"
        blocked_write = write_sandbox_deliverable(
            "note.txt",
            "Draft",
            human_approved=False,
            sandbox_root=sandbox_root,
        )
        safe_write = write_sandbox_deliverable(
            "../../final_note.md",
            "Approved inspection summary.",
            human_approved=True,
            sandbox_root=sandbox_root,
        )

    results["ocr_pdf_stub_ok"] = pdf_preview["status"] == "multimodal_stub_ready"
    results["ocr_md_clean_ok"] = md_preview["extracted_text"] == "# SOP\nCheck valves daily."
    results["sandbox_blocks_unapproved"] = blocked_write["ok"] is False
    results["sandbox_writes_inside_root"] = (
        safe_write["ok"] is True and safe_write["filename"] == "final_note.md"
    )

    results["all_passed"] = all(results.values())
    return results


if __name__ == "__main__":
    summary = run_offline_checks()
    for check_name, passed in summary.items():
        print(f"{check_name}: {passed}")