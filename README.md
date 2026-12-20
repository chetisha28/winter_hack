# SplitMate — Share. Track. Settle.

A full-stack group expense splitting and smart settlement web application built with **React + Vite + Tailwind CSS** and **FastAPI + PostgreSQL + Upstash Redis**.

---

## Key Features

- **Authentication & Security**
  - Email + Password Sign Up / Login with JWT authentication
  - **Passwordless OTP Login**, **Email Verification OTP** on Sign Up, and **Forgot Password OTP** (stored in **Upstash Redis** with 5-minute TTL, delivered via **Brevo**)
  - Account Deletion that removes group memberships while preserving historical transactions
- **Smart Group Management**
  - Create groups, view real-time balances, and invite members via email
  - **Pending Invite Flow**: Unregistered users receive an invite link, verify via OTP, and automatically join the group upon Sign Up
- **Expense Tracking & Splitting**
  - **Equal Split** & **Custom Split** calculators
  - Real-time group activity feeds and automated email notifications on new splits
- **Settlements & Payment Proof**
  - Debt-minimized **Suggested Transfers**
  - Role-based workflow: Payer marks **Done (Mark Paid)** → Receiver **Confirms Received** or **Asks for Screenshot**
  - **Payment Screenshot Proof** uploaded to **Cloudinary** (with local fallback) and viewable in-app
- **Notifications & UI**
  - Per-user **RBAC Notification Bell** with unread badges and **Mark all read**
  - Warm Ivory Light Mode & Obsidian-Emerald Dark Mode
  - Responsive desktop sidebar + mobile bottom navigation

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19, Vite 6, Tailwind CSS v4, React Router v7, Lucide Icons |
| **Backend** | FastAPI, SQLAlchemy, Alembic, Pydantic v2, Python 3.12 |
| **Database** | PostgreSQL (AWS RDS) |
| **Cache / OTP / State** | Upstash Redis (REST API) |
| **Media Storage** | Cloudinary |
| **Email Delivery** | Brevo SMTP API |
| **Deployment** | Vercel (Frontend), Render / Docker (Backend) |

---

## Project Structure

```text
winter_hack/
├── backend/
│   ├── app/
│   │   ├── routers/         # auth, groups, expenses, settlements, dashboard
│   │   ├── services/        # otp, redis, email, settlement logic
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── alembic/             # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # API client & helpers
│   │   ├── components/      # AppLayout, Logo
│   │   ├── context/         # AuthContext, ThemeContext
│   │   └── pages/           # Landing, Auth, Dashboard, Groups, AddExpense, Settlements, Profile
│   ├── vercel.json
│   └── package.json
└── Dockerfile
```

---

## Local Development

### 1. Backend
```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5174`

### 3. Docker
```bash
docker build -t splitmate-app:v1 .
docker run --rm --env-file backend/.env -p 8000:8000 splitmate-app:v1
```
