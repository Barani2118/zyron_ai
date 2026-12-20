#!/bin/sh
# Mac / Linux setup:  sh scripts/setup.sh
set -e
cd "$(dirname "$0")/.."
echo "1/4 Creating the virtual environment..."
python3 -m venv venv
echo "2/4 Installing packages (needs internet)..."
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r backend/requirements.txt
echo "3/4 Creating .env..."
if [ ! -f .env ]; then
  cp .env.example .env
  KEY=$(./venv/bin/python -c "import secrets; print(secrets.token_hex(32))")
  sed -i.bak "s/^SECRET_KEY=.*/SECRET_KEY=$KEY/" .env && rm -f .env.bak
  echo "   .env created with a new SECRET_KEY. Open it and add your GEMINI_API_KEY."
fi
echo "4/4 Checking tools..."
./venv/bin/python scripts/check_tools.py
echo "Done. Start it with:  . venv/bin/activate && python backend/wsgi.py"
