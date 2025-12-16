#!/bin/bash
# Fetch a fresh certificate report by running the checker inside the running pod
# Usage: ./get-report.sh
#
# This script runs the CLI version of the checker (non-web mode) inside the pod
# to get the output directly in the terminal, while the web server continues running.

set -euo pipefail

# Get the pod name from the deployment
POD_NAME=$(kubectl get pods -l app=cert-checker -o jsonpath='{.items[0].metadata.name}')

if [ -z "$POD_NAME" ]; then
    echo "Error: No cert-checker pod found" >&2
    exit 1
fi

CMD="python -O /app/cert_checker_cli.py -c /app/config.yaml"

echo "Running cert checker inside pod ${POD_NAME}..."
kubectl exec "${POD_NAME}" -- ${CMD}

