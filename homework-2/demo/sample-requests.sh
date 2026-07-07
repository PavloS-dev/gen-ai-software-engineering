#!/usr/bin/env bash
# Walks through every endpoint against a locally running API (see demo/run.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

BASE_URL="${BASE_URL:-http://localhost:8000}"

echo "== Health check =="
curl -s "$BASE_URL/health"; echo

echo "== Create a ticket (with auto-classify) =="
CREATE_RESPONSE=$(curl -s -X POST "$BASE_URL/tickets?auto_classify=true" \
  -H "Content-Type: application/json" \
  -d '{
        "customer_id": "cust-100",
        "customer_email": "demo@example.com",
        "customer_name": "Demo User",
        "subject": "Cannot log in to my account",
        "description": "I forgot my password and this is critical, I cannot access my account",
        "tags": ["login"],
        "metadata": {"source": "web_form", "browser": "Chrome", "device_type": "desktop"}
      }')
echo "$CREATE_RESPONSE"
TICKET_ID=$(echo "$CREATE_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
echo "Created ticket: $TICKET_ID"

echo "== Get ticket by id =="
curl -s "$BASE_URL/tickets/$TICKET_ID"; echo

echo "== Update ticket =="
curl -s -X PUT "$BASE_URL/tickets/$TICKET_ID" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress", "assigned_to": "agent-1"}'; echo

echo "== Re-run auto-classify =="
curl -s -X POST "$BASE_URL/tickets/$TICKET_ID/auto-classify"; echo

echo "== List tickets filtered by category+priority =="
curl -s "$BASE_URL/tickets?category=account_access&priority=urgent"; echo

echo "== Bulk import CSV (data/sample_tickets.csv) =="
curl -s -X POST "$BASE_URL/tickets/import?format=csv" -F "file=@data/sample_tickets.csv"; echo

echo "== Bulk import JSON (data/sample_tickets.json) =="
curl -s -X POST "$BASE_URL/tickets/import?format=json&auto_classify=true" -F "file=@data/sample_tickets.json"; echo

echo "== Bulk import XML (data/sample_tickets.xml) =="
curl -s -X POST "$BASE_URL/tickets/import?format=xml" -F "file=@data/sample_tickets.xml"; echo

echo "== Bulk import invalid CSV (expect per-record errors) =="
curl -s -X POST "$BASE_URL/tickets/import?format=csv" -F "file=@data/invalid_tickets.csv"; echo

echo "== Delete ticket =="
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE "$BASE_URL/tickets/$TICKET_ID"
