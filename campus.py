"""Run py campus.py from your ondevice-rag folder."""
import os
import re
import time
from pathlib import Path
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
import webbrowser
import threading

os.chdir(Path(__file__).resolve().parent)
os.environ.update(TOP_K="4", OLLAMA_URL="http://127.0.0.1:11434",
                  NO_PROXY="localhost,127.0.0.1", no_proxy="localhost,127.0.0.1")
import rag

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CampusLens | Curriculum search</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f7f2;color:#173636;font:16px/1.55 'Segoe UI',sans-serif}
main{width:min(900px,92%);margin:auto;padding-bottom:50px}
header,nav,form{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header{padding:22px 0;border-bottom:1px solid #d6dfd9;margin-bottom:6vh}
strong{font-size:22px;letter-spacing:-1px;margin-right:auto}
i{background:#124b45;color:#cbef87;border-radius:9px;padding:3px 9px;font-style:normal}
small,label{color:#40625c;font-size:14px}label{font-weight:700;letter-spacing:2px}
h1{font:normal clamp(36px,6vw,58px)/1.12 Georgia;margin:10px 0 23px;letter-spacing:-1px}
section,form{background:white;border:1px solid #d4dfda;border-radius:16px;padding:22px;margin:18px 0}
form{padding:10px;box-shadow:0 6px 18px #16473809}input{flex:1;min-width:180px;border:0;padding:12px;font:inherit}
button,a{cursor:pointer;color:#12645a;font:inherit}button{border:1px solid #bdd3ca;background:transparent;padding:6px 13px;border-radius:24px;font-size:14px}
button:hover{background:#e0efd6}form button,form button:hover{background:#124b45;color:white;padding:13px 24px;border-radius:10px;font-size:16px}
article{font-size:18px;white-space:pre-wrap;margin:10px 0;overflow-wrap:anywhere}
footer{margin-top:26px;padding:18px;background:#e7ede5;border-radius:12px}
details{border-top:1px solid #ddd;padding:10px 0}summary{cursor:pointer}
aside{background:#eff6ef;border-left:3px solid #167769;padding:12px 16px;margin:12px 0;border-radius:6px}aside a{font-size:14px}aside div{margin-top:6px}mark{background:#d8efae;color:#143b34;font-weight:600}details p{max-height:155px;overflow:auto;font-size:14px}summary{color:#40625c;font-size:14px}</style><main><header><strong><i>◫</i> CampusLens</strong><small>On-device search</small>
<a href="/doc.pdf" target="_blank">Open PDF ↗</a></header>
<label for="q">AICTE &nbsp; / &nbsp; AI &amp; DATA SCIENCE &nbsp; / &nbsp; 2021</label>
<h1>Ask your curriculum.</h1>
<form method="post" action="/" onsubmit="document.getElementById('result').textContent='Checking the syllabus locally…'">
<input id="q" required maxlength="500" name="q" placeholder="Ask about a course, semester or credit…" value="QUESTION">
<button>Ask →</button></form>
<nav><small>Try a question</small>SUGGESTIONS</nav><div id="result">RESULT</div>
<footer><b>AICTE Model Curriculum</b> · 157 pages<br>
<small>Check answers against the PDF, especially course lists and calculations. Retrieved pages can include unrelated material.</small></footer></main></html>"""
examples = {"Degree credits":"How many overall credits?","Physics credits":"How many credits does Physics-I carry?",
            "Course code":"What is the course code of Discrete Mathematics?",
            "Hostel fees":"What are the hostel accommodation charges?"}
buttons = ''.join(f'<button onclick="document.getElementById(\'q\').value=this.dataset.q;document.getElementById(\'q\').focus()" data-q="{q}">{label}</button>' for label,q in examples.items())
PAGE = PAGE.replace("SUGGESTIONS", buttons)
lock = threading.Lock()

def degree_total(question):
    # Only use the total for unambiguous whole-degree questions.
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    allowed = set("how many what are is the total overall number of credits credit for in this a full entire four 4 year degree program programme curriculum course required proposed do i need to complete graduate b tech btech be there does have carry all together".split())
    if not (words <= allowed and words & {"credits","credit"} and
            words & {"overall","total","degree","program","programme","curriculum","graduate","btech"}):
        return None
    if "course" in words:
        return None
    # Find the explicit degree statement in the local index, without guessing a number.
    _, chunks = rag.load_index()
    for chunk in chunks:
        text = " ".join(chunk["text"].split())
        match = re.search(r"the total number of credits proposed for the four.year .{1,200}?is kept as (\d+)(?=\.)", text, re.I)
        if match:
            return match[1], match[0], int(chunk["page"])
    return None


import csv
import secrets
from datetime import datetime

PAGE = PAGE.replace("</main>", """
<details><summary>Evaluation · 25 questions</summary>
<p>Recorded Part B results before the table lookup and direct degree lookup. These figures stay fixed as feedback arrives.</p>
<table style="width:100%;text-align:left">
<tr><th>Measure</th><th>4 passages</th><th>8 passages</th></tr>
<tr><td>Correct answers</td><td>48% <meter value="48" max="100"></meter></td><td>44% <meter value="44" max="100"></meter></td></tr>
<tr><td>Easy / hard / outside PDF</td><td>7/10 · 0/10 · 5/5</td><td>6/10 · 0/10 · 5/5</td></tr>
<tr><td>Mean time</td><td>11.49 s</td><td>23.42 s</td></tr>
<tr><td>Unsupported claims¹</td><td>24%</td><td>40%</td></tr>
<tr><td>Logged memory²</td><td>54 MiB</td><td>55 MiB</td></tr></table>
<small>¹ Includes arithmetic errors. ² Highest sampled Ollama process memory. Workers and temporary peaks may be missing.</small></details>
<script>
async function rate(button, id){
 const box=button.parentElement;
 const status=box.querySelector('output');
 const buttons=box.querySelectorAll('button');
 buttons.forEach(b=>b.disabled=true);
 try{
  const response=await fetch('/feedback',{method:'POST',body:new URLSearchParams({id,rating:button.value})});
  status.textContent=await response.text();
  if(response.status===503)buttons.forEach(b=>b.disabled=false);
 }catch(e){status.textContent='Check the app is running and retry.';buttons.forEach(b=>b.disabled=false)}
}
</script></main>""")

pending = {}
feedback_lock = threading.Lock()

def feedback(id, rating):
    with feedback_lock:
        if id not in pending or rating not in ('Helpful','Not helpful'):
            return 409, 'Already rated or expired. Ask again to submit a new rating.'
        path = Path('feedback.csv')
        try:
            with path.open('a', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                if f.tell() == 0:
                    writer.writerow(['time','question','answer','pages','method','rating'])
                # Prevent Excel from executing questions or answers as formulas.
                safe = ["'"+x if x.lstrip().startswith(('=','+','-','@')) else x for x in pending[id]]
                writer.writerow([datetime.now().isoformat(timespec='seconds'), *safe, rating])
        except OSError:
            return 503, 'Could not save. Close feedback.csv in Excel and retry.'
        del pending[id]
        return 200, 'Saved to feedback.csv · '+rating

# Same retrieval and generation as rag.ask, returning the selected text too.
def ask_with_passages(question, index=None):
    vecs, chunks = index or rag.load_index()
    t0 = time.time()
    q = rag.normalize(rag.embed([question]))[0]
    top = rag.np.argsort(vecs @ q)[::-1][:rag.TOP_K]
    context = "\n\n".join(f"[Page {chunks[i]['page']}] {chunks[i]['text']}" for i in top)
    r = rag.requests.post(f"{rag.OLLAMA}/api/generate", json={
        "model": rag.MODEL, "prompt": rag.PROMPT.format(context=context, question=question),
        "stream": False, "options": {"temperature": 0}}, timeout=600)
    r.raise_for_status()
    return {"passages": [chunks[i] for i in top], "answer": r.json()["response"].strip(),
            "pages": sorted({chunks[i]["page"] for i in top}),
            "seconds": round(time.time() - t0, 2)}


def preview(question, answer_text, passages):
    """Choose a short verbatim match. Word overlap does not verify correctness."""
    if 'not found' in answer_text.lower():
        return ''
    pattern = re.compile(r'\d+(?:\.\d+)?|[a-z]+\d*', re.I)
    ignore = set('how many does what which are credits credit course the for and number carry carries from page pages total'.split())
    def terms(text):
        return {w.lower() for w in pattern.findall(text) if len(w)>1 or w.isdigit()} - ignore
    query = terms(question)
    extra = terms(answer_text) - query
    candidates = []
    for p in passages:
        raw = p['text']
        snippets = [(2,m.group()) for m in re.finditer(
            r'Course Code\s*:\s*\w+\s+Course Title\s*:.{1,100}?Number of Credits\s*:\s*\d+(?:\.\d+)?',raw,re.I)]
        words = raw.split()
        for i,word in enumerate(words):
            if terms(word) & (query | extra):
                snippets.append((0,' '.join(words[max(0,i-6):i+12])))
        for bonus,snip in snippets:
            found = terms(snip)
            if query and not found & query:
                continue
            if extra and not found & extra:
                continue
            score = 3*len(found & query)+len(found & extra)+bonus
            candidates.append((score,int(p['page']),snip))
    if not candidates:
        return '<small>No close text match. Verify this answer in the PDF.</small>'
    _,page,snip = max(candidates,key=lambda row:row[0])
    highlighted = pattern.sub(lambda m: '<mark>'+m.group()+'</mark>' if m.group().lower() in query|extra else m.group(),escape(snip))
    return f'<aside><a target="_blank" href="/doc.pdf#page={page}">Matching excerpt · PDF page {page} ↗</a><div>{highlighted}</div></aside>'

from functools import lru_cache
ROMAN = 'I II III IV V VI VII VIII'.split()

def clean(text):
    return ' '.join(re.findall(r'[a-z0-9]+',text.lower()))

@lru_cache(maxsize=1)
def tables():
    """Read the 2021 curriculum tables once. Reject incomplete semester tables."""
    pdf = rag.PdfReader('doc.pdf')
    def page(n):
        return ' '.join(pdf.pages[n-1].extract_text().split())
    overview = page(15)
    courses = {}
    for n in (25,26,27):
        parts = re.split(r'SEMESTER ([IV]+) ',page(n))
        for sem,block in zip(parts[1::2],parts[2::2]):
            body,_,tail = block.partition('TOTAL ')
            if not tail:
                continue
            rows = re.split(r'\b\d+ ((?:[A-Z]{2,4}\d{3}|XXNNN|HSMC\(H-102\))) ',body)
            items = []
            for code,entry in zip(rows[1::2],rows[2::2]):
                fields = entry.split()
                title = ' '.join(fields[:-4 if sem in ('I','II') else -5])
                items.append((code,title,float(fields[-1]),fields[-2],sem,n))
            total = float(re.findall(r'\d+(?:\.\d+)?',tail.split('represents')[0])[-1])
            if sum(row[2] for row in items)==total:
                courses[sem]=items
    return overview,courses

def lookup(question):
    q=clean(question)
    overview,groups=tables()
    rows=[row for group in groups.values() for row in group]
    def result(text,selected):
        return text, sorted(set(row[-1] for row in selected))
    def describe(row):
        code,title,value,_,sem,_=row
        return f'{code} · {title} · Semester {sem} · {value:g} credits'
    if re.search(r'\b(syllabus|topics|prerequisites?|fees?|objectives?|attendance|books?|outcomes?|placement|why|explain|faculty)\b',q):
        return None
    if 'credit' in q and ('per week' in q or 'practical' in q):
        kind=next((k for k in ('practical','lecture','tutorial') if k in q),None)
        if kind:
            m=re.search(r'1 Hr\. '+kind+r' \(.\) per week ([.\d]+) Credit',overview,re.I)
            if m:
                rate=float(m[1])
                if 'practical' in q and 'hours' in q and ('one credit' in q or '1 credit' in q):
                    return f'{1/rate:g} practical hours per week give one credit.',[15]
                if 'one hour' in q or '1 hour' in q:
                    return f'One {kind} hour per week earns {rate:g} credit.',[15]
    categories=re.findall(r'\d\. ([A-Za-z &]+? Courses)(?: \([^)]+\))? (\d+)',overview)
    cats=[(name,int(num)) for name,num in categories if clean(name).removesuffix(' courses') in q]
    if cats and 'credit' in q and 'sem' not in q:
        value=sum(c[1] for c in cats)
        text=' + '.join(f'{name} ({num})' for name,num in cats)+f' = {value} credits'
        if 'percent' in q:
            total=int(re.search(r'TOTAL (\d+)',overview)[1])
            text+=f' · {value} ÷ {total} = {100*value/total:.2f}%'
        return text,[15]
    q = re.sub(r'\b(sem(?:ester)?s? (?:[iv]+|[1-8])) and ([iv]+|[1-8])\b',r'\1 and semester \2',q)
    sems=[]
    for token in re.findall(r'\bsem(?:ester)?s? (\d+|[iv]+)\b',q):
        sem=ROMAN[int(token)-1] if (token.isdigit() and 1<=int(token)<=8) else token.upper()
        if sem not in groups:
            return None
        sems.append(sem)
    def matches(row):
        name=clean(row[1].split('(')[0])
        return (row[0]!='XXNNN' and (clean(row[0]) in q.split() or
                (name and ' '+name+' ' in ' '+q+' ')))
    selected=[r for r in rows if matches(r)]
    if selected and sems:
        selected=[r for r in selected if r[4] in sems]
        if not selected:return None
    if not selected and sems:
        selected=[r for sem in sems for r in groups[sem]]
        if 'core' in q:selected=[r for r in selected if r[0].startswith('PC')]
        elif 'lab' in q:selected=[r for r in selected if 'lab' in r[1].lower()]
        elif 'elective' in q:selected=[r for r in selected if r[0]=='XXNNN']
        elif len(sems)>1 and 'credit' in q:
            totals=[sum(r[2] for r in groups[s]) for s in sems]
            text=' · '.join(f'Semester {s} = {v:g}' for s,v in zip(sems,totals))
            if 'more' in q or 'difference' in q:
                if len(totals)!=2:return None
                text+=f'. Difference = {abs(totals[0]-totals[1]):g} credits.'
            else:text+=f'. Combined = {sum(totals):g} credits.'
            return result(text,selected)
        elif not re.search(r'\b(subjects|courses|credits|list)\b',q):return None
    if not selected and 'basic science' in q and 'how many' in q:
        selected=[r for r in rows if r[0].startswith('BS')]
        if selected:return result(f'{len(selected)} basic science courses.',selected)
    if not selected and 'core' in q and 'artificial intelligence' in q:
        selected=[r for r in rows if r[0].startswith('PC') and re.search(r'artificial intelligence|\bai\b',clean(r[1]))]
    if not selected:return None
    if len(selected)==1 and 'practical' in q and 'credit' in q:
        hours=selected[0][3]
        m=re.search(r'1 Hr\. Practical \(P\) per week ([.\d]+) Credit',overview)
        if hours.isdigit() and m:
            return f'{hours} practical hours × {m[1]} = {int(hours)*float(m[1]):g} credits.',[15,selected[0][-1]]
    text='\n'.join(map(describe,selected))
    if len(selected)>1:
        if 'more credits' in q:
            best=max(r[2] for r in selected)
            text+='\nHighest credits · '+', '.join(r[1] for r in selected if r[2]==best)
        else:text+=f'\nTotal for these courses · {sum(r[2] for r in selected):g} credits'
    return result(text,selected)


def answer(question):
    start = time.perf_counter()
    with lock:
        try:
            direct = lookup(question)
        except (ValueError, IndexError, AttributeError, TypeError):
            direct = None
        if direct:
            text, numbers = direct
            method = 'PDF table lookup'
            evidence = ''
        elif (match := degree_total(question)):
            credits, quote, page = match
            method = 'Direct PDF lookup'
            text = credits+' credits for the full four-year degree.'
            numbers = [page]
            evidence = '<aside>'+escape(quote)+'</aside>'
        else:
            result = ask_with_passages(question)
            method = 'Local AI'
            text = result['answer']
            evidence = preview(question,text,result['passages'])
            numbers = [] if 'not found' in text.lower() else result['pages']
    pages = ', '.join(map(str,numbers))
    if numbers:
        label = 'Retrieved pages' if method=='Local AI' else 'Source'
        links = ' · '.join(f'<a target="_blank" href="/doc.pdf#page={n}">PDF page {n} ↗</a>' for n in numbers)
        evidence += f'<p><small>{label} · {links}</small></p>'
    token = secrets.token_hex(16)
    with feedback_lock:
        if len(pending)>=50:
            pending.pop(next(iter(pending)))
        pending[token] = [question,text,pages,method]
    return f"""<section><label>{method}</label> · {time.perf_counter()-start:.2f} s
    <article>{escape(text)}</article>
    {evidence}
    <small>Rating saves the question, answer and page numbers in feedback.csv on this computer.</small>
    <nav style="margin-top:10px"><button onclick="rate(this,'{token}')" value="Helpful">Helpful</button>
    <button onclick="rate(this,'{token}')" value="Not helpful">Not helpful</button>
    <output aria-live="polite"></output></nav></section>"""

class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind="text/html; charset=utf-8"):
        self.send_response(200)
        self.send_header("Content-Type",kind)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/doc.pdf":
            return self.send(Path('doc.pdf').read_bytes(),'application/pdf')
        if self.path != "/":
            return self.send_error(404)
        self.send(PAGE.replace("QUESTION","").replace("RESULT","").encode())

    def do_POST(self):
        if self.path not in ("/","/feedback") or self.headers.get("Origin") != self.server.url:
            return self.send_error(403)
        size = int(self.headers.get("Content-Length",0))
        if not 0 < size <= 8192:
            return self.send_error(400)
        fields = parse_qs(self.rfile.read(size).decode())
        if self.path == "/feedback":
            code, message = feedback(fields.get("id",[""])[0], fields.get("rating",[""])[0])
            self.send_response(code)
            self.send_header("Content-Type","text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(message.encode())
            return
        q = fields.get("q",[""])[0].strip()
        try:
            content = answer(q) if q else "Please enter a question."
        except FileNotFoundError:
            content = "Index missing. Run py rag.py ingest doc.pdf from your project folder."
        except Exception as err:
            print(err)
            content = "Check that Ollama is running and both models are installed. See the terminal for details."
        self.send(PAGE.replace('value="QUESTION"','value="'+escape(q).replace("RESULT","&#82;ESULT")+'"').replace("RESULT",'<section>'+content+'</section>' if not content.startswith('<section>') else content,1).encode())

if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        server.url = f"http://127.0.0.1:{server.server_port}"
        print("Open",server.url,"in your browser. Press Ctrl+C to stop.")
        webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
