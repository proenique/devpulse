mkdir -p devpulse/frontend/src devpulse/backend/templates devpulse/backend/static/js
cd devpulse

# 1. Python & Django setup (lightweight)
python3 -m venv .venv
source .venv/bin/activate
pip install django

django-admin startproject config backend
cd backend
python manage.py startapp tracker
cd ..

# 2. TypeScript setup (no heavy bundlers)
npm init -y
npm install -D typescript
