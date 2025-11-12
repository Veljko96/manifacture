#!/bin/bash

set -e

echo "=== Setting up Minikube for Manufacturing Assignment ==="
echo ""

# Show current context
echo "Current kubectl context:"
kubectl config current-context || echo "No context set"
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running!"
    echo ""
    echo "Please start Docker Desktop and try again:"
    echo "  - Open Docker Desktop application"
    echo "  - Wait for it to be fully started"
    echo "  - Run this script again"
    exit 1
fi

echo "✓ Docker is running"
echo ""

# Profile name
PROFILE="manufacturing-assignment"

# Check if minikube cluster exists and its state
if minikube status -p $PROFILE > /dev/null 2>&1; then
    echo "Existing minikube cluster found, checking health..."
    
    # Try to access the cluster
    if kubectl --context=$PROFILE get nodes > /dev/null 2>&1; then
        echo "✓ Existing cluster is healthy"
        echo "Switching to $PROFILE context..."
        kubectl config use-context $PROFILE
    else
        echo "⚠️  Existing cluster is unhealthy (API server not responding)"
        echo "Deleting corrupted cluster and starting fresh..."
        minikube delete -p $PROFILE
        
        echo ""
        echo "Starting new minikube cluster..."
        minikube start \
            --profile=$PROFILE \
            --driver=docker \
            --kubernetes-version=v1.28.0
        
        echo ""
        echo "✓ Fresh minikube cluster started successfully!"
    fi
else
    echo "No existing minikube cluster found"
    echo "Starting new minikube cluster..."
    echo "This will add a '$PROFILE' context to your kubeconfig"
    echo "(Your existing contexts will not be affected)"
    echo ""
    
    # Start minikube with custom profile name for clarity
    minikube start \
        --profile=$PROFILE \
        --driver=docker \
        --kubernetes-version=v1.28.0
    
    echo ""
    echo "✓ Minikube started successfully!"
fi

echo ""
echo "Current context:"
kubectl config current-context

echo ""
echo "Available contexts:"
kubectl config get-contexts

echo ""
echo "To switch back to your original cluster:"
echo "  kubectl config use-context <your-context-name>"
echo ""
echo "To switch to minikube:"
echo "  kubectl config use-context manufacturing-assignment"
echo ""
echo "To stop minikube (doesn't delete context):"
echo "  minikube stop -p manufacturing-assignment"
echo ""
echo "To delete minikube completely:"
echo "  minikube delete -p manufacturing-assignment"