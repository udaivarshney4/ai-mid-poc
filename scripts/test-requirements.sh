#!/bin/bash

# PA AutoFill - Requirements Testing Script
# Tests if all Python dependencies are properly specified

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BOLD}${BLUE}PA AutoFill - Requirements Testing${NC}\n"

# Get project root
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$PROJECT_ROOT"

# Check Python version
echo -e "${BOLD}1. Checking Python Version${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "Python version: $PYTHON_VERSION"

MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 11 ]; then
    echo -e "${GREEN}✓ Python 3.11+ detected${NC}\n"
    PYTHON_OK=1
else
    echo -e "${YELLOW}⚠ Python 3.11+ required (found $PYTHON_VERSION)${NC}"
    echo -e "${YELLOW}  Services may not work with older Python versions${NC}\n"
    PYTHON_OK=0
fi

# Check requirements files exist
echo -e "${BOLD}2. Checking Requirements Files${NC}"

FILES=(
    "requirements.txt"
    "services/audit-logger/requirements.txt"
    "services/data-ingestor/requirements.txt"
    "services/agent-orchestrator/requirements.txt"
)

ALL_EXIST=1
for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        LINES=$(wc -l < "$file" | tr -d ' ')
        echo -e "${GREEN}✓${NC} $file ($LINES lines)"
    else
        echo -e "${RED}✗${NC} $file (missing)"
        ALL_EXIST=0
    fi
done
echo ""

# Validate requirements format
echo -e "${BOLD}3. Validating Requirements Format${NC}"

validate_file() {
    local file=$1
    local name=$2

    if [ ! -f "$file" ]; then
        echo -e "${RED}✗${NC} $name: File not found"
        return 1
    fi

    # Count valid package lines (ignore comments and empty lines)
    local valid=$(grep -E "^[a-zA-Z0-9_-]+[=<>]+" "$file" | wc -l | tr -d ' ')
    local total=$(grep -v '^#' "$file" | grep -v '^$' | wc -l | tr -d ' ')

    if [ "$valid" -eq "$total" ] && [ "$valid" -gt 0 ]; then
        echo -e "${GREEN}✓${NC} $name: $valid packages properly formatted"
        return 0
    else
        echo -e "${RED}✗${NC} $name: Format issues detected"
        return 1
    fi
}

validate_file "requirements.txt" "Root requirements"
validate_file "services/audit-logger/requirements.txt" "Audit Logger"
validate_file "services/data-ingestor/requirements.txt" "Data Ingestor"
validate_file "services/agent-orchestrator/requirements.txt" "Agent Orchestrator"
echo ""

# Check for common packages
echo -e "${BOLD}4. Checking Core Packages${NC}"

check_package() {
    local file=$1
    local package=$2

    if grep -q "^${package}" "$file" 2>/dev/null; then
        echo -e "${GREEN}✓${NC} $package"
        return 0
    else
        echo -e "${RED}✗${NC} $package (missing)"
        return 1
    fi
}

echo "Audit Logger:"
check_package "services/audit-logger/requirements.txt" "fastapi"
check_package "services/audit-logger/requirements.txt" "pymongo"
check_package "services/audit-logger/requirements.txt" "uvicorn"
echo ""

echo "Data Ingestor:"
check_package "services/data-ingestor/requirements.txt" "fastapi"
check_package "services/data-ingestor/requirements.txt" "redis"
check_package "services/data-ingestor/requirements.txt" "httpx"
echo ""

echo "Agent Orchestrator:"
check_package "services/agent-orchestrator/requirements.txt" "fastapi"
check_package "services/agent-orchestrator/requirements.txt" "openai"
check_package "services/agent-orchestrator/requirements.txt" "pymongo"
echo ""

# Test imports (only if Python 3.11+)
if [ "$PYTHON_OK" -eq 1 ]; then
    echo -e "${BOLD}5. Testing Python Imports (Optional)${NC}"
    echo "Note: This will fail if packages are not installed"
    echo ""

    # Test if packages can be imported (won't install, just check)
    test_import() {
        local package=$1
        local import_name=$2

        if python3 -c "import ${import_name}" 2>/dev/null; then
            echo -e "${GREEN}✓${NC} ${package} importable"
            return 0
        else
            echo -e "${YELLOW}⚠${NC} ${package} not installed (expected)"
            return 1
        fi
    }

    test_import "fastapi" "fastapi"
    test_import "pydantic" "pydantic"
    test_import "pymongo" "pymongo"
    test_import "redis" "redis"
    test_import "openai" "openai"
    echo ""
fi

# Summary
echo -e "${BOLD}6. Summary${NC}"

if [ "$ALL_EXIST" -eq 1 ]; then
    echo -e "${GREEN}✓${NC} All requirements files exist"
else
    echo -e "${RED}✗${NC} Some requirements files missing"
fi

if [ "$PYTHON_OK" -eq 1 ]; then
    echo -e "${GREEN}✓${NC} Python version compatible"
else
    echo -e "${YELLOW}⚠${NC} Python version may be incompatible"
fi

echo ""
echo -e "${BOLD}Next Steps:${NC}"
echo "1. Install dependencies: pip install -r services/audit-logger/requirements.txt"
echo "2. Or use Poetry: cd services/audit-logger && poetry install"
echo "3. Test service startup: cd services/audit-logger/src && python main.py"
echo ""

# List all unique packages
echo -e "${BOLD}All Unique Packages:${NC}"
cat requirements.txt | grep -E "^[a-zA-Z0-9_-]+[=<>]+" | cut -d'=' -f1 | cut -d'[' -f1 | sort -u | nl
echo ""

echo -e "${GREEN}${BOLD}Requirements testing complete!${NC}"
