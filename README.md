# RAG Test Automation Assistant

A RAG (Retrieval-Augmented Generation) system that learns your automation framework's conventions and generates test code from natural language descriptions.

## Features

- **Ingest** any automation framework (Selenium, Playwright, Cypress, etc.) by uploading code + docs
- **Analyze** naming conventions, method patterns, and folder structure automatically
- **Generate** test automation code that follows your exact framework style

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- An Anthropic API key

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac

pip install -r requirements.txt
```

Edit `backend/.env` and add your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Start the backend (run from the project root, not from inside `backend/`):

```bash
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Open the App

Visit **http://localhost:5173** in your browser.

## Usage

1. **Ingest**: Upload a ZIP of your framework or point to a local directory
2. **Analyze**: Click "Analyze" to extract conventions (uses Claude)
3. **Generate**: Describe a test case in plain English and get formatted code

## Tech Stack

- **Backend**: FastAPI, ChromaDB, sentence-transformers, Anthropic Claude
- **Frontend**: React, Vite, Tailwind CSS
Service	URL
Backend API         http://localhost:8000
Frontend UI         http://localhost:5174
API Docs (Swagger)  http://localhost:8000/docs