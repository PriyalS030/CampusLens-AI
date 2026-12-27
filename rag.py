"""On-device question answering over a PDF.
Everything runs locally through Ollama. No paid API, no cloud model.

Usage:
  python rag.py ingest document.pdf
  python rag.py ask "What are the core subjects in semester 3?"
Settings (environment variables, all optional):
  MODEL=qwen2.5:1.5b  EMBED_MODEL=nomic-embed-text  CHUNK_WORDS=200  OVERLAP=40  TOP_K=4
"""
import json, os, sys, time
import numpy as np
import requests
from pypdf import PdfReader

OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("MODEL", "qwen2.5:1.5b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
CHUNK_WORDS = int(os.getenv("CHUNK_WORDS", "200"))
OVERLAP = int(os.getenv("OVERLAP", "40"))
TOP_K = int(os.getenv("TOP_K", "4"))
INDEX = f"index_c{CHUNK_WORDS}_o{OVERLAP}"

PROMPT = """You are a careful assistant. Answer the question using ONLY the context below.
If the answer is not in the context, reply exactly: Not found in the document.
Keep the answer short and mention the page numbers you used.

Context:
{context}

Question: {question}
Answer:"""


def chunk_pages(pages, size, overlap):
    """pages: list of (page_number, text). Returns list of dicts with page and text."""
    chunks = []
    step = max(1, size - overlap)
    for page, text in pages:
        words = text.split()
        for start in range(0, len(words), step):
            piece = words[start:start + size]
            if len(piece) >= 20:
                chunks.append({"page": page, "text": " ".join(piece)})
            if start + size >= len(words):
                break
    return chunks


def embed(texts):
    out = []
    for i in range(0, len(texts), 32):
        r = requests.post(f"{OLLAMA}/api/embed",
                          json={"model": EMBED_MODEL, "input": texts[i:i + 32]}, timeout=300)
        r.raise_for_status()
        out.extend(r.json()["embeddings"])
    return np.array(out, dtype="float32")


def normalize(m):
    n = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.clip(n, 1e-9, None)


def ingest(pdf_path):
    reader = PdfReader(pdf_path)
    pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    print(f"Read {len(pages)} pages")
    chunks = chunk_pages(pages, CHUNK_WORDS, OVERLAP)
    print(f"Made {len(chunks)} chunks (size={CHUNK_WORDS}, overlap={OVERLAP})")
    vecs = normalize(embed([c["text"] for c in chunks]))
    np.save(INDEX + ".npy", vecs)
    json.dump(chunks, open(INDEX + ".json", "w"))
    print("Saved", INDEX)


def load_index():
    return np.load(INDEX + ".npy"), json.load(open(INDEX + ".json"))


def ask(question, index=None):
    vecs, chunks = index or load_index()
    t0 = time.time()
    q = normalize(embed([question]))[0]
    top = np.argsort(vecs @ q)[::-1][:TOP_K]
    context = "\n\n".join(f"[Page {chunks[i]['page']}] {chunks[i]['text']}" for i in top)
    r = requests.post(f"{OLLAMA}/api/generate", json={
        "model": MODEL, "prompt": PROMPT.format(context=context, question=question),
        "stream": False, "options": {"temperature": 0}}, timeout=600)
    r.raise_for_status()
    return {"answer": r.json()["response"].strip(),
            "pages": sorted({chunks[i]["page"] for i in top}),
            "seconds": round(time.time() - t0, 2)}


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "ingest":
        ingest(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "ask":
        res = ask(" ".join(sys.argv[2:]))
        print(res["answer"]); print("Source pages:", res["pages"], "| time:", res["seconds"], "s")
    else:
        print(__doc__)
