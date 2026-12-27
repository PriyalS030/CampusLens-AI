"""Run the test questions and report accuracy, speed, memory and made-up answers.

Step 1: python evaluate.py run questions.csv baseline
Step 2: open results_baseline.csv, check each answer yourself and fix the
        'correct' and 'made_up' columns (1 or 0). The automatic guess is only a starting point.
Step 3: python evaluate.py summary results_baseline.csv
Change ONE setting (e.g. CHUNK_WORDS=120), re-ingest, run again with another label, compare.
"""
import csv, sys
import psutil
import rag


def ollama_memory_mb():
    total = 0
    for p in psutil.process_iter(["name", "memory_info"]):
        if "ollama" in (p.info["name"] or "").lower():
            total += p.info["memory_info"].rss
    return round(total / 1024 / 1024)


def run(qfile, label):
    index = rag.load_index()
    rows, peak = [], 0
    for q in csv.DictReader(open(qfile, encoding="utf-8")):
        res = rag.ask(q["question"], index)
        peak = max(peak, ollama_memory_mb())
        ans = res["answer"]
        in_doc = q["in_document"].strip().lower() == "yes"
        said_not_found = "not found" in ans.lower()
        keys = [k.strip().lower() for k in q["keywords"].split("|") if k.strip()]
        if in_doc:
            correct = int(bool(keys) and all(k in ans.lower() for k in keys))
            made_up = 0
        else:
            correct = int(said_not_found)
            made_up = int(not said_not_found)
        rows.append({**q, "answer": ans, "pages": res["pages"], "seconds": res["seconds"],
                     "memory_mb": peak, "correct": correct, "made_up": made_up})
        print(q["id"], q["difficulty"], "ok" if correct else "CHECK", res["seconds"], "s")
    out = f"results_{label}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print("Saved", out, "- now review the correct and made_up columns by hand.")


def summary(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    n = len(rows)
    acc = sum(int(r["correct"]) for r in rows) / n * 100
    avg = sum(float(r["seconds"]) for r in rows) / n
    made = sum(int(r["made_up"]) for r in rows)
    mem = max(int(r["memory_mb"]) for r in rows)
    print(f"Questions: {n}\nAccuracy: {acc:.1f}%\nAverage time: {avg:.1f} s\n"
          f"Peak Ollama memory: {mem} MB\nMade-up answers: {made} of {n}")
    for d in ("easy", "hard", "not_in_doc"):
        sub = [r for r in rows if r["difficulty"] == d]
        if sub:
            print(f"  {d}: {sum(int(r['correct']) for r in sub)}/{len(sub)} correct")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == "summary":
        summary(sys.argv[2])
    else:
        print(__doc__)
