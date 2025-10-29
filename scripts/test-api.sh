#!/bin/bash

# PA AutoFill - API Testing Script
# Provides interactive menu for common API operations

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

# API endpoints
AUDIT_LOGGER_URL="http://localhost:8003"
DATA_INGESTOR_URL="http://localhost:8001"
AGENT_ORCHESTRATOR_URL="http://localhost:8002"

# Function to print colored output
print_header() {
    echo -e "\n${BOLD}${BLUE}$1${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Function to check service health
check_health() {
    local service_name=$1
    local url=$2

    if curl -s "$url/health" > /dev/null 2>&1; then
        print_success "$service_name is healthy"
        return 0
    else
        print_error "$service_name is not responding"
        return 1
    fi
}

# Function to pretty print JSON
pretty_json() {
    if command -v jq >/dev/null 2>&1; then
        echo "$1" | jq '.'
    else
        echo "$1" | python3 -m json.tool 2>/dev/null || echo "$1"
    fi
}

# Test health checks
test_health_checks() {
    print_header "Testing Health Checks"

    check_health "Audit Logger" "$AUDIT_LOGGER_URL"
    check_health "Data Ingestor" "$DATA_INGESTOR_URL"
    check_health "Agent Orchestrator" "$AGENT_ORCHESTRATOR_URL"

    echo ""
}

# Create audit event
test_create_audit_event() {
    print_header "Creating Audit Event"

    RESPONSE=$(curl -s -X POST "$AUDIT_LOGGER_URL/v1/audit-events" \
        -H "Content-Type: application/json" \
        -d '{
            "eventType": "pa_created",
            "eventCategory": "modification",
            "severity": "info",
            "actor": {
                "userId": "PROV123",
                "userType": "provider",
                "ipAddress": "192.168.1.100",
                "userAgent": "test-script"
            },
            "resource": {
                "resourceType": "pa_request",
                "resourceId": "PA-TEST-001",
                "patientId": "MRN12345"
            },
            "action": "create",
            "outcome": "success",
            "correlationId": "test-corr-001",
            "sessionId": "test-session-001",
            "source": "test-script"
        }')

    if echo "$RESPONSE" | grep -q "eventId"; then
        print_success "Audit event created"
        pretty_json "$RESPONSE"
    else
        print_error "Failed to create audit event"
        echo "$RESPONSE"
    fi

    echo ""
}

# Query audit events
test_query_audit_events() {
    print_header "Querying Audit Events"

    RESPONSE=$(curl -s "$AUDIT_LOGGER_URL/v1/audit-events?patientId=MRN12345&limit=5")

    if echo "$RESPONSE" | grep -q "events"; then
        print_success "Retrieved audit events"
        pretty_json "$RESPONSE"
    else
        print_error "Failed to query audit events"
        echo "$RESPONSE"
    fi

    echo ""
}

# Create PA request
test_create_pa_request() {
    print_header "Creating PA Request"

    RESPONSE=$(curl -s -X POST "$AGENT_ORCHESTRATOR_URL/v1/pa-requests" \
        -H "Content-Type: application/json" \
        -d '{
            "patient": {
                "patientId": "MRN12345",
                "firstName": "John",
                "lastName": "Doe",
                "dateOfBirth": "1980-01-15",
                "gender": "male"
            },
            "provider": {
                "providerId": "PROV123",
                "npi": "1234567890",
                "firstName": "Jane",
                "lastName": "Smith",
                "specialty": "Endocrinology"
            },
            "medication": {
                "medicationName": "Ozempic",
                "ndc": "00169-4060-13",
                "dosage": "1mg",
                "frequency": "once weekly",
                "therapeuticArea": "glp1"
            },
            "payerId": "PAYER001",
            "payerName": "UnitedHealthcare",
            "formData": {
                "formTemplateId": "glp1-standard-v1",
                "formVersion": "1.0",
                "fields": [
                    {
                        "fieldId": "diagnosis_code",
                        "fieldName": "Primary Diagnosis Code",
                        "fieldType": "text",
                        "required": true,
                        "helpText": "ICD-10 code for primary diagnosis"
                    },
                    {
                        "fieldId": "a1c_value",
                        "fieldName": "Most Recent A1C",
                        "fieldType": "text",
                        "required": true,
                        "helpText": "Hemoglobin A1C percentage"
                    },
                    {
                        "fieldId": "bmi",
                        "fieldName": "Current BMI",
                        "fieldType": "number",
                        "required": true,
                        "helpText": "Body Mass Index"
                    }
                ],
                "completionPercentage": 0
            },
            "createdBy": "PROV123"
        }')

    if echo "$RESPONSE" | grep -q "requestId"; then
        print_success "PA request created"

        # Extract requestId
        REQUEST_ID=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['request']['requestId'])" 2>/dev/null || echo "")

        if [ -n "$REQUEST_ID" ]; then
            echo "Request ID: $REQUEST_ID"
            echo "$REQUEST_ID" > /tmp/pa_autofill_last_request_id.txt
            print_success "Request ID saved to /tmp/pa_autofill_last_request_id.txt"
        fi

        pretty_json "$RESPONSE"
    else
        print_error "Failed to create PA request"
        echo "$RESPONSE"
    fi

    echo ""
}

