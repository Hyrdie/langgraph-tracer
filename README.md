# langgraph-tracer

tools :
langgraph (python)
langfuse cloud
google gemini api

step by step
bikin akun di langfuse cloud, copas public key & secret key
masukkan environment variable untuk langgraph-tracer
run script langgraph-tracer
cek langfuse cloud untuk trace lognya

detail command:

```bash
cd langgraph-tracer
cp .env.example .env
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

isi `.env`:

```env
GOOGLE_API_KEY=your_google_api_key
LANGFUSE_PUBLIC_KEY=pk-lf-xxxx
LANGFUSE_SECRET_KEY=sk-lf-xxxx
LANGFUSE_HOST=https://cloud.langfuse.com
LANGGRAPH_MODEL=gemini-2.5-pro
```

run:

```bash
source env/bin/activate
python src/graph_app.py
```

setelah script selesai, cek langfuse cloud -> traces
cari run name: langgraph-tracer-run
