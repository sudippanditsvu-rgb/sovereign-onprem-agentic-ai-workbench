def classify_task(prompt: str) -> dict:

    cleaned = prompt.strip().lower()


    if not cleaned:
        return {"task_type": "unknown", "reason": "Empty prompt"}

    coding_keywords = ["python", "code", "script", "function", "bug", "sql", "api"]
    for word in coding_keywords:
        if word in cleaned:
            return {"task_type": "coding",
                     "reason": f"Matched coding keyword: {word}"
            }

    summary_keywords = ["summarize", "summary", "sop", "report","extract"]
    for word in summary_keywords:
        if word in cleaned:
            return {"task_type": "document_analysis",
                     "reason": f"Matched document keyword: {word}"
            }

    return {
        "task_type": "general",
        "reason": "No specialized keyword matched; using general workflow"
    }

if __name__ == "__main__":
    print(classify_task("Write a python function to clean duplicate rows"))
    print(classify_task("Summarize this inspection report and SOP"))
    print(classify_task("what can this workbench do?"))  # Should return document_analysis