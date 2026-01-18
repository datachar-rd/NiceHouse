#!/bin/bash

# NiceHouse RD API - Development Runner Script
# Comprehensive development environment setup and management

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Default values
ENVIRONMENT="development"
PORT="8000"
RELOAD="true"
WORKERS="1"

print_banner() {
    echo -e "${BLUE}"
    echo "╔══════════════════════════════════════════════════════════════════════════════╗"
    echo "║                        🏠 NiceHouse RD API Development                      ║"
    echo "║                     FastAPI Backend with Dominican Features                  ║"
    echo "╚══════════════════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

print_help() {
    cat << EOF
Usage: $0 [COMMAND] [OPTIONS]

Commands:
    start           Start the development server
    docker          Start with Docker Compose
    test            Run tests
    lint            Run code quality checks
    format          Format code with black/isort
    db:init         Initialize database
    db:migrate      Run database migrations
    db:reset        Reset database (destructive)
    db:seed         Seed database with sample data
    clean           Clean temporary files and caches
    install         Install dependencies
    help            Show this help message

Options:
    --port PORT     Port to run on (default: 8000)
    --host HOST     Host to bind to (default: 0.0.0.0)
    --workers N     Number of workers (default: 1)
    --env ENV       Environment (development|staging|production)

Examples:
    $0 start                    # Start development server
    $0 start --port 3001        # Start on port 3001
    $0 docker                   # Start with Docker Compose
    $0 test                     # Run test suite
    $0 lint                     # Check code quality
    $0 db:migrate              # Run database migrations
EOF
}

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
    exit 1
}

check_requirements() {
    log "Checking requirements..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        error "Python 3 is required but not installed"
    fi
    
    # Check Poetry
    if ! command -v poetry &> /dev/null; then
        warn "Poetry not found. Install it from https://python-poetry.org/"
        if command -v pip3 &> /dev/null; then
            log "Installing Poetry via pip..."
            pip3 install poetry
        else
            error "Please install Poetry to manage dependencies"
        fi
    fi
    
    log "Requirements check passed ✓"
}

install_dependencies() {
    log "Installing dependencies..."
    cd "$PROJECT_DIR"
    
    if [ ! -f "pyproject.toml" ]; then
        error "pyproject.toml not found. Are you in the right directory?"
    fi
    
    poetry install --with dev
    log "Dependencies installed ✓"
}

setup_environment() {
    log "Setting up environment..."
    cd "$PROJECT_DIR"
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            log "Creating .env from .env.example"
            cp .env.example .env
            warn "Please update .env with your actual configuration"
        else
            warn ".env file not found. Creating basic .env file"
            cat > .env << EOF
ENVIRONMENT=development
DEBUG=true
DB_HOST=localhost
DB_PORT=5432
DB_NAME=nicehouse
DB_USER=postgres
DB_PASSWORD=postgres
SECURITY_SECRET_KEY=dev-secret-key-change-in-production
AWS_S3_BUCKET=nicehouse-images
EOF
        fi
    fi
    
    log "Environment setup complete ✓"
}

start_server() {
    local host="0.0.0.0"
    local port="$PORT"
    local reload_flag=""
    
    if [ "$RELOAD" = "true" ]; then
        reload_flag="--reload"
    fi
    
    log "Starting FastAPI development server..."
    log "Environment: $ENVIRONMENT"
    log "Host: $host"
    log "Port: $port"
    log "Reload: $RELOAD"
    
    cd "$PROJECT_DIR"
    
    # Ensure we're in the poetry environment
    if [ "$WORKERS" = "1" ]; then
        poetry run uvicorn app.main:app \
            --host "$host" \
            --port "$port" \
            $reload_flag \
            --log-level info \
            --access-log
    else
        poetry run gunicorn app.main:app \
            -w "$WORKERS" \
            -k uvicorn.workers.UvicornWorker \
            --bind "$host:$port" \
            --access-logfile - \
            --error-logfile - \
            --log-level info
    fi
}

start_docker() {
    log "Starting development environment with Docker Compose..."
    cd "$PROJECT_DIR"
    
    if [ ! -f "docker-compose.dev.yml" ]; then
        error "docker-compose.dev.yml not found"
    fi
    
    # Build and start services
    docker-compose -f docker-compose.dev.yml up --build -d
    
    log "Services starting..."
    log "API will be available at: http://localhost:8000"
    log "Adminer (DB): http://localhost:8080"
    log "MinIO Console: http://localhost:9001"
    
    # Wait for API to be healthy
    log "Waiting for API to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null; then
            log "API is ready! ✓"
            break
        fi
        sleep 2
        if [ $i -eq 30 ]; then
            warn "API health check timeout. Check logs: docker-compose -f docker-compose.dev.yml logs api"
        fi
    done
    
    # Show logs
    docker-compose -f docker-compose.dev.yml logs -f api
}

