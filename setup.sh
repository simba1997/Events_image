#!/bin/bash

echo "=========================================="
echo "Wedding Photography Platform Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || { echo "Error: Python 3 is not installed"; exit 1; }
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv || { echo "Error: Failed to create virtual environment"; exit 1; }
echo "✓ Virtual environment created"
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate || . venv/Scripts/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt || { echo "Error: Failed to install dependencies"; exit 1; }
echo "✓ Dependencies installed"
echo ""

# Create .env if not exists
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "✓ .env file created"
else
    echo "✓ .env file already exists"
fi
echo ""

# Create uploads directory
echo "Creating uploads directory..."
mkdir -p uploads
echo "✓ Uploads directory created"
echo ""

# Seed database
echo "Seeding database with test data..."
python seed_data.py << EOF
yes
EOF
echo "✓ Database seeded"
echo ""

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To start the server:"
echo "  source venv/bin/activate  # or . venv/Scripts/activate on Windows"
echo "  uvicorn app.main:app --reload"
echo ""
echo "Then visit: http://localhost:8000/docs"
echo ""
