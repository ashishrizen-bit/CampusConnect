# CampusConnect

CampusConnect is a Flask API backed by Supabase.

## Run locally

From the project root:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and fill in the values.

Start the API:

```powershell
python app.py
```

The API is available at `http://127.0.0.1:5000`.

## API endpoints

- `GET /api/events`
- `GET /api/events/<event_id>`
- `POST /api/registrations`
- `GET /api/me/registrations?user_id=<user_id>`
- `GET /api/events/<event_id>/registrations`

## Deploy to Render

1. Push this project to GitHub.
2. In Render, create a **Blueprint** from the repository, or create a Web Service manually.
3. Render will use `render.yaml` and install `backend/requirements.txt`.
4. Add `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` as Render environment variables.
5. The production start command is:

```text
gunicorn --chdir backend --bind 0.0.0.0:$PORT app:app
```

Do not commit `backend/.env`; it is excluded by `.gitignore`.