run_tests() {
    log "Running test suite..."
    cd "$PROJECT_DIR"
    
    # Check if pytest is available
    if ! poetry run python -c "import pytest" &> /dev/null; then
        error "pytest not available. Run '$0 install' first"
    fi
    
    # Run tests with coverage
    poetry run pytest \
        -v \
        --cov=app \
        --cov-report=term-missing \
        --cov-report=html \
        --cov-fail-under=80
    
    log "Tests completed ✓"
    log "Coverage report available in htmlcov/index.html"
}

run_lint() {
    log "Running code quality checks..."
    cd "$PROJECT_DIR"
    
    log "Running mypy type checking..."
    poetry run mypy app/ || warn "Type checking found issues"
    
    log "Running flake8 linting..."
    poetry run flake8 app/ || warn "Linting found issues"
    
    log "Running bandit security check..."
    poetry run bandit -r app/ || warn "Security issues found"
    
    log "Code quality checks completed ✓"
}

format_code() {
    log "Formatting code..."
    cd "$PROJECT_DIR"
    
    log "Running isort import sorting..."
    poetry run isort app/
    
    log "Running black code formatting..."
    poetry run black app/
    
    log "Code formatting completed ✓"
}

init_database() {
    log "Initializing database..."
    cd "$PROJECT_DIR"
    
    # Create initial migration
    if [ ! -d "alembic/versions" ] || [ -z "$(ls -A alembic/versions)" ]; then
        log "Creating initial migration..."
        poetry run alembic revision --autogenerate -m "Initial migration"
    fi
    
    # Run migrations
    log "Running database migrations..."
    poetry run alembic upgrade head
    
    log "Database initialized ✓"
}

run_migrations() {
    log "Running database migrations..."
    cd "$PROJECT_DIR"
    
    poetry run alembic upgrade head
    log "Migrations completed ✓"
}

reset_database() {
    warn "This will destroy all database data!"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log "Database reset cancelled"
        return 0
    fi
    
    log "Resetting database..."
    cd "$PROJECT_DIR"
    
    # Drop all tables
    poetry run alembic downgrade base
    
    # Run migrations again
    poetry run alembic upgrade head
    
    log "Database reset completed ✓"
}

seed_database() {
    log "Seeding database with sample data..."
    cd "$PROJECT_DIR"
    
    # TODO: Implement database seeding script
    warn "Database seeding not yet implemented"
    log "Database seeding completed ✓"
}

clean_project() {
    log "Cleaning temporary files and caches..."
    cd "$PROJECT_DIR"
    
    # Python cache
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    find . -type f -name "*.pyo" -delete 2>/dev/null || true
    
    # Test and coverage artifacts
    rm -rf .pytest_cache/ htmlcov/ .coverage
    
    # Build artifacts
    rm -rf build/ dist/ *.egg-info/
    
    # Logs
    rm -rf logs/ *.log
    
    log "Cleanup completed ✓"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --port)
            PORT="$2"
            shift 2
            ;;
        --host)
            HOST="$2"
            shift 2
            ;;
        --workers)
            WORKERS="$2"
            shift 2
            ;;
        --env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --no-reload)
            RELOAD="false"
            shift
            ;;
        *)
            break
            ;;
    esac
done

# Main command handling
case "${1:-start}" in
    start)
        print_banner
        check_requirements
        setup_environment
        start_server
        ;;
    docker)
        print_banner
        start_docker
        ;;
    test)
        check_requirements
        run_tests
        ;;
    lint)
        check_requirements
        run_lint
        ;;
    format)
        check_requirements
        format_code
        ;;
    db:init)
        check_requirements
        setup_environment
        init_database
        ;;
    db:migrate)
        check_requirements
        setup_environment
        run_migrations
        ;;
    db:reset)
        check_requirements
        setup_environment
        reset_database
        ;;
    db:seed)
        check_requirements
        setup_environment
        seed_database
        ;;
    install)
        check_requirements
        install_dependencies
        ;;
    clean)
        clean_project
        ;;
    help)
        print_help
        ;;
    *)
        error "Unknown command: $1. Use '$0 help' for available commands."
        ;;
esac