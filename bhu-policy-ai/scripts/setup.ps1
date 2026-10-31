# BhuPolicy AI Setup Script for Windows
# Run this script in PowerShell as Administrator

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  BhuPolicy AI - Setup Script" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Check prerequisites
Write-Host "[1/7] Checking prerequisites..." -ForegroundColor Yellow

# Check Docker
try {
    $dockerVersion = docker --version
    Write-Host "  Docker: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Docker not found. Install Docker Desktop from https://www.docker.com/products/docker-desktop/" -ForegroundColor Red
    exit 1
}

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Host "  Node.js: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Node.js not found. Install from https://nodejs.org/" -ForegroundColor Red
    exit 1
}

# Check Python
try {
    $pythonVersion = python --version
    Write-Host "  Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Python not found. Install from https://www.python.org/" -ForegroundColor Red
    exit 1
}

# Check Ollama
try {
    $ollamaVersion = ollama --version
    Write-Host "  Ollama: $ollamaVersion" -ForegroundColor Green
} catch {
    Write-Host "  WARNING: Ollama not found. Install from https://ollama.com/" -ForegroundColor Yellow
    Write-Host "  AI features will not work without Ollama." -ForegroundColor Yellow
}

Write-Host ""

# Copy .env
Write-Host "[2/7] Setting up environment configuration..." -ForegroundColor Yellow
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$projectRoot\.env")) {
    Copy-Item "$projectRoot\.env.example" "$projectRoot\.env"
    Write-Host "  Created .env from .env.example" -ForegroundColor Green
    Write-Host "  IMPORTANT: Edit .env and set a secure JWT_SECRET!" -ForegroundColor Yellow
} else {
    Write-Host "  .env already exists, skipping" -ForegroundColor Green
}

# Start database
Write-Host ""
Write-Host "[3/7] Starting PostgreSQL database with PostGIS and pgvector..." -ForegroundColor Yellow
Set-Location $projectRoot
docker compose up -d db
Write-Host "  Waiting for database to be ready..." -ForegroundColor Gray
Start-Sleep -Seconds 10

# Setup backend
Write-Host ""
Write-Host "[4/7] Setting up Python backend..." -ForegroundColor Yellow
Set-Location "$projectRoot\backend"

if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "  Created Python virtual environment" -ForegroundColor Green
}

& "venv\Scripts\Activate.ps1"
pip install -r requirements.txt --quiet
Write-Host "  Backend dependencies installed" -ForegroundColor Green

# Run migrations
Write-Host ""
Write-Host "[5/7] Running database migrations..." -ForegroundColor Yellow
alembic upgrade head
Write-Host "  Migrations applied" -ForegroundColor Green

# Setup frontend
Write-Host ""
Write-Host "[6/7] Setting up Next.js frontend..." -ForegroundColor Yellow
Set-Location "$projectRoot\frontend"
npm install
Write-Host "  Frontend dependencies installed" -ForegroundColor Green

# Pull AI models
Write-Host ""
Write-Host "[7/7] Pulling AI models with Ollama..." -ForegroundColor Yellow
try {
    ollama pull qwen3:4b
    Write-Host "  Downloaded qwen3:4b language model" -ForegroundColor Green
    ollama pull nomic-embed-text
    Write-Host "  Downloaded nomic-embed-text embedding model" -ForegroundColor Green
} catch {
    Write-Host "  WARNING: Could not pull models. Make sure Ollama is running." -ForegroundColor Yellow
    Write-Host "  Run these commands manually:" -ForegroundColor Yellow
    Write-Host "    ollama pull qwen3:4b" -ForegroundColor Gray
    Write-Host "    ollama pull nomic-embed-text" -ForegroundColor Gray
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To start the application:" -ForegroundColor White
Write-Host ""
Write-Host "  1. Start the database (if not running):" -ForegroundColor Gray
Write-Host "     docker compose up -d db" -ForegroundColor White
Write-Host ""
Write-Host "  2. Start the backend:" -ForegroundColor Gray
Write-Host "     cd backend" -ForegroundColor White
Write-Host "     venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "     uvicorn app.main:app --reload --port 8000" -ForegroundColor White
Write-Host ""
Write-Host "  3. Start the frontend:" -ForegroundColor Gray
Write-Host "     cd frontend" -ForegroundColor White
Write-Host "     npm run dev" -ForegroundColor White
Write-Host ""
Write-Host "  4. Open in browser:" -ForegroundColor Gray
Write-Host "     http://localhost:3000" -ForegroundColor White
Write-Host ""

