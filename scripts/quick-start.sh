#!/bin/bash

# PA AutoFill - Quick Start Script
# This script automates the setup process for local development

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Get project root (parent of scripts directory)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

echo -e "${BOLD}${BLUE}PA AutoFill - Quick Start${NC}"
echo -e "${BOLD}Project Root: ${PROJECT_ROOT}${NC}\n"

# Function to print step headers
print_step() {
    echo -e "\n${BOLD}${BLUE}==== $1 ====${NC}\n"
}

# Function to print success
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

# Function to print error
print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Function to print warning
print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Validate prerequisites
print_step "Step 1: Validating Prerequisites"

MISSING_DEPS=0

if command_exists python3; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_success "Python $PYTHON_VERSION installed"
else
    print_error "Python 3.11+ required but not found"
    MISSING_DEPS=1
fi

if command_exists docker; then
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    print_success "Docker $DOCKER_VERSION installed"
else
    print_error "Docker required but not found"
    MISSING_DEPS=1
fi

if command_exists docker-compose; then
    COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f4 | cut -d',' -f1)
    print_success "Docker Compose $COMPOSE_VERSION installed"
else
    print_error "Docker Compose required but not found"
    MISSING_DEPS=1
fi

if command_exists poetry; then
    POETRY_VERSION=$(poetry --version | cut -d' ' -f3)
    print_success "Poetry $POETRY_VERSION installed"
else
    print_error "Poetry required but not found"
    print_warning "Install with: curl -sSL https://install.python-poetry.org | python3 -"
    MISSING_DEPS=1
fi

if [ $MISSING_DEPS -eq 1 ]; then
    print_error "Missing prerequisites. Please install them first."
    exit 1
fi

# Validate project structure
print_step "Step 2: Validating Project Structure"

if python3 "$PROJECT_ROOT/scripts/validate-setup.py" > /dev/null 2>&1; then
    print_success "Project structure validated"
else
    print_error "Project structure validation failed"
    echo "Run: python3 scripts/validate-setup.py"
    exit 1
fi

# Start infrastructure
print_step "Step 3: Starting Infrastructure (MongoDB + Redis)"

cd "$PROJECT_ROOT/infrastructure"

if docker ps | grep -q aisys-mongodb && docker ps | grep -q aisys-redis; then
    print_success "Infrastructure already running"
else
    echo "Starting containers..."
    docker-compose -f docker-compose.dev.yml up -d

    # Wait for services to be ready
    echo "Waiting for MongoDB to be ready..."
    sleep 5

    if docker ps | grep -q aisys-mongodb; then
        print_success "MongoDB started"
    else
        print_error "MongoDB failed to start"
        exit 1
    fi

    if docker ps | grep -q aisys-redis; then
        print_success "Redis started"
    else
        print_error "Redis failed to start"
        exit 1
    fi
fi

# Initialize database
print_step "Step 4: Initializing Database"

cd "$PROJECT_ROOT"

if python3 scripts/init-db.py; then
    print_success "Database initialized"
else
    print_error "Database initialization failed"
    exit 1
fi

# Check .env files
print_step "Step 5: Checking Service Configuration"

SERVICES=("audit-logger" "data-ingestor" "agent-orchestrator")
MISSING_ENV=0

for service in "${SERVICES[@]}"; do
    ENV_FILE="$PROJECT_ROOT/services/$service/.env"
    ENV_EXAMPLE="$PROJECT_ROOT/services/$service/.env.example"

    if [ -f "$ENV_FILE" ]; then
        print_success "$service: .env configured"
    else
        print_warning "$service: .env not found"
        echo "  Creating from .env.example..."
        cp "$ENV_EXAMPLE" "$ENV_FILE"
        print_warning "  Please edit $ENV_FILE with your credentials"
        MISSING_ENV=1
    fi
done

if [ $MISSING_ENV -eq 1 ]; then
    echo ""
    print_warning "Configuration Required:"
    echo "  1. Edit services/data-ingestor/.env with Epic FHIR credentials"
    echo "  2. Edit services/agent-orchestrator/.env with Azure OpenAI credentials"
    echo "  3. Run this script again after configuration"
    exit 0
fi

