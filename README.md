# Shopping Support Copilot

A Streamlit-based RAG customer support assistant that answers shopping-policy questions using local policy documents and Google Gemini.

## Features

- Retrieval from local shipping, return, and refund policy documents
- FAISS vector search with dependency-free deterministic embeddings
- Google Gemini response generation
- Optional Langfuse tracing and remote prompt retrieval
- Docker deployment support
- RAG evaluation script using Ragas

## Project Structure

```text
app.py                 # Streamlit application
rag.py                 # Policy loading, chunking, embeddings, retrieval
eval_rag.py            # RAG evaluation
evaluation_dataset.py  # Evaluation questions and reference answers
prompts/               # Local prompt templates
data/policies/         # Policy source documents
requirements.txt       # Application dependencies
Dockerfile             # Python 3.12 container configuration
.env.example           # Environment variable template
```

## Requirements

- Python 3.12
- A Google Gemini API key
- Internet access for Gemini API requests

Optional:

- Langfuse public key and secret key
- Docker

## Local Setup

1. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
```

2. Install application dependencies:

```powershell
python -m pip install -r requirements.txt
```

3. Create `.env` from the example:

```powershell
Copy-Item .env.example .env
```

4. Configure `.env`:

```dotenv
GEMINI_API=your-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite

LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
```

Never commit `.env` or share API keys.

5. Start the application:

```powershell
python -m streamlit run app.py
```

Open `http://localhost:8501`.

## Langfuse Configuration

Langfuse is optional. If the public key or secret key is missing, the app uses the local prompt and tracing is disabled.

To enable tracing and remote prompt management, provide both keys and run:

```dotenv
LANGFUSE_PUBLIC_KEY=your-public-key
LANGFUSE_SECRET_KEY=your-secret-key
LANGFUSE_HOST=https://cloud.langfuse.com
```

The app attempts to load prompt `sqb-smart-shopping-assistant` with label `production`. If unavailable, it automatically falls back to `prompts/support_prompt_v1.txt`.

## Policy Documents

The knowledge base is loaded from `data/policies/*.txt`. To update the knowledge base:

1. Add, edit, or remove `.txt` policy files.
2. Restart Streamlit.
3. The FAISS store is rebuilt by the cached `load_knowledge_base()` function.

## Docker

Build the image:

```powershell
docker build -t shopping-support-copilot .
```

Run the container:

```powershell
docker run --env-file .env -p 8501:8501 shopping-support-copilot
```

Open `http://localhost:8501`.

## Evaluation

Evaluation dependencies are optional and may require a separate installation:

```powershell
python -m pip install ragas pytest
python eval_rag.py
```

Evaluation cases are stored in `evaluation_dataset.py`.

## Deployment Notes

- Use Python 3.12 for deployment.
- Set `GEMINI_API` and `GEMINI_MODEL` as environment variables in the hosting platform.
- Add Langfuse keys only if tracing is required.
- Do not store secrets in `requirements.txt`, source code, or Docker images.
- Rebuild and redeploy after changing policy documents or prompts.
<<<<<<< HEAD

=======
>>>>>>> 8d13c46 (first commit3)
