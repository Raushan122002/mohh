# Free OCR & AI Setup Guide

## Two Options for AI (Choose One)

### Option A: Use OpenRouter API (No Download Needed) - RECOMMENDED

1. **Get free API key:**
   - Go to https://openrouter.ai/
   - Sign up for free account
   - Get your API key from settings

2. **Set environment variable:**
   ```bash
   set OPENROUTER_API_KEY=your_api_key_here
   ```
   
   Or create `.env` file in backend:
   ```
   OPENROUTER_API_KEY=your_api_key_here
   ```

3. **That's it!** No downloads needed.

---

### Option B: Use Ollama (Local - 100% Free, No Internet Needed)

1. **Download Ollama:**
   - https://ollama.com/download/windows

2. **Download model:**
   ```bash
   ollama pull llama3.2
   ```

3. **Start service:**
   ```bash
   ollama serve
   ```

4. **Set environment:**
   ```bash
   set USE_OLLAMA=true
   ```

---

## Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

---

## How It Works

| Step | Before | After (Free) |
|------|--------|-------------|
| OCR | Google Cloud Vision | EasyOCR (free, no key) |
| AI | Claude API | OpenRouter API (free credits) OR Ollama (local) |

**Priority:**
1. EasyOCR → falls back to Google Cloud
2. OpenRouter (if API key set) → Ollama (if running) → Claude API

---

## Troubleshooting

### EasyOCR not working?
```bash
pip install easyocr
```

### Ollama not running?
```bash
# Check if running
ollama list

# Start service
ollama serve

# Download model
ollama pull llama3.2
```

### Want to use Tesseract instead?
```bash
pip install pytesseract
```
Then update `free_ocr.py` to use Tesseract.