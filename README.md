# AI Style Lookbook Generator

A personalized outfit generator powered by Claude AI. Upload Instagram photos and closet shots — the AI analyzes your style and generates a full lookbook with outfit combinations and shopping links.

## Features

- Upload Instagram/style photos + closet photos
- AI analyzes current aesthetic, fit preferences, owned items
- Generates 6 personalized outfit combinations
- Filters by occasion (evening, smart casual, casual, weekend)
- Direct shopping links for new pieces
- Distinguishes owned vs. new items
- Mobile responsive

---

## Local Development

### 1. Clone and install

```bash
cd style-app
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
# Get one at: https://console.anthropic.com
```

### 3. Run

```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here   # or load from .env
python app.py
```

Open http://localhost:5000

---

## Deploy to Railway (Recommended — Free Tier Available)

1. Push this folder to a GitHub repo
2. Go to https://railway.app and create a new project
3. Connect your GitHub repo
4. Add environment variable: `ANTHROPIC_API_KEY` = your key
5. Railway auto-detects the Procfile and deploys
6. Your app gets a public URL instantly

## Deploy to Render (Also Free)

1. Push to GitHub
2. Go to https://render.com → New Web Service
3. Connect your repo
4. Set build command: `pip install -r requirements.txt`
5. Set start command: `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120`
6. Add env var: `ANTHROPIC_API_KEY`
7. Deploy

## Deploy to Heroku

```bash
heroku create your-style-app-name
heroku config:set ANTHROPIC_API_KEY=sk-ant-your-key-here
git push heroku main
heroku open
```

---

## Project Structure

```
style-app/
├── app.py              # Flask backend + Anthropic API proxy
├── templates/
│   └── index.html      # Frontend (upload form + results UI)
├── uploads/            # Temp storage (auto-cleaned after each request)
├── requirements.txt
├── Procfile            # For Railway/Render/Heroku
├── .env.example
└── .gitignore
```

## Notes

- Images are processed server-side and deleted immediately after the API call
- Max 10 Instagram photos + 10 closet photos per request
- Max file size: 32MB total
- Generation takes 20–60 seconds depending on number of photos
- Requires an Anthropic API key (claude-opus-4-5 model)
