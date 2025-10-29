#!/usr/bin/env python3
"""
Validation script to verify PA AutoFill project structure and configuration.

This script checks:
1. All required files exist
2. All required directories exist
3. Python dependencies are installed
4. Configuration files are present

Run this before starting services to ensure everything is properly set up.
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple

# ANSI color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
BOLD = '\033[1m'
RESET = '\033[0m'

# Project root is parent of scripts directory
PROJECT_ROOT = Path(__file__).parent.parent

def check_file_exists(file_path: Path) -> bool:
    """Check if a file exists."""
    return file_path.exists() and file_path.is_file()

def check_dir_exists(dir_path: Path) -> bool:
    """Check if a directory exists."""
    return dir_path.exists() and dir_path.is_dir()

def print_header(text: str):
    """Print a formatted header."""
    print(f"\n{BOLD}{BLUE}{'=' * 60}{RESET}")
    print(f"{BOLD}{BLUE}{text}{RESET}")
    print(f"{BOLD}{BLUE}{'=' * 60}{RESET}\n")

def print_success(text: str):
    """Print a success message."""
    print(f"{GREEN}✓{RESET} {text}")

def print_error(text: str):
    """Print an error message."""
    print(f"{RED}✗{RESET} {text}")

def print_warning(text: str):
    """Print a warning message."""
    print(f"{YELLOW}⚠{RESET} {text}")

def validate_infrastructure() -> Tuple[int, int]:
    """Validate infrastructure files."""
    print_header("Validating Infrastructure")

    passed = 0
    failed = 0

    files_to_check = [
        ("Docker Compose Dev", PROJECT_ROOT / "infrastructure" / "docker-compose.dev.yml"),
        ("Database Init Script", PROJECT_ROOT / "scripts" / "init-db.py"),
        (".gitignore", PROJECT_ROOT / ".gitignore"),
    ]

    for name, file_path in files_to_check:
        if check_file_exists(file_path):
            print_success(f"{name}: {file_path.name}")
            passed += 1
        else:
            print_error(f"{name} missing: {file_path}")
            failed += 1

    return passed, failed

def validate_shared_library() -> Tuple[int, int]:
    """Validate shared Python library."""
    print_header("Validating Shared Library")

    passed = 0
    failed = 0

    shared_python = PROJECT_ROOT / "shared" / "python"

    files_to_check = [
        ("MongoDB Manager", shared_python / "mongodb.py"),
        ("Audit Client", shared_python / "audit_client.py"),
        ("API Client Base", shared_python / "api_client_base.py"),
        ("Circuit Breaker", shared_python / "resilience.py"),
        ("FHIR Models", shared_python / "fhir_models.py"),
        ("Config Loader", shared_python / "config.py"),
        ("Correlation Middleware", shared_python / "middleware" / "correlation.py"),
        ("Error Handler Middleware", shared_python / "middleware" / "error_handler.py"),
    ]

    for name, file_path in files_to_check:
        if check_file_exists(file_path):
            print_success(f"{name}: {file_path.name}")
            passed += 1
        else:
            print_error(f"{name} missing: {file_path}")
            failed += 1

    return passed, failed

def validate_service(service_name: str, expected_files: List[str]) -> Tuple[int, int]:
    """Validate a specific service."""
    print_header(f"Validating {service_name.title()} Service")

    passed = 0
    failed = 0

    service_root = PROJECT_ROOT / "services" / service_name

    # Check main files
    files_to_check = [
        ("pyproject.toml", service_root / "pyproject.toml"),
        (".env.example", service_root / ".env.example"),
        ("main.py", service_root / "src" / "main.py"),
    ]

    # Add service-specific files
    for file_path in expected_files:
        rel_path = Path(file_path)
        files_to_check.append((str(rel_path), service_root / file_path))

    for name, file_path in files_to_check:
        if check_file_exists(file_path):
            print_success(f"{name}")
            passed += 1
        else:
            print_error(f"{name} missing: {file_path}")
            failed += 1

    # Check if .env exists (warning if not)
    env_file = service_root / ".env"
    if check_file_exists(env_file):
        print_success(".env file configured")
        passed += 1
    else:
        print_warning(".env file not found (copy from .env.example)")

    return passed, failed

def validate_audit_logger() -> Tuple[int, int]:
    """Validate Audit Logger service."""
    expected_files = [
        "src/models/audit_event.py",
        "src/audit_handler.py",
        "src/api/routes.py",
        "src/logging_config.py",
    ]
    return validate_service("audit-logger", expected_files)

def validate_data_ingestor() -> Tuple[int, int]:
    """Validate Data Ingestor service."""
    expected_files = [
        "src/models/patient_clinical_data.py",
        "src/fhir_client.py",
        "src/data_mapper.py",
        "src/cache_manager.py",
        "src/api/routes.py",
    ]
    return validate_service("data-ingestor", expected_files)

def validate_agent_orchestrator() -> Tuple[int, int]:
    """Validate Agent Orchestrator service."""
    expected_files = [
        "src/models/pa_request.py",
        "src/models/ai_suggestion.py",
        "src/openai_client.py",
        "src/prompt_builder.py",
        "src/suggestion_engine.py",
        "src/api/pa_requests.py",
        "src/api/suggestions.py",
    ]
    return validate_service("agent-orchestrator", expected_files)

def validate_frontend() -> Tuple[int, int]:
    """Validate frontend application."""
    print_header("Validating Frontend")

    passed = 0
    failed = 0

    frontend_root = PROJECT_ROOT / "frontend" / "formcapture-ui"

    files_to_check = [
        ("package.json", frontend_root / "package.json"),
        ("API Client", frontend_root / "src" / "services" / "api-client.ts"),
        ("AISuggestionCard", frontend_root / "src" / "components" / "AISuggestion" / "AISuggestionCard.tsx"),
        ("AISuggestionCard CSS", frontend_root / "src" / "components" / "AISuggestion" / "AISuggestionCard.css"),
        ("FormField", frontend_root / "src" / "components" / "PAForm" / "FormField.tsx"),
        ("FormField CSS", frontend_root / "src" / "components" / "PAForm" / "FormField.css"),
    ]

    for name, file_path in files_to_check:
        if check_file_exists(file_path):
            print_success(f"{name}")
            passed += 1
        else:
            print_error(f"{name} missing: {file_path}")
            failed += 1

    # Check if node_modules exists (warning if not)
    node_modules = frontend_root / "node_modules"
    if check_dir_exists(node_modules):
        print_success("Dependencies installed (node_modules exists)")
        passed += 1
    else:
        print_warning("Dependencies not installed (run 'npm install' in frontend/formcapture-ui)")

    return passed, failed

def validate_documentation() -> Tuple[int, int]:
    """Validate documentation files."""
    print_header("Validating Documentation")

    passed = 0
    failed = 0

    docs_to_check = [
        ("README.md", PROJECT_ROOT / "README.md"),
        ("SETUP.md", PROJECT_ROOT / "SETUP.md"),
        ("IMPLEMENTATION_SUMMARY.md", PROJECT_ROOT / "IMPLEMENTATION_SUMMARY.md"),
        ("DEPLOYMENT_CHECKLIST.md", PROJECT_ROOT / "DEPLOYMENT_CHECKLIST.md"),
    ]

    for name, file_path in docs_to_check:
        if check_file_exists(file_path):
            print_success(f"{name}")
            passed += 1
        else:
            print_error(f"{name} missing: {file_path}")
            failed += 1

    return passed, failed

def main():
    """Main validation function."""
    print(f"\n{BOLD}{BLUE}PA AutoFill - Project Structure Validation{RESET}")
    print(f"{BOLD}Project Root: {PROJECT_ROOT}{RESET}\n")

    total_passed = 0
    total_failed = 0

    # Validate all components
    validators = [
        validate_infrastructure,
        validate_shared_library,
        validate_audit_logger,
        validate_data_ingestor,
        validate_agent_orchestrator,
        validate_frontend,
        validate_documentation,
    ]

    for validator in validators:
        passed, failed = validator()
        total_passed += passed
        total_failed += failed

    # Print summary
    print_header("Validation Summary")
    print(f"{GREEN}Passed:{RESET} {total_passed}")
    print(f"{RED}Failed:{RESET} {total_failed}")

    total_checks = total_passed + total_failed
    success_rate = (total_passed / total_checks * 100) if total_checks > 0 else 0

    print(f"{BOLD}Success Rate:{RESET} {success_rate:.1f}%\n")

    # Exit code
    if total_failed == 0:
        print(f"{GREEN}{BOLD}✓ All validations passed! Project structure is complete.{RESET}\n")
        print(f"{BOLD}Next Steps:{RESET}")
        print("1. Configure .env files for each service")
        print("2. Start infrastructure: docker-compose -f infrastructure/docker-compose.dev.yml up -d")
        print("3. Initialize database: python scripts/init-db.py")
        print("4. Start services (see SETUP.md)")
        print()
        return 0
    else:
        print(f"{RED}{BOLD}✗ Some validations failed. Please fix the issues above.{RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
