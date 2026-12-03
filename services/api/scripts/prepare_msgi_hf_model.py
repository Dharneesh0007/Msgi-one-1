"""
MSGI One — Online Dataset + Institutional Fine-Tuning Pipeline for Flan-T5
Fetches an online instruction dataset directly from Hugging Face Datasets Server
API (databricks/databricks-dolly-15k), merges it with MSGI One multi-agent
domain pairs, and fine-tunes `google/flan-t5-small` via PyTorch into
`services/api/models/msgi-flan-t5` (zero pandas/C-extension dependency).
"""

import json
import random
import urllib.request
from pathlib import Path
from typing import Dict, List

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

BASE_MODEL = "google/flan-t5-small"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "models" / "msgi-flan-t5"
HF_DATASETS_API = (
    "https://datasets-server.huggingface.co/rows"
    "?dataset=databricks%2Fdatabricks-dolly-15k&config=default&split=train&offset=0&length=80"
)

MSGI_DOMAIN_PAIRS: List[Dict[str, str]] = [
    {
        "input": "Answer the user question concisely using ONLY the verified facts below.\nUser Question: Recommend an AI mentor and roadmap for AI Engineer\nVerified Facts:\n[1] (mentors) Kenji Sato - Staff AI Engineer at Rakuten Symphony (Tokyo, Japan)\n[2] (learning) Applied LLM Engineering - MSGI Learning Academy (6 weeks)",
        "target": "For your AI Engineer goal, you can connect with Kenji Sato (Staff AI Engineer at Rakuten Symphony, Tokyo) on MentorMatch and begin the Applied LLM Engineering track on MSGI Learning Academy (6 weeks).",
    },
    {
        "input": "Answer the user question concisely using ONLY the verified facts below.\nUser Question: Find backend or cloud jobs matching Python\nVerified Facts:\n[1] (career) Backend Platform Engineer - Zoho Corp (Chennai)\n[2] (career) Cloud Solutions Architect - Grab (Singapore)",
        "target": "Verified CareerBridge opportunities matching your skills include Backend Platform Engineer at Zoho Corp (Chennai) and Cloud Solutions Architect at Grab (Singapore).",
    },
    {
        "input": "Answer the user question concisely using ONLY the verified facts below.\nUser Question: Are there upcoming alumni events?\nVerified Facts:\n[1] (events) MSGI Annual Global Alumni Summit & Tech Gala - Chennai & Hybrid",
        "target": "Upcoming institutional event: MSGI Annual Global Alumni Summit & Tech Gala (Chennai & Hybrid).",
    },
    {
        "input": "Answer the user question concisely using ONLY the verified facts below.\nUser Question: Find alumni in Japan or San Francisco\nVerified Facts:\n[1] (alumni) Kenji Sato - Tokyo, Japan\n[2] (alumni) Priya Sharma - San Francisco, United States",
        "target": "Verified Global Connect alumni matches: Kenji Sato in Tokyo, Japan and Priya Sharma in San Francisco, United States.",
    },
    {
        "input": "Answer the user question concisely using ONLY the verified facts below.\nUser Question: Help me build an ATS resume for ML Systems\nVerified Facts:\n[1] (resume) Executive Resume Studio supports Classic ATS, Modern Executive, and Academic CV templates.",
        "target": "You can build an ATS-ready ML Systems resume in Profile -> Executive Resume Studio using the Classic ATS, Modern Executive, or Academic CV templates.",
    },
    {
        "input": "Classify MSGI One intent (alumni, career, mentorship, events, orchestrator): Recommend an AI mentor and roadmap for AI Engineer",
        "target": "orchestrator",
    },
    {
        "input": "Classify MSGI One intent (alumni, career, mentorship, events, orchestrator): Find alumni working in Tokyo Japan",
        "target": "alumni",
    },
    {
        "input": "Classify MSGI One intent (alumni, career, mentorship, events, orchestrator): Show software engineering jobs and internships",
        "target": "career",
    },
    {
        "input": "Classify MSGI One intent (alumni, career, mentorship, events, orchestrator): Connect me with a mentor for product management",
        "target": "mentorship",
    },
    {
        "input": "Classify MSGI One intent (alumni, career, mentorship, events, orchestrator): What alumni reunions or summits are coming up",
        "target": "events",
    },
]


