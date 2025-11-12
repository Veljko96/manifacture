#!/bin/bash

set -e

echo "=== Building Manufacturing System - Complete ==="
echo "Includes: Order Generation, Production, CSV Writing, and Analytics"
echo ""

# Check if minikube is running
if ! minikube status -p manufacturing-assignment > /dev/null 2>&1; then
    echo "Error: Minikube is not running. Please run setup first:"
    echo "  ./setup-minikube.sh"
    exit 1
fi

# Ensure we're using the right context
CURRENT_CONTEXT=$(kubectl config current-context)
if [[ "$CURRENT_CONTEXT" != "manufacturing-assignment" ]]; then
    echo "⚠️  Warning: Current context is '$CURRENT_CONTEXT'"
    echo "Switching to 'manufacturing-assignment' context..."
    kubectl config use-context manufacturing-assignment
fi

# Use minikube's Docker daemon
echo "Setting up Docker environment for minikube..."
eval $(minikube docker-env -p manufacturing-assignment)

# Build HTTP Server
echo ""
echo "Building HTTP Server..."
docker build -t manufacturing/http-server:latest ./http-server

# Build Order Generator
echo ""
echo "Building Order Generator..."
docker build -t manufacturing/order-generator:latest ./order-generator

# Build Department Worker
echo ""
echo "Building Department Worker..."
docker build -t manufacturing/department-worker:latest ./department-worker

# Build CSV Writer
echo ""
echo "Building CSV Writer..."
docker build -t manufacturing/csv-writer:latest ./csv-writer

# Build Analytics Reporter
echo ""
echo "Building Analytics Reporter..."
docker build -t manufacturing/analytics-reporter:latest ./analytics-reporter

echo ""
echo "✓ All images built successfully!"
echo ""
echo "Next steps:"
echo "  1. Deploy to Kubernetes: ./deploy.sh"
echo "  2. Check status: kubectl get pods -n manufacturing"
echo "  3. View logs: kubectl logs -n manufacturing -l app=http-server"
echo "  4. View analytics: make view-reports"