# Search PDFs with AI

A single-page web application that allows users to upload PDF datasheets and ask questions about them in natural language using AI-powered semantic search.

## Features

- **PDF Upload**: Drag-and-drop interface for uploading PDF files
- **Semantic Search**: Automatically processes PDFs into vector embeddings stored in Pinecone
- **AI-Powered Chat**: Ask questions about your PDF content using GPT-5
- **Modern UI**: Beautiful, responsive interface built with Vue 3 and TailwindCSS
- **Serverless Ready**: Deployable to fly.io with minimal configuration

## Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **PyMuPDF**: PDF text extraction
- **Pinecone**: Vector database for semantic search
- **OpenAI**: GPT-5 for chat and text-embedding-3-small for embeddings

### Frontend
- **Vue 3**: Progressive JavaScript framework
- **TypeScript**: Type-safe development
- **Vite**: Fast build tool
- **TailwindCSS**: Utility-first CSS framework
- **Vue Router**: Client-side routing

## Prerequisites

- Python 3.14+
- Node.js 22+
- Pinecone API account
- OpenAI API account
- fly.io CLI (for deployment)

## Setup

### local: dockerfile

Create a `.env` file with your credentials:
```env
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=us-east-1
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-5
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

Build and run the Docker container:
```bash
docker build --no-cache -t pdf-search-ai .
docker run -p 8000:8000 --env-file .env pdf-search-ai
```

The application will be available at `http://localhost:8000`

### local: with conda and npm run dev

Clone and configure:
```bash
cd pdf-search-ai
cp .env.example .env (edit)
```

Install backend dependencies:
```bash
pip install -r requirements.txt
```

Install frontend dependencies:
```bash
cd frontend
npm install
```

Run backend:
```bash
# From project root
uvicorn backend.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

Run frontend:
```bash
# From frontend directory
npm run dev
```

The frontend will be available at `http://localhost:5173`

Build frontend for production:
```bash
# From frontend directory
npm run build
```

The built files will be in `frontend/dist/` and will be served by FastAPI in production.

### fly.io

Install fly.io CLI:
```bash
brew install flyctl  # macOS
# or visit https://fly.io/docs/hands-on/install-flyctl/
```

Login to fly.io:
```bash
fly auth login
```

Create and configure app:
```bash
fly launch
# Follow prompts, use the fly.toml configuration
```

Set environment secrets from your .env file:
```bash
cat .env | fly secrets import
```

Or set them individually:
```bash
fly secrets set PINECONE_API_KEY=your_api_key
fly secrets set PINECONE_ENVIRONMENT=us-east-1
fly secrets set OPENAI_API_KEY=your_api_key
fly secrets set OPENAI_MODEL=gpt-5
fly secrets set OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

Deploy:
```bash
fly deploy
fly scale count 1
```

Your app will be available at `https://pdf-search-ai.fly.dev` (or your custom domain)

## How It Works

1. **Upload**: User uploads a PDF through the drag-and-drop interface
2. **Processing**:
   - Backend extracts text using PyMuPDF
   - Text is chunked into 1000-character segments with 200-character overlap
   - Each chunk is converted to embeddings using OpenAI's text-embedding-3-small
   - Embeddings are stored in a dedicated Pinecone index
3. **Chat**:
   - User asks questions in natural language
   - Question is converted to an embedding
   - Top 5 most relevant chunks are retrieved from Pinecone
   - Context is added to GPT-5 prompt
   - AI responds with answer based on PDF content

## API Endpoints

- `POST /api/upload` - Upload a PDF file
- `GET /api/job/{job_id}` - Check processing status
- `POST /api/chat` - Send a chat message
- `GET /api/health` - Health check

## Project Structure

