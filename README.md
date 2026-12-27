# CampusLens
A local assistant for the 157-page AICTE 2021 Computer Science and Engineering model curriculum in Artificial Intelligence and Data Science. The supplied curriculum is in doc.pdf.

## Run on Windows
1. Install [Python 3.12](https://www.python.org/downloads/windows/) with the Python launcher and [Ollama](https://ollama.com/download/windows). Open Ollama.
2. Extract the repository ZIP. Double-click **Start.cmd** inside the extracted folder.
3. Keep the terminal running. The local page opens in your browser. Press Ctrl+C to stop.

First setup downloads packages and two models, then builds a local index. Allow several GB of disk space. Setup time depends on bandwidth and CPU. For a short review, prepare the models and index in advance. Subsequent launches reuse them and can run offline.

### Manual alternative
Run these commands in PowerShell in the project folder. Skip the pulls for models already listed by ollama list. Skip ingest if both index files already exist for this document and embedding model.

```powershell
py -m pip install -r requirements.txt
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
py rag.py ingest doc.pdf
py campus.py
```

If Ollama cannot connect, open the Ollama desktop app. If the index is missing or stale, run the ingest command again in the same Python environment. The launcher uses .venv/Scripts/python.exe.

## Try the demo
- Ask “What are the core subjects in Semester III?” Check the five PC courses and 14.5 credits against PDF page 25.
- Ask “How many credits does Physics-I carry?” Check 5.5 credits on page 25.
- Ask “What are the hostel accommodation charges?” The desired response is a refusal because the curriculum does not specify them.

## How it works
campus.py reads the credit rules and semester tables on PDF pages 15 and 25–27. It checks row sums against semester totals and uses Python arithmetic for supported questions. A separate rule finds the full degree credit statement. These rules depend on this PDF layout.

For other questions, rag.py embeds the query with nomic-embed-text. The app selects four passages by cosine similarity and prompts Qwen2.5 1.5B through local Ollama. Chunks contain up to 200 words with 40 words of overlap. Retrieved pages and highlighted matches can be irrelevant. Verify important decisions with the original document.

Feedback is optional. A rating writes the question, answer, pages, method and timestamp to feedback.csv. Keep it private and outside synced folders. Use public documents and avoid personal data.

## Evaluation
The two supplied CSVs record the earlier retrieval experiment. These metrics predate the hybrid lookup. The dashboard is a snapshot. The exact environment settings were not logged in the CSVs.

|Metric|Baseline (4)|8 passages|
|---|---:|---:|
|Reviewed accuracy|48%|44%|
|Mean seconds|11.49|23.42|
|Answers with unsupported claims, including arithmetic errors|24%|40%|
|Highest logged Ollama RSS, MiB|54|55|

The memory sample covers processes with Ollama in the name after each answer and can miss workers, peaks and GPU usage. It understates full deployment requirements. See the separate Part B workbook for the review and grading decisions.

### Repeat the original experiment
Run after indexing in the environment with dependencies installed. Use fresh labels because evaluate.py overwrites matching outputs.

```powershell
$env:TOP_K="4"
py evaluate.py run questions.csv repeat4
$env:TOP_K="8"
py evaluate.py run questions.csv repeat8
```

Review correct and made_up by hand before using the summary command, for example `py evaluate.py summary results_repeat4.csv`. Keyword checks can pass incorrect numbers. The original automatic made_up flag misses unsupported in-document claims. The hybrid rules were developed using observed failures, so test on new questions before claiming general improvement.

## Tool disclosure
ChatGPT assisted with Python code, interface design, debugging, evaluation review and documentation. Ollama runs the local generation and embedding models.
