# Playto Pay KYC Onboarding

Complete Django REST Framework + React onboarding system for merchant KYC review.

## Backend

```bash
pip install -r requirements.txt
cd backend
python manage.py migrate
python manage.py seed
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/v1/`.

Seeded users:

- `merchant1` / `password123` - draft submission
- `merchant2` / `password123` - under review submission with breached SLA
- `reviewer1` / `password123` - reviewer account

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite app defaults to `http://127.0.0.1:5173/`.

## Tests

```bash
cd backend
python manage.py test
```
