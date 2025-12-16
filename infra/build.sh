#!/bin/bash
# Build script for SSL Certificate Checker

set -e

echo "Building Docker image for cert-checker..."
cd "$(dirname "$0")"
docker build -f Dockerfile -t cert-checker:latest ..

echo "Build completed successfully!"
