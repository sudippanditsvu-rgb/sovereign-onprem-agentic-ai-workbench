flowchart TB
    subgraph Users["Users & Actors"]
        E["Safety Engineer<br/>(Submit / Query)"]
        S["Shift Supervisor<br/>(Approve Gate)"]
        A["AI Admin<br/>(Runtime & Config)"]
        AU["Auditor<br/>(Read Logs)"]
    end

    UI["Static Workbench UI (/ui)<br/>index.html + styles.css + app.js"]
    API["FastAPI Backend (src/api.py)"]

    subgraph Core["Core Modules (Local / Offline)"]
        G["Sovereignty Guard<br/>(Blocks External Cloud APIs)"]
        R["Model Router<br/>(model_router.py)"]
        RAG["Local RAG & OCR<br/>(local_rag.py + ocr_extractor.py)"]
        LLM["Local LLM (Ollama)<br/>qwen2.5:1.5b (127.0.0.1:11434)"]
        AG["Agent Tool Runner<br/>(agent_tools.py + approval_gate.py)"]
        SB["Secure Sandbox<br/>data/sandbox_outputs/"]
    end

    DB[("SQLite Audit DB<br/>data/workbench.db<br/>(tasks & audit_logs)")]
    CLOUD["External Cloud APIs<br/>(BLOCKED)"]

    E --> UI
    S --> UI
    A --> API
    AU --> API
    UI <--> API

    API --> G
    G -- "Blocked" --> CLOUD
    G -- "Local Only" --> R
    R --> RAG
    RAG --> LLM
    API --> AG
    AG -- "Human Approved" --> SB

    LLM --> DB
    AG --> DB
    SB --> DB
