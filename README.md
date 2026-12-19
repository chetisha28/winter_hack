# SplitMate

SplitMate is a full-stack group expense sharing and settlement application built to track shared bills, split costs cleanly, and settle balances with minimal transfers.

## Tech Stack

### Frontend (`frontend/`)
- **React 19** + **Vite**
- **React Router** (`react-router-dom` v7)
- **Tailwind CSS** v4 (`@tailwindcss/vite`)
- **Lucide React** icons

### Backend (`backend/`)
- **FastAPI** (`/api/v1`)
- **PostgreSQL** (AWS RDS) via synchronous **SQLAlchemy 2.x** + **psycopg v3**
- **Alembic** for database migrations
- **Pydantic v2** & **Pydantic Settings**
- **python-jose** (JWT) + **passlib[argon2]** (Argon2 password hashing)
- **pytest** + **httpx2** for API tests

---

## Project Structure

```text
winter_hack/
├── README.md
├── frontend/
└── backend/
    ├── app/
    │   ├── main.py
    │   ├── database.py
    │   ├── config.py
    │   ├── models.py
    │   ├── schemas.py
    │   ├── routers/
    │   │   ├── auth.py
    │   │   ├── groups.py
    │   │   ├── expenses.py
    │   │   ├── settlements.py
    │   │   └── dashboard.py
    │   └── services/
    │       └── settlement.py
    ├── alembic/
    ├── tests/
    ├── requirements.txt
    ├── .env
    ├── .env.example
    └── .gitignore
```

---

## Getting Started

### 1. Frontend Setup (`http://localhost:5173`)

```bash
cd frontend
npm install
npm run dev
```

### 2. Backend Setup (`http://localhost:8000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and set your PostgreSQL `DATABASE_URL` and `JWT_SECRET_KEY`:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
DB_SSLMODE=require
JWT_SECRET_KEY=your_long_random_secret
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

Run migrations and start the backend from `backend/`:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```

Health Check: `GET http://localhost:8000/api/v1/health`

Run tests from `backend/`:

```powershell
.\.venv\Scripts\pytest.exe -v
```
---

### 3. Single-Container Docker Build (Backend + Frontend)

Build the image from the repository root (`winter_hack/`):

```bash
docker build -t splitmate .
```

Run migrations (if needed) and start the app on port `8000` (passing your runtime secrets via `--env-file`):

```bash
docker run --rm --env-file backend/.env splitmate alembic upgrade head
docker run -d --name splitmate-app -p 8000:8000 --env-file backend/.env splitmate
```

Once running, open `http://localhost:8000` for the React app and `http://localhost:8000/api/v1/health` for the API.

---

### 3. Single-Container Docker Build (Backend + Frontend)

Build the image from the repository root (`winter_hack/`):

```bash
docker build -t splitmate .
```

Run migrations (if needed) and start the app on port `8000` (passing your runtime secrets via `--env-file`):

```bash
docker run --rm --env-file backend/.env splitmate alembic upgrade head
docker run -d --name splitmate-app -p 8000:8000 --env-file backend/.env splitmate
```

Once running, open `http://localhost:8000` for the React app and `http://localhost:8000/api/v1/health` for the API.
