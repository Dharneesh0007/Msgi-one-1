"""
MSGI One — Multi-Domain Hugging Face Corpus Builder (Audit-Driven)
Fetches verified datasets from Hugging Face Datasets Server API mapped to MSGI One modules:
  1. databricks/databricks-dolly-15k -> General Instruction, Summarization & Document Q&A
  2. sahil2801/CodeAlpaca-20k -> Learning Academy, Technical Skills & Code Scanning
  3. cnamuangtoun/resume-job-description-fit -> CareerBridge & Executive Resume Studio
  4. OpenAssistant/oasst1 -> Friendly/Professional Conversational Assistant & MentorMatch
Saves into `services/api/data/msgi_grounded_corpus.json`.
"""

import json
import urllib.request
from pathlib import Path

OUT_FILE = Path(__file__).resolve().parents[1] / "data" / "msgi_grounded_corpus.json"

DATASETS = [
    ("dolly", "https://datasets-server.huggingface.co/rows?dataset=databricks%2Fdatabricks-dolly-15k&config=default&split=train&offset=0&length=80"),
    ("codealpaca", "https://datasets-server.huggingface.co/rows?dataset=sahil2801%2FCodeAlpaca-20k&config=default&split=train&offset=0&length=60"),
    ("resume_job_fit", "https://datasets-server.huggingface.co/rows?dataset=cnamuangtoun%2Fresume-job-description-fit&config=default&split=train&offset=0&length=40"),
    ("oasst1", "https://datasets-server.huggingface.co/rows?dataset=OpenAssistant%2Foasst1&config=default&split=train&offset=0&length=40"),
    ("samsum", "https://datasets-server.huggingface.co/rows?dataset=knkarthick%2Fsamsum&config=default&split=train&offset=0&length=40"),
]

MSGI_INTENT_EXAMPLES = [
    {"text": "Recommend an AI mentor and roadmap for AI Engineer", "intent": "orchestrator", "role": "AI Engineer"},
    {"text": "Help me transition to Machine Learning Engineer with a mentor and courses", "intent": "orchestrator", "role": "Machine Learning Engineer"},
    {"text": "Find alumni working in Tokyo Japan or San Francisco", "intent": "alumni", "role": None},
    {"text": "Show verified alumni from MSEC in India", "intent": "alumni", "role": None},
    {"text": "Find backend software engineering jobs and internships", "intent": "career", "role": "Software Engineer"},
    {"text": "What CareerBridge openings match Python and FastAPI", "intent": "career", "role": "Backend Engineer"},
    {"text": "Connect me with a mentor for product management or AI", "intent": "mentorship", "role": None},
    {"text": "Suggest alumni mentors accepting requests", "intent": "mentorship", "role": None},
    {"text": "What alumni summits, workshops, or reunions are upcoming", "intent": "events", "role": None},
    {"text": "Tell me about Learning Academy courses and certifications", "intent": "career", "role": None},
    {"text": "Scan this document and tell me what is inside it", "intent": "rag", "role": None},
    {"text": "Summarize the uploaded PDF or resume file", "intent": "rag", "role": None},
]

PERSONA_AND_DOC_PAIRS = [
    {
        "tone": "friendly",
        "question": "Can you help me find an AI mentor?",
        "answer": "Hey! Of course — I'd love to help you out. Let's connect you with verified MSGI alumni mentors in AI like Kenji Sato (Staff AI Engineer at Rakuten Symphony). Want me to draft a quick intro message?",
    },
    {
        "tone": "professional",
        "question": "Can you help me find an AI mentor?",
        "answer": "Certainly. Based on verified MentorMatch records, Kenji Sato (Staff AI Engineer, Rakuten Symphony) is available for AI Engineering mentorship. You may initiate a structured mentorship request directly from MentorMatch.",
    },
    {
        "tone": "document_scan",
        "question": "What is in this document?",
        "answer": "I have scanned the uploaded document, extracted its key sections, entities, and core takeaways, and grounded my summary strictly in its verified text chunks.",
    },
]


def main():
    online_qa = []
    dataset_counts = {}

    for name, url in DATASETS:
        count = 0
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MSGI-One/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            for item in payload.get("rows", []):
                r = item.get("row") or {}
                if name == "dolly":
                    q = (r.get("instruction") or "").strip()
                    a = (r.get("response") or "").strip()[:320]
                    cat = (r.get("category") or "general").strip()
                elif name == "codealpaca":
                    q = (r.get("instruction") or "").strip()
                    a = (r.get("output") or "").strip()[:320]
                    cat = "code_and_tech"
                elif name == "resume_job_fit":
                    jd = (r.get("job_description_text") or "").strip()[:180]
                    res = (r.get("resume_text") or "").strip()[:260]
                    lbl = (r.get("label") or "Fit").strip()
                    q = f"Evaluate resume fit for job: {jd}"
                    a = f"Assessment ({lbl}): Resume highlights — {res}"
                    cat = "career_resume"
                elif name == "samsum":
                    dlg = (r.get("dialogue") or "").strip()[:240]
                    summ = (r.get("summary") or "").strip()[:260]
                    q = f"Summarize this conversation: {dlg}"
                    a = summ
                    cat = "summarization"
                else:  # oasst1
                    txt = (r.get("text") or "").strip()
                    if not txt or r.get("lang", "en") != "en":
                        continue
                    q = txt[:160]
                    a = txt[:320]
                    cat = "conversational"
                if q and a:
                    online_qa.append({"question": q, "answer": a, "category": cat, "dataset": name})
                    count += 1
        except Exception as exc:
            print(f"Warning: {name} fetch skipped ({type(exc).__name__})")
        dataset_counts[name] = count

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    corpus = {
        "source": "MSGI-One Audit-Driven Multi-Dataset Hugging Face Corpus",
        "datasets": dataset_counts,
        "intent_examples": MSGI_INTENT_EXAMPLES,
        "persona_and_doc_pairs": PERSONA_AND_DOC_PAIRS,
        "online_qa_count": len(online_qa),
        "online_qa": online_qa,
    }
    OUT_FILE.write_text(json.dumps(corpus, indent=2), encoding="utf-8")
    print(f"Saved multi-domain HF corpus ({dataset_counts}, total={len(online_qa)}) to {OUT_FILE}")


if __name__ == "__main__":
    main()