# Install dependencies
print_step "Step 6: Installing Service Dependencies"

for service in "${SERVICES[@]}"; do
    echo "Installing $service dependencies..."
    cd "$PROJECT_ROOT/services/$service"

    if poetry install --no-interaction --quiet; then
        print_success "$service: dependencies installed"
    else
        print_error "$service: dependency installation failed"
        exit 1
    fi
done

# Create terminal launcher script
print_step "Step 7: Creating Service Launcher"

LAUNCHER_SCRIPT="$PROJECT_ROOT/scripts/start-services.sh"

cat > "$LAUNCHER_SCRIPT" << 'EOF'
#!/bin/bash

# PA AutoFill - Service Launcher
# Opens 3 terminal windows with services running

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

# Detect terminal emulator
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS - use Terminal.app
    osascript <<APPLESCRIPT
    tell application "Terminal"
        activate

        -- Audit Logger
        do script "cd '$PROJECT_ROOT/services/audit-logger/src' && poetry run python main.py"
        delay 2

        -- Data Ingestor
        do script "cd '$PROJECT_ROOT/services/data-ingestor/src' && poetry run python main.py"
        delay 2

        -- Agent Orchestrator
        do script "cd '$PROJECT_ROOT/services/agent-orchestrator/src' && poetry run python main.py"
    end tell
APPLESCRIPT

    echo "Services starting in Terminal windows..."

elif command -v gnome-terminal >/dev/null 2>&1; then
    # Linux with GNOME Terminal
    gnome-terminal --tab --title="Audit Logger" -- bash -c "cd '$PROJECT_ROOT/services/audit-logger/src' && poetry run python main.py; exec bash"
    gnome-terminal --tab --title="Data Ingestor" -- bash -c "cd '$PROJECT_ROOT/services/data-ingestor/src' && poetry run python main.py; exec bash"
    gnome-terminal --tab --title="Agent Orchestrator" -- bash -c "cd '$PROJECT_ROOT/services/agent-orchestrator/src' && poetry run python main.py; exec bash"

    echo "Services starting in GNOME Terminal tabs..."

else
    # Fallback - print manual commands
    echo "Could not detect terminal emulator."
    echo "Please run these commands in separate terminals:"
    echo ""
    echo "Terminal 1: cd '$PROJECT_ROOT/services/audit-logger/src' && poetry run python main.py"
    echo "Terminal 2: cd '$PROJECT_ROOT/services/data-ingestor/src' && poetry run python main.py"
    echo "Terminal 3: cd '$PROJECT_ROOT/services/agent-orchestrator/src' && poetry run python main.py"
fi
EOF

chmod +x "$LAUNCHER_SCRIPT"
print_success "Service launcher created: scripts/start-services.sh"

# Summary
print_step "Setup Complete!"

echo -e "${GREEN}${BOLD}✓ PA AutoFill is ready to run!${NC}\n"

echo "Next steps:"
echo "1. Start services:"
echo "   ${BLUE}./scripts/start-services.sh${NC}"
echo ""
echo "   Or manually in 3 terminals:"
echo "   ${BLUE}cd services/audit-logger/src && poetry run python main.py${NC}"
echo "   ${BLUE}cd services/data-ingestor/src && poetry run python main.py${NC}"
echo "   ${BLUE}cd services/agent-orchestrator/src && poetry run python main.py${NC}"
echo ""
echo "2. Verify health checks:"
echo "   ${BLUE}curl http://localhost:8003/health${NC}  # Audit Logger"
echo "   ${BLUE}curl http://localhost:8001/health${NC}  # Data Ingestor"
echo "   ${BLUE}curl http://localhost:8002/health${NC}  # Agent Orchestrator"
echo ""
echo "3. View API documentation:"
echo "   ${BLUE}http://localhost:8003/docs${NC}  # Audit Logger"
echo "   ${BLUE}http://localhost:8001/docs${NC}  # Data Ingestor"
echo "   ${BLUE}http://localhost:8002/docs${NC}  # Agent Orchestrator"
echo ""
echo "4. Follow SETUP.md for testing procedures"
echo ""

# Check if user wants to start services now
read -p "Start services now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    "$LAUNCHER_SCRIPT"
fi
