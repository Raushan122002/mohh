# Running the AI Drawing Validation System

## Quick Start

### Step 1: Start Backend
Double-click `start_backend.bat` or open a terminal and run:
```
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

### Step 2: Start Frontend
Open a new terminal and run:
```bash
cd frontend
npm run dev
```

### Step 3: Access
- Frontend: http://localhost:5173 (or 5174)
- Backend: http://127.0.0.1:8001

## Usage
1. Open http://localhost:5173 in browser
2. Login: admin@example.com / admin123
3. Click "New Dashboard" (🎨)
4. Upload furniture drawing → Analyze → Get BOM