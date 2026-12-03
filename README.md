# CampusVoice

A student feedback and campus community platform built with Python Flask, HTML/CSS/JavaScript, Firebase Authentication, and Supabase PostgreSQL.

## Project Structure

```
Campusvoice/
├── app/
│   ├── __init__.py              # Flask app factory
│   ├── config.py                # Environment configuration
│   ├── routes/
│   │   ├── __init__.py
│   │   └── main.py              # Homepage (/) and health-check (/health) routes
│   ├── services/
│   │   ├── __init__.py
│   │   ├── firebase_service.py  # Firebase Admin SDK initialization & token verification
│   │   └── supabase_service.py  # Supabase client initialization
│   ├── static/
│   │   ├── css/style.css        # Frontend styles
│   │   └── js/main.js           # Frontend scripts
│   └── templates/
│       └── index.html           # Homepage template
├── app.py                       # Application entry point
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore                   # Git exclusions
└── README.md                    # Project documentation
```

## Local Setup

1. **Create and activate a virtual environment**

   On Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and fill in your values:
   ```powershell
   Copy-Item .env.example .env
   ```
   - Set `SECRET_KEY` to a random secret string.
   - Place your Firebase service account JSON file at `firebase-credentials.json` (or update `FIREBASE_CREDENTIALS_PATH`).
   - Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `DATABASE_URL` from your Supabase project settings.

4. **Run the Flask development server**
   ```powershell
   python app.py
   ```
   The app will be available at `http://127.0.0.1:5000`.

5. **Verify the health-check endpoint**
   Open `http://127.0.0.1:5000/health` in your browser or run:
   ```powershell
   curl http://127.0.0.1:5000/health
   ```
   Expected response:
   ```json
   {
     "status": "ok",
     "service": "campusvoice",
     "integrations": {
       "firebase_configured": false,
       "supabase_configured": false
     }
   }
   ```