class Seq2SeqTextDataset(Dataset):
    def __init__(self, pairs: List[Dict[str, str]], tokenizer):
        self.pairs = pairs
        self.tokenizer = tokenizer

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        row = self.pairs[idx]
        enc = self.tokenizer(
            row["input"],
            max_length=256,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        dec = self.tokenizer(
            text_target=row["target"],
            max_length=96,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        labels = dec["input_ids"].squeeze(0)
        labels[labels == self.tokenizer.pad_token_id] = -100
        return {
            "input_ids": enc["input_ids"].squeeze(0),
            "attention_mask": enc["attention_mask"].squeeze(0),
            "labels": labels,
        }


def fetch_online_dolly_pairs() -> List[Dict[str, str]]:
    """Load the 5-dataset Hugging Face corpus built by scripts/build_offline_corpus.py."""
    corpus_file = Path(__file__).resolve().parents[1] / "data" / "msgi_grounded_corpus.json"
    pairs: List[Dict[str, str]] = []
    if corpus_file.exists():
        try:
            data = json.loads(corpus_file.read_text(encoding="utf-8"))
            for row in data.get("online_qa", []):
                q = (row.get("question") or "").strip()
                a = (row.get("answer") or "").strip()
                if q and a:
                    pairs.append({"input": q[:280], "target": a[:220]})
            print(f"Loaded {len(pairs)} multi-domain HF rows from {corpus_file.name}.")
            return pairs
        except Exception as exc:
            print(f"Corpus file read failed ({type(exc).__name__}); falling back to live fetch.")
    try:
        req = urllib.request.Request(HF_DATASETS_API, headers={"User-Agent": "MSGI-One/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        for item in payload.get("rows", []):
            r = item.get("row") or {}
            inst = (r.get("instruction") or "").strip()
            ctx = (r.get("context") or "").strip()[:240]
            out = (r.get("response") or "").strip()[:220]
            if inst and out:
                pairs.append(
                    {
                        "input": f"Instruction: {inst}\nContext: {ctx}" if ctx else f"Instruction: {inst}",
                        "target": out,
                    }
                )
        print(f"Fetched {len(pairs)} online rows from databricks/databricks-dolly-15k.")
    except Exception as exc:
        print(f"Online dataset fetch skipped ({type(exc).__name__}); using MSGI domain corpus.")
    return pairs


def main():
    print(f"Loading base model {BASE_MODEL}...")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForSeq2SeqLM.from_pretrained(BASE_MODEL)

    online_pairs = fetch_online_dolly_pairs()
    train_pairs = (MSGI_DOMAIN_PAIRS * 6) + online_pairs
    random.Random(42).shuffle(train_pairs)
    print(f"Total fine-tuning examples: {len(train_pairs)}")

    ds = Seq2SeqTextDataset(train_pairs, tokenizer)
    loader = DataLoader(ds, batch_size=8, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5)

    model.train()
    for epoch in range(2):
        total_loss = 0.0
        for step, batch in enumerate(loader, start=1):
            optimizer.zero_grad()
            out = model(
                input_ids=batch["input_ids"],
                attention_mask=batch["attention_mask"],
                labels=batch["labels"],
            )
            out.loss.backward()
            optimizer.step()
            total_loss += float(out.loss.item())
        avg = total_loss / max(1, len(loader))
        print(f"Epoch {epoch + 1}/2 — avg loss: {avg:.4f}")

    model.eval()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(OUTPUT_DIR))
    tokenizer.save_pretrained(str(OUTPUT_DIR))
    print(f"SUCCESS: Fine-tuned MSGI model saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