```
pdf-search-ai/
├── backend/
│   ├── __init__.py
│   └── main.py              # FastAPI application
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── UploadView.vue
│   │   │   └── ChatView.vue
│   │   ├── App.vue
│   │   ├── main.ts
│   │   ├── router.ts
│   │   ├── api.ts
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── .env.example
├── .gitignore
├── Dockerfile
├── fly.toml
├── requirements.txt
└── README.md
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PINECONE_API_KEY` | Pinecone API key | Required |
| `PINECONE_ENVIRONMENT` | Pinecone environment/region | `us-east-1` |
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `OPENAI_MODEL` | OpenAI chat model | `gpt-5` |
| `OPENAI_EMBEDDING_MODEL` | OpenAI embedding model | `text-embedding-3-small` |

### Chunking Configuration

Text chunking can be adjusted in `backend/main.py`:
- `chunk_size`: Number of characters per chunk (default: 1000)
- `overlap`: Character overlap between chunks (default: 200)

### RAG Configuration

Retrieval settings in the `/api/chat` endpoint:
- `top_k`: Number of chunks to retrieve (default: 5)

## Costs

### OpenAI
- **Embeddings** (text-embedding-3-small): ~$0.02 per 1M tokens
- **Chat** (gpt-5): Varies by model pricing

### Pinecone
- Free tier: 1 index with up to 100k vectors
- Paid plans available for larger scale

### fly.io
- Free tier: Limited compute hours
- Paid plans start at $5/month

## Limitations & TODO

### ⚠️ Current Limitations (MVP)

This is an MVP without the following production features:

- **No User Authentication**: Anyone with the URL can access the application
- **No Access Control**: Any user can chat with any PDF if they know the Pinecone ID
- **No Data Isolation**: All PDFs are stored in the same Pinecone environment without user separation
- **No Vector Cleanup**: Pinecone vectors persist indefinitely and are not automatically deleted
- **No Rate Limiting**: API endpoints are unprotected from abuse
- **No Usage Tracking**: No monitoring of API costs or user activity
- **Job Storage**: Job status is stored in-memory and lost on restart
- **No PDF Metadata**: Original filename and upload date are not preserved
- **Single Index per PDF**: Each PDF creates a new Pinecone index, which may hit account limits

### 📋 Future Enhancements

#### Security & Access Control
- [ ] Implement user authentication (OAuth, JWT)
- [ ] Add per-user PDF libraries and access control
- [ ] Implement API key rotation and secure secrets management
- [ ] Add rate limiting and DDoS protection

#### Data Management
- [ ] Store job status in persistent database (PostgreSQL, Redis)
- [ ] Add vector cleanup/deletion functionality
- [ ] Implement PDF metadata storage (filename, upload date, user)
- [ ] Support multiple PDFs in a single Pinecone index with namespaces
- [ ] Add PDF preview/download functionality

#### Features
- [ ] Support for other document types (Word, Excel, PowerPoint)
- [ ] Multi-PDF search across user's entire library
- [ ] Conversation history persistence
- [ ] Citation of source chunks in responses
- [ ] Export chat conversations

#### UX Improvements
- [ ] Better error handling and user feedback
- [ ] Progress bar for PDF processing
- [ ] Dark mode support
- [ ] Mobile-responsive optimizations

#### Monitoring & Analytics
- [ ] Usage analytics dashboard
- [ ] Cost tracking per user
- [ ] Error logging and monitoring
- [ ] Performance metrics

## Development

### Run Tests

```bash
# Backend tests (TODO: implement)
pytest

# Frontend tests (TODO: implement)
cd frontend && npm test
```

### Code Formatting

```bash
# Python
black backend/

# JavaScript/TypeScript
cd frontend && npm run lint
```

## Troubleshooting

### PyMuPDF Installation Issues

If you encounter issues installing PyMuPDF on macOS:
```bash
brew install mupdf
pip install --upgrade pymupdf
```

### Pinecone Connection Errors

Ensure your `PINECONE_ENVIRONMENT` matches your Pinecone project region.

### fly.io Deployment Issues

Check logs:
```bash
fly logs
```

Restart app:
```bash
fly apps restart pdf-search-ai
```

## License

MIT

## Contributing

Contributions welcome! Please open an issue or PR.

---

**Note**: This is an MVP designed for demonstration purposes. Please implement proper authentication and access control before using in production with sensitive documents.