# Get PA request
test_get_pa_request() {
    print_header "Getting PA Request"

    # Try to get request ID from file or ask user
    if [ -f /tmp/pa_autofill_last_request_id.txt ]; then
        REQUEST_ID=$(cat /tmp/pa_autofill_last_request_id.txt)
        echo "Using saved request ID: $REQUEST_ID"
    else
        read -p "Enter PA Request ID: " REQUEST_ID
    fi

    if [ -z "$REQUEST_ID" ]; then
        print_error "No request ID provided"
        return
    fi

    RESPONSE=$(curl -s "$AGENT_ORCHESTRATOR_URL/v1/pa-requests/$REQUEST_ID")

    if echo "$RESPONSE" | grep -q "requestId"; then
        print_success "Retrieved PA request"
        pretty_json "$RESPONSE"
    else
        print_error "Failed to retrieve PA request"
        echo "$RESPONSE"
    fi

    echo ""
}

# Generate suggestions
test_generate_suggestions() {
    print_header "Generating AI Suggestions"

    # Try to get request ID from file or ask user
    if [ -f /tmp/pa_autofill_last_request_id.txt ]; then
        REQUEST_ID=$(cat /tmp/pa_autofill_last_request_id.txt)
        echo "Using saved request ID: $REQUEST_ID"
    else
        read -p "Enter PA Request ID: " REQUEST_ID
    fi

    if [ -z "$REQUEST_ID" ]; then
        print_error "No request ID provided"
        return
    fi

    print_warning "This requires Azure OpenAI credentials and may take 5-10 seconds..."

    RESPONSE=$(curl -s -X POST "$AGENT_ORCHESTRATOR_URL/v1/pa-requests/$REQUEST_ID/suggestions" \
        -H "Content-Type: application/json" \
        -d '{}')

    if echo "$RESPONSE" | grep -q "suggestions"; then
        print_success "Generated AI suggestions"
        pretty_json "$RESPONSE"
    else
        print_error "Failed to generate suggestions"
        echo "$RESPONSE"
    fi

    echo ""
}

# Update PA request
test_update_pa_request() {
    print_header "Updating PA Request"

    # Try to get request ID from file or ask user
    if [ -f /tmp/pa_autofill_last_request_id.txt ]; then
        REQUEST_ID=$(cat /tmp/pa_autofill_last_request_id.txt)
        echo "Using saved request ID: $REQUEST_ID"
    else
        read -p "Enter PA Request ID: " REQUEST_ID
    fi

    if [ -z "$REQUEST_ID" ]; then
        print_error "No request ID provided"
        return
    fi

    RESPONSE=$(curl -s -X PATCH "$AGENT_ORCHESTRATOR_URL/v1/pa-requests/$REQUEST_ID" \
        -H "Content-Type: application/json" \
        -d '{
            "status": "pending_review",
            "updatedBy": "PROV123"
        }')

    if echo "$RESPONSE" | grep -q "requestId"; then
        print_success "PA request updated"
        pretty_json "$RESPONSE"
    else
        print_error "Failed to update PA request"
        echo "$RESPONSE"
    fi

    echo ""
}

# Run all tests
run_all_tests() {
    print_header "Running All Tests"

    test_health_checks
    test_create_audit_event
    test_query_audit_events
    test_create_pa_request
    test_get_pa_request
    test_update_pa_request

    print_warning "Skipping AI suggestion generation (requires Azure OpenAI)"
    echo "Run option 6 to test suggestions if configured."

    echo ""
    print_success "All tests complete!"
}

# Interactive menu
show_menu() {
    echo -e "${BOLD}${BLUE}PA AutoFill - API Testing Menu${NC}\n"
    echo "1. Test Health Checks"
    echo "2. Create Audit Event"
    echo "3. Query Audit Events"
    echo "4. Create PA Request"
    echo "5. Get PA Request"
    echo "6. Generate AI Suggestions (requires Azure OpenAI)"
    echo "7. Update PA Request"
    echo "8. Run All Tests"
    echo "9. Exit"
    echo ""
}

# Main loop
main() {
    while true; do
        show_menu
        read -p "Select option (1-9): " choice

        case $choice in
            1) test_health_checks ;;
            2) test_create_audit_event ;;
            3) test_query_audit_events ;;
            4) test_create_pa_request ;;
            5) test_get_pa_request ;;
            6) test_generate_suggestions ;;
            7) test_update_pa_request ;;
            8) run_all_tests ;;
            9) echo "Exiting..."; exit 0 ;;
            *) print_error "Invalid option. Please select 1-9." ;;
        esac

        read -p "Press Enter to continue..."
        clear
    done
}

# Run main menu
main
