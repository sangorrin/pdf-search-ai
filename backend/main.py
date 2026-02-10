import os
import uuid
import re
import fitz  # PyMuPDF
from typing import Dict, Optional, List
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

app = FastAPI(title="Search PDFs with AI")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Environment variables
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENVIRONMENT = os.getenv("PINECONE_ENVIRONMENT", "us-east-1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# Validate required environment variables
if not PINECONE_API_KEY:
    raise ValueError("PINECONE_API_KEY environment variable is not set")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable is not set")

# Initialize clients
openai_client = OpenAI(api_key=OPENAI_API_KEY)
pinecone_client = Pinecone(api_key=PINECONE_API_KEY)

# In-memory job storage
jobs: Dict[str, dict] = {}

# Ensure temp directory exists
TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)


class JobStatus(BaseModel):
    job_id: str
    status: str  # "processing", "completed", "failed"
    pinecone_id: Optional[str] = None
    pdf_name: Optional[str] = None
    error: Optional[str] = None
    created_at: str


class ChatRequest(BaseModel):
    pinecone_id: str
    message: str


class ChatResponse(BaseModel):
    response: str


class PDFInfo(BaseModel):
    name: str
    pinecone_id: str
    created_at: Optional[str] = None

def sanitize_index_name(filename: str) -> str:
    """Sanitize PDF filename for use as Pinecone index name."""
    # Remove .pdf extension
    name = filename.replace('.pdf', '').replace('.PDF', '')
    # Replace non-alphanumeric characters with hyphens
    name = re.sub(r'[^a-zA-Z0-9]+', '-', name)
    # Convert to lowercase and trim hyphens
    name = name.lower().strip('-')
    # Limit length (Pinecone has limits)
    name = name[:45]
    # Ensure it starts with a letter
    if name and not name[0].isalpha():
        name = 'pdf-' + name
    return name or 'pdf-doc'

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def process_pdf(job_id: str, file_path: str, pdf_name: str):
    """Background task to process PDF and store in Pinecone."""
    try:
        # Update job status
        jobs[job_id]["status"] = "processing"

        # Extract text from PDF
        doc = fitz.open(file_path)
        full_text = ""
        for page_num, page in enumerate(doc):
            full_text += f"\n[Page {page_num + 1}]\n{page.get_text()}"
        doc.close()

        # Chunk the text
        chunks = chunk_text(full_text)

        # Create index name from PDF name
        index_name = sanitize_index_name(pdf_name)

        # Create or get Pinecone index
        existing_indexes = [index.name for index in pinecone_client.list_indexes()]
        if index_name not in existing_indexes:
            pinecone_client.create_index(
                name=index_name,
                dimension=1536,  # text-embedding-3-small dimensions
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region=PINECONE_ENVIRONMENT
                )
            )

        index = pinecone_client.Index(index_name)

        # Generate embeddings and upsert to Pinecone
        vectors = []
        for i, chunk in enumerate(chunks):
            # Generate embedding
            response = openai_client.embeddings.create(
                model=OPENAI_EMBEDDING_MODEL,
                input=chunk
            )
            embedding = response.data[0].embedding

            # Prepare vector
            vectors.append({
                "id": f"chunk-{i}",
                "values": embedding,
                "metadata": {
                    "text": chunk,
                    "chunk_index": i
                }
            })

            # Batch upsert every 100 vectors
            if len(vectors) >= 100:
                index.upsert(vectors=vectors)
                vectors = []

        # Upsert remaining vectors
        if vectors:
            index.upsert(vectors=vectors)

        # Update job status
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["pinecone_id"] = index_name
        jobs[job_id]["pdf_name"] = pdf_name

        # Clean up temporary file
        os.remove(file_path)

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        if os.path.exists(file_path):
            os.remove(file_path)


@app.post("/api/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload a PDF and start processing it."""
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Generate job ID
    job_id = str(uuid.uuid4())

    # Save file temporarily
    file_path = os.path.join(TEMP_DIR, f"{job_id}.pdf")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # Create job entry
    jobs[job_id] = {
        "job_id": job_id,
        "status": "processing",
        "pinecone_id": None,
        "pdf_name": file.filename,
        "error": None,
        "created_at": datetime.now().isoformat()
    }

    # Start background processing
    background_tasks.add_task(process_pdf, job_id, file_path, file.filename)

    return {"job_id": job_id}


@app.get("/api/job/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """Get the status of a processing job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    return jobs[job_id]


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the PDF using RAG."""
    try:
        # Get Pinecone index
        index = pinecone_client.Index(request.pinecone_id)

        # Generate embedding for the user's question
        query_response = openai_client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL,
            input=request.message
        )
        query_embedding = query_response.data[0].embedding

        # Query Pinecone for relevant chunks
        search_results = index.query(
            vector=query_embedding,
            top_k=5,
            include_metadata=True
        )

        # Extract context from results
        context_chunks = []
        for match in search_results.matches:
            if match.metadata and "text" in match.metadata:
                context_chunks.append(match.metadata["text"])

        context = "\n\n".join(context_chunks)

        # Create prompt with context
        system_prompt = f"""You are a helpful assistant that answers questions about a PDF document.
Use the following context from the document to answer the user's question.
If the answer cannot be found in the context, say so.

Context:
{context}
"""

        # Call OpenAI API
        completion = openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": request.message}
            ]
        )

        answer = completion.choices[0].message.content

        return {"response": answer}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pdfs", response_model=List[PDFInfo])
async def list_pdfs():
    """List all existing PDFs in Pinecone."""
    try:
        indexes = pinecone_client.list_indexes()
        pdf_list = []

        for index_info in indexes:
            # Try to find a matching job for this index
            matching_job = None
            for job in jobs.values():
                if job.get("pinecone_id") == index_info.name and job.get("status") == "completed":
                    matching_job = job
                    break

            pdf_list.append(PDFInfo(
                name=matching_job.get("pdf_name", index_info.name) if matching_job else index_info.name,
                pinecone_id=index_info.name,
                created_at=matching_job.get("created_at") if matching_job else None
            ))

        return pdf_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Serve static files from frontend build (will be added after frontend is built)
# This should be the last route to avoid catching API routes
if os.path.exists("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
