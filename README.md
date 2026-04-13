# AI Drawing Validation & BOM System

A full-stack application for managing drawings and Bills of Materials (BOM) with AI validation using OCR.space and OpenRouter APIs.

## Quick Start

### Option 1: Run both services automatically
```bash
run.bat
```

### Option 2: Manual startup

**1. Start Backend:**
```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

**2. Start Frontend (in a new terminal):**
```bash
cd frontend
npm run dev
```

## Access the Application

- **Backend API:** http://127.0.0.1:8001
- **Frontend:** http://localhost:5173 (or 5174 if port in use)
- **API Docs:** http://127.0.0.1:8001/docs

## How to Use

1. Open frontend in browser
2. Login with your credentials
3. Click **"New Dashboard"** (🎨 icon) in sidebar
4. Upload a drawing (PDF/Image)
5. Click **"Analyze Drawing"** to:
   - Extract text using OCR.space
   - Process with OpenRouter AI
   - Detect errors or generate BOM
6. If valid, click **"Generate BOM"** to create bill of materials

## API Configuration

The system uses:
- **OCR:** OCR.space API (key: `K85065418888957`)
- **AI:** OpenRouter API (key: `sk-or-v1-...`)

Config is in `backend/app/core/config.py`

## Features

- Upload PDF/Image drawings
- OCR text extraction (OCR.space)
- AI-powered error detection (OpenRouter)
- BOM generation
- Excel export
- Real-time dashboard stats