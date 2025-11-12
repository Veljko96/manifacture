#!/bin/bash

set -e

echo "=== Cleaning up Manufacturing System ==="

# Delete namespace (this deletes all resources in it)
echo "Deleting namespace 'manufacturing' and all resources..."
echo "This will remove:"
echo "  - Kubernetes pods (HTTP Server, Workers, CSV Writer, Analytics Reporter)"
echo "  - Kafka and Zookeeper"
echo "  - PersistentVolumes and data"
echo ""
kubectl delete namespace manufacturing --ignore-not-found=true

echo ""
echo "✓ Cleanup complete!"
echo ""
echo "To clean up Docker images from minikube:"
echo "  eval \$(minikube docker-env -p manufacturing-assignment)"
echo "  docker rmi manufacturing/http-server:latest"
echo "  docker rmi manufacturing/order-generator:latest"
echo "  docker rmi manufacturing/department-worker:latest"
echo "  docker rmi manufacturing/csv-writer:latest"
echo "  docker rmi manufacturing/analytics-reporter:latest"
echo ""
echo "To delete minikube completely:"
echo "  minikube delete -p manufacturing-assignment"