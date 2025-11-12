#!/bin/bash

set -e

echo "=== Deploying Manufacturing System to Kubernetes ==="
echo "Includes: Order Generation, Production, CSV Writing, and Analytics"
echo ""

# Ensure we're using the right context
CURRENT_CONTEXT=$(kubectl config current-context)
if [[ "$CURRENT_CONTEXT" != "manufacturing-assignment" ]]; then
    echo "⚠️  Warning: Current context is '$CURRENT_CONTEXT'"
    echo "Switching to 'manufacturing-assignment' context..."
    kubectl config use-context manufacturing-assignment
fi

echo "Deploying to context: $(kubectl config current-context)"
echo ""

# Create namespace
echo "Creating namespace..."
kubectl apply -f k8s/namespace.yaml

# Deploy ConfigMap
echo "Deploying product specifications..."
kubectl apply -f k8s/product-config.yaml

# Deploy Zookeeper
echo "Deploying Zookeeper..."
kubectl apply -f k8s/zookeeper.yaml

# Wait for Zookeeper pod to be created first
echo "Waiting for Zookeeper pod to be created..."
for i in {1..30}; do
    if kubectl get pod -l app=zookeeper -n manufacturing 2>/dev/null | grep -q zookeeper; then
        echo "Zookeeper pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

# Now wait for it to be ready
kubectl wait --for=condition=ready pod -l app=zookeeper -n manufacturing --timeout=180s

# Deploy Kafka
echo "Deploying Kafka..."
kubectl apply -f k8s/kafka.yaml

# Wait for Kafka pod to be created first
echo "Waiting for Kafka pod to be created..."
for i in {1..30}; do
    if kubectl get pod -l app=kafka -n manufacturing 2>/dev/null | grep -q kafka; then
        echo "Kafka pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

# Now wait for it to be ready
kubectl wait --for=condition=ready pod -l app=kafka -n manufacturing --timeout=180s

# Deploy HTTP Server
echo "Deploying HTTP Server..."
kubectl apply -f k8s/http-server-deployment.yaml

# Wait for HTTP Server pod to be created first
echo "Waiting for HTTP Server pod to be created..."
for i in {1..20}; do
    if kubectl get pod -l app=http-server -n manufacturing 2>/dev/null | grep -q http-server; then
        echo "HTTP Server pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

# Now wait for it to be ready
kubectl wait --for=condition=ready pod -l app=http-server -n manufacturing --timeout=180s

# Deploy PVC for logs
echo "Creating Persistent Volume Claim for logs..."
kubectl apply -f k8s/logs-pvc.yaml

# Deploy CSV Writer (must be deployed before workers start producing)
echo "Deploying CSV Writer..."
kubectl apply -f k8s/csv-writer-deployment.yaml

# Wait for CSV Writer to be ready
echo "Waiting for CSV Writer pod to be created..."
for i in {1..20}; do
    if kubectl get pod -l app=csv-writer -n manufacturing 2>/dev/null | grep -q csv-writer; then
        echo "CSV Writer pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

kubectl wait --for=condition=ready pod -l app=csv-writer -n manufacturing --timeout=180s

# Deploy Department Workers
echo "Deploying Department Workers..."
kubectl apply -f k8s/department-workers-deployment.yaml

# Wait for Department Workers
echo "Waiting for Department Workers to be created..."
sleep 5

kubectl wait --for=condition=ready pod -l app=dept-worker -n manufacturing --timeout=180s || echo "Workers starting..."

# Deploy Order Generator
echo "Deploying Order Generator..."
kubectl apply -f k8s/order-generator-deployment.yaml

# Wait for Order Generator to be created
echo "Waiting for Order Generator pod to be created..."
for i in {1..20}; do
    if kubectl get pod -l app=order-generator -n manufacturing 2>/dev/null | grep -q order-generator; then
        echo "Order Generator pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

kubectl wait --for=condition=ready pod -l app=order-generator -n manufacturing --timeout=180s || echo "Order Generator starting..."

# Deploy Analytics Reporter
echo "Deploying Analytics Reporter..."
kubectl apply -f k8s/analytics-deployment.yaml

# Wait for Analytics Reporter
echo "Waiting for Analytics Reporter pod to be created..."
for i in {1..20}; do
    if kubectl get pod -l app=analytics-reporter -n manufacturing 2>/dev/null | grep -q analytics-reporter; then
        echo "Analytics Reporter pod created, waiting for ready status..."
        break
    fi
    echo -n "."
    sleep 2
done
echo ""

kubectl wait --for=condition=ready pod -l app=analytics-reporter -n manufacturing --timeout=180s || echo "Analytics Reporter starting..."

echo ""
echo "✓ Deployment complete!"
echo ""
echo "Core Services:"
echo "  kubectl get pods -n manufacturing"
echo ""
echo "Logs:"
echo "  kubectl logs -n manufacturing -l app=http-server -f"
echo "  kubectl logs -n manufacturing -l app=csv-writer -f"
echo "  kubectl logs -n manufacturing -l app=dept-worker -f"
echo "  kubectl logs -n manufacturing -l app=analytics-reporter -f"
echo ""
echo "Analytics:"
echo "  make view-reports"
echo "  make watch-reports"
echo ""
echo "CSV File:"
echo "  make view-csv"
echo "  make watch-csv"
echo ""
echo "HTTP Server:"
echo "  kubectl port-forward -n manufacturing svc/http-server 8000:8000"
echo "  curl http://localhost:8000/products"