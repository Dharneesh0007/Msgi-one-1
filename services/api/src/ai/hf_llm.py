"""
MSGI One — Grounded Hugging Face, InferenceClient & Conversational Offline Engine
Supports:
  1. Hugging Face Serverless LLM (`huggingface_hub.InferenceClient` with Qwen/Qwen2.5-7B-Instruct)
     when `HF_TOKEN` is configured (works on WDAC-locked Windows hosts via HTTPS).
  2. Local fine-tuned Hugging Face Transformers (`./models/msgi-flan-t5` or `google/flan-t5-small`)
     when PyTorch is permitted by host OS security policy.
  3. Conversational Mini-ChatGPT / Grounded RAG Engine powered by
     `services/api/data/msgi_grounded_corpus.json` + intelligent document/code/resume analysis.
Never invents MSGI database mentors, jobs, events, or alumni records.
"""

import json
import logging
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_DEFAULT_HF_MODEL = os.getenv("HF_MODEL_NAME", "google/flan-t5-small")
_DEFAULT_HF_CHAT_MODEL = os.getenv("HF_CHAT_MODEL", "Qwen/Qwen2.5-7B-Instruct")
_LOCAL_FINETUNED_DIR = Path(__file__).resolve().parents[2] / "models" / "msgi-flan-t5"
_OFFLINE_CORPUS_PATH = Path(__file__).resolve().parents[2] / "data" / "msgi_grounded_corpus.json"

_tokenizer: Any = None
_model: Any = None
_load_attempted: bool = False
_loaded_model_id: Optional[str] = None
_corpus_cache: Optional[Dict[str, Any]] = None


def _load_corpus() -> Dict[str, Any]:
    global _corpus_cache
    if _corpus_cache is not None:
        return _corpus_cache
    try:
        if _OFFLINE_CORPUS_PATH.exists():
            _corpus_cache = json.loads(_OFFLINE_CORPUS_PATH.read_text(encoding="utf-8"))
            return _corpus_cache
    except Exception as exc:
        logger.debug("Offline corpus load skipped (%s).", type(exc).__name__)
    _corpus_cache = {"intent_examples": [], "online_qa": []}
    return _corpus_cache


def _tokenize_words(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _tfidf_similarity(query: str, doc: str) -> float:
    q_tokens = _tokenize_words(query)
    d_tokens = _tokenize_words(doc)
    if not q_tokens or not d_tokens:
        return 0.0
    q_counts = Counter(q_tokens)
    d_counts = Counter(d_tokens)
    common = set(q_counts) & set(d_counts)
    if not common:
        return 0.0
    num = sum(q_counts[w] * d_counts[w] for w in common)
    den = math.sqrt(sum(v * v for v in q_counts.values())) * math.sqrt(sum(v * v for v in d_counts.values()))
    return num / den if den > 0 else 0.0


def _call_hf_inference_api(system_prompt: str, user_prompt: str, max_tokens: int = 380) -> Optional[str]:
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN")
    if not token or not token.strip():
        return None
    try:
        from huggingface_hub import InferenceClient

        client = InferenceClient(model=_DEFAULT_HF_CHAT_MODEL, token=token.strip(), timeout=25)
        resp = client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.35,
        )
        content = (resp.choices[0].message.content or "").strip()
        return content or None
    except Exception as exc:
        logger.warning("HF InferenceClient call failed (%s).", type(exc).__name__)
        return None


def _ensure_hf_model_loaded() -> bool:
    global _tokenizer, _model, _load_attempted, _loaded_model_id
    if _model is not None and _tokenizer is not None:
        return True
    if _load_attempted:
        return False
    _load_attempted = True
    try:
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        model_id = str(_LOCAL_FINETUNED_DIR) if _LOCAL_FINETUNED_DIR.exists() else _DEFAULT_HF_MODEL
        _tokenizer = AutoTokenizer.from_pretrained(model_id)
        _model = AutoModelForSeq2SeqLM.from_pretrained(model_id)
        _model.eval()
        _loaded_model_id = model_id
        logger.info("Loaded Hugging Face model: %s", model_id)
        return True
    except Exception as exc:
        logger.warning(
            "Local PyTorch/HF model unavailable (%s); using WDAC-safe conversational RAG engine.",
            type(exc).__name__,
        )
        return False


def get_hf_status() -> Dict[str, Any]:
    corpus = _load_corpus()
    has_hf_token = bool(os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACEHUB_API_TOKEN"))
    return {
        "hf_model_configured": _DEFAULT_HF_CHAT_MODEL if has_hf_token else (
            str(_LOCAL_FINETUNED_DIR) if _LOCAL_FINETUNED_DIR.exists() else _DEFAULT_HF_MODEL
        ),
        "hf_inference_token_configured": has_hf_token,
        "hf_model_loaded": _model is not None or has_hf_token,
        "hf_loaded_model_id": _DEFAULT_HF_CHAT_MODEL if has_hf_token else _loaded_model_id,
        "fine_tuned_checkpoint_present": _LOCAL_FINETUNED_DIR.exists(),
        "offline_corpus_loaded": _OFFLINE_CORPUS_PATH.exists(),
        "offline_corpus_online_qa_count": len(corpus.get("online_qa", [])),
    }


def classify_intent_with_hf_corpus(prompt: str) -> Tuple[Optional[str], Optional[str]]:
    corpus = _load_corpus()
    examples = corpus.get("intent_examples", [])
    best_score = 0.0
    best_intent: Optional[str] = None
    best_role: Optional[str] = None
    for ex in examples:
        score = _tfidf_similarity(prompt, ex.get("text", ""))
        if score > best_score:
            best_score = score
            best_intent = ex.get("intent")
            best_role = ex.get("role")
    if best_score >= 0.25:
        return best_intent, best_role
    return None, None


def extract_agent_entities(prompt: str) -> Dict[str, Any]:
    """
    Shared entity/skill/topic/country extractor connected to all domain agents
    (career, mentorship, alumni, learning, events).
    """
    p = prompt.lower()
    known_skills = [
        "Python", "SQL", "FastAPI", "PyTorch", "Docker", "Kubernetes",
        "React", "TypeScript", "AWS", "Go", "Rust", "Java", "LangGraph",
        "TensorFlow", "Terraform", "Kafka", "IFRS", "System Design",
    ]
    extracted_skills = [s for s in known_skills if s.lower() in p]

    country = None
    for c_kw, c_name in [
        ("japan", "Japan"), ("tokyo", "Japan"),
        ("india", "India"), ("chennai", "India"), ("bengaluru", "India"),
        ("uk", "United Kingdom"), ("london", "United Kingdom"),
        ("usa", "United States"), ("san francisco", "United States"),
        ("singapore", "Singapore"), ("germany", "Germany"), ("berlin", "Germany"),
        ("canada", "Canada"), ("toronto", "Canada"),
    ]:
        if c_kw in p:
            country = c_name
            break

    topic = None
    if any(k in p for k in ["ai", "machine learning", "ml", "llm", "data"]):
        topic = "AI"
    elif any(k in p for k in ["cloud", "aws", "kubernetes", "architect", "devops"]):
        topic = "Cloud"
    elif any(k in p for k in ["product", "pm", "strategy"]):
        topic = "Product"
    elif any(k in p for k in ["security", "appsec", "zero trust"]):
        topic = "Security"

    _, corpus_role = classify_intent_with_hf_corpus(prompt)
    return {
        "skills": extracted_skills,
        "country": country,
        "topic": topic,
        "target_role": corpus_role,
    }


def apply_persona_tone(summary: str, tone: str = "professional") -> str:
    if not summary:
        return summary
    if tone == "friendly":
        if summary.startswith("Hey!"):
            return summary
        return (
            f"Hey! Here's what I put together for you:\n\n"
            f"{summary}\n\n"
            f"Let me know if you want to explore any of these further!"
        )
    return summary


def _conversational_smalltalk(prompt: str, tone: str) -> Optional[str]:
    p = prompt.lower().strip()
    if any(re.search(rf"\b{w}\b", p) for w in ["hi", "hello", "hey", "good morning", "good evening"]):
        return (
            "Hey there! I'm your MSGI One AI companion. I can help you find alumni mentors, plan your career roadmap, build an ATS resume, or scan any PDF/DOCX/TXT document you attach. What's on your mind today?"
            if tone == "friendly"
            else "Hello. I am the MSGI One AI Command Centre. I can assist with alumni discovery, career skill-gap analysis, mentor matching, resume optimization, and grounded document analysis. How may I assist you?"
        )
    if "who are you" in p or "what can you do" in p or "help me" == p:
        return (
            "I'm your MSGI One AI assistant! You can switch me between Friendly and Professional modes anytime, ask about verified alumni mentors, jobs, or courses, or attach any PDF/DOCX/TXT/CSV file and I'll scan and explain what's inside."
            if tone == "friendly"
            else "I am the MSGI One Multi-Agent Assistant. Capabilities: (1) Alumni & Mentor discovery grounded in verified records, (2) CareerBridge job & skill-gap analysis, (3) Learning Academy roadmaps, and (4) Grounded scanning of uploaded PDF, DOCX, TXT, and CSV documents."
        )
    if "how are you" in p:
        return (
            "Doing great and ready to help! Want to check out mentors, jobs, or scan a document?"
            if tone == "friendly"
            else "Operational and ready. Please share your career goal, alumni query, or upload a document for analysis."
        )
    return None


def summarize_document_contents(
    display_name: str,
    chunks: List[str],
    query: str,
    tone: str = "professional",
) -> str:
    """
    Intelligent, human-readable document scanner that detects document type
    (source code, resume/CV, policy/spec, or general text) and explains what is inside
    without dumping raw import lines.
    """
    combined = " ".join(chunks).strip()
    if not combined:
        return (
            f"Hey! I opened '{display_name}', but it looks empty or image-only without extractable text."
            if tone == "friendly"
            else f"Document Scan Report ({display_name}): No extractable text content was detected."
        )

    # 1. Try live Hugging Face InferenceClient (Qwen2.5-7B-Instruct) first if HF_TOKEN is set
    hf_sys = (
        f"You are MSGI One AI chatting in a {'warm, friendly peer' if tone == 'friendly' else 'concise, executive professional'} tone. "
        "Explain clearly what is inside the uploaded document using ONLY facts from the provided text."
    )
    hf_ans = _call_hf_inference_api(
        hf_sys,
        f"Document: {display_name}\nUser Question: {query}\n\nDocument Excerpt:\n{combined[:3000]}",
    )
    if hf_ans:
        return hf_ans

    words = combined.split()
    is_python_code = (
        "def " in combined
        or "async def " in combined
        or ("class " in combined and ":" in combined)
        or ("import " in combined and "(" in combined)
        or "SELECT " in combined
    )
    is_js_code = "export " in combined and ("function " in combined or "const " in combined)

    if is_python_code or is_js_code:
        lang = "Python" if is_python_code else "JavaScript/TypeScript"
        funcs = sorted(set(re.findall(r"(?:def|async def|function)\s+([A-Za-z_][A-Za-z0-9_]*)", combined)))[:8]
        classes = sorted(set(re.findall(r"class\s+([A-Za-z_][A-Za-z0-9_]*)", combined)))[:6]
        imports = sorted(set(re.findall(r"(?:^|\s)(?:import|from)\s+([A-Za-z0-9_.]+)", combined)))[:8]

        # Extract meaningful prose sentences (excluding raw import lines)
        prose_hits = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", combined)
            if len(s.strip()) > 25 and "import " not in s and "from " not in s[:25]
        ][:3]

        details = [f"Detected {lang} technical document/script ({len(words)} words across {len(chunks)} section(s))."]
        if classes:
            details.append(f"Classes/Models defined: {', '.join(classes)}.")
        if funcs:
            details.append(f"Key functions/workflows: {', '.join(funcs)}.")
        if imports:
            details.append(f"Libraries/Modules referenced: {', '.join(imports)}.")
        if prose_hits:
            details.append("Core Notes & Logic:\n" + "\n".join(f"• {p[:220]}" for p in prose_hits))

        body = "\n".join(details)
        if tone == "friendly":
            return f"Hey! I scanned **{display_name}** for you — it's a {lang} script/technical spec! Here's what's inside:\n\n{body}\n\nAsk me about any specific function or section!"
        return f"Document Scan Report — {display_name} ({lang} Technical Artifact)\n\n{body}"

    # Prose / Resume / Report scanning
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", combined) if len(s.strip()) > 18]
    q_terms = set(_tokenize_words(query))
    ranked = sorted(sentences, key=lambda s: sum(1 for t in q_terms if t in s.lower()), reverse=True)
    highlights = ranked[:3] if ranked else sentences[:3]
    if not highlights:
        highlights = [combined[:320]]

    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", combined)))[:3]
    years = sorted(set(re.findall(r"\b(?:19|20)\d{2}\b", combined)))[:5]
    meta_parts = [f"{len(words)} words scanned", f"{len(chunks)} section(s)"]
    if emails:
        meta_parts.append(f"Contacts: {', '.join(emails)}")
    if years:
        meta_parts.append(f"Years mentioned: {', '.join(years)}")
    meta_line = " | ".join(meta_parts)
    bullet_block = "\n".join(f"• {h[:260]}" for h in highlights)

    if tone == "friendly":
        return (
            f"Hey! I just scanned **{display_name}** for you ({meta_line}). Here's what's inside:\n\n"
            f"{bullet_block}\n\n"
            f"Want me to pull out anything specific from it?"
        )
    return (
        f"Document Scan Summary — {display_name}\n"
        f"Metadata: {meta_line}\n\n"
        f"Key Findings:\n{bullet_block}"
    )


def synthesize_grounded_hf_response(
    prompt: str,
    verified_evidence: List[Dict[str, Any]],
    deterministic_summary: str,
    tone: str = "professional",
) -> str:
    # 0. Handle natural conversational greetings / capability questions immediately
    smalltalk = _conversational_smalltalk(prompt, tone)
    if smalltalk:
        return smalltalk

    evidence_lines: List[str] = []
    for idx, item in enumerate(verified_evidence[:8], start=1):
        source = item.get("source") or item.get("type") or "record"
        title = item.get("title") or item.get("full_name") or item.get("course_title") or ""
        detail = item.get("snippet") or item.get("company") or item.get("provider") or ""
        line = f"[{idx}] ({source}) {title}".strip()
        if detail:
            line += f" - {detail}"
        evidence_lines.append(line)

    context_block = "\n".join(evidence_lines) if evidence_lines else deterministic_summary

    # 1. Try Hugging Face InferenceClient (Qwen2.5-7B-Instruct) when HF_TOKEN is configured
    hf_sys = (
        f"You are MSGI One AI chatting in a {'warm, friendly peer' if tone == 'friendly' else 'concise, executive professional'} tone. "
        "Answer the user using ONLY the verified MSGI facts provided. Never invent names, jobs, or events."
    )
    hf_ans = _call_hf_inference_api(
        hf_sys,
        f"User Question: {prompt}\n\nVerified MSGI Facts:\n{context_block}",
    )
    if hf_ans:
        return hf_ans

    # 2. Local Transformers + PyTorch path (when host OS permits torch DLLs)
    if _ensure_hf_model_loaded() and _tokenizer is not None and _model is not None:
        try:
            import torch

            rag_prompt = (
                "You are the MSGI One institutional assistant. "
                "Answer the user question concisely using ONLY the verified facts below. "
                "Do not invent any names, jobs, or events.\n\n"
                f"User Question: {prompt}\n\n"
                f"Verified Facts:\n{context_block}\n\n"
                "Answer:"
            )
            inputs = _tokenizer(rag_prompt, return_tensors="pt", truncation=True, max_length=512)
            with torch.no_grad():
                outputs = _model.generate(
                    **inputs,
                    max_new_tokens=140,
                    do_sample=False,
                    num_beams=2,
                    early_stopping=True,
                )
            generated = _tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
            if generated and len(generated) >= 12:
                return apply_persona_tone(f"{generated}\n\nVerified MSGI Matches:\n{deterministic_summary}", tone)
        except Exception as exc:
            logger.warning("Local HF generation failed (%s).", type(exc).__name__)

    # 3. Grounded RAG over verified MSGI records
    if verified_evidence:
        return apply_persona_tone(deterministic_summary, tone)

    # 4. General Q&A from downloaded online Dolly-15k corpus
    corpus = _load_corpus()
    best_qa_score = 0.0
    best_qa_answer = None
    for qa in corpus.get("online_qa", []):
        score = _tfidf_similarity(prompt, qa.get("question", ""))
        if score > best_qa_score:
            best_qa_score = score
            best_qa_answer = qa.get("answer")
    if best_qa_score >= 0.35 and best_qa_answer:
        return apply_persona_tone(best_qa_answer, tone)

    return apply_persona_tone(deterministic_summary, tone)
