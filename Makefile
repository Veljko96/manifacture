.PHONY: help setup start stop build deploy clean logs status test context analytics

help:
	@echo "Manufacturing Order Management System - Complete"
	@echo ""
	@echo "Available commands:"
	@echo "  make setup         - Setup minikube (safe with existing kubeconfig)"
	@echo "  make start         - Build images and deploy (runs setup if needed)"
	@echo "  make build         - Build Docker images"
	@echo "  make deploy        - Deploy to Kubernetes"
	@echo "  make status        - Show status of all pods"
	@echo "  make logs          - Tail logs from all services"
	@echo "  make logs-csv      - View CSV writer logs"
	@echo "  make logs-workers  - View department worker logs"
	@echo "  make logs-analytics - View analytics reporter logs"
	@echo "  make view-csv      - View current CSV file contents"
	@echo "  make watch-csv     - Watch CSV file updates in real-time"
	@echo "  make view-reports  - View generated analytics reports"
	@echo "  make watch-reports - Watch analytics reports in real-time"
	@echo "  make test          - Port-forward and show test commands"
	@echo "  make context       - Show current kubernetes context"
	@echo "  make clean         - Delete all resources"
	@echo "  make stop          - Stop minikube"

setup:
	@chmod +x setup-minikube.sh
	@./setup-minikube.sh

start: setup build deploy
	@echo ""
	@echo "✓ System started successfully!"
	@echo "Run 'make status' to check pod status"
	@echo "Run 'make logs' to view logs"
	@echo ""
	@echo "For analytics:"
	@echo "  make logs-analytics - View analytics reporter"
	@echo "  make view-reports   - View generated reports"

build:
	@chmod +x build.sh
	@./build.sh

deploy:
	@chmod +x deploy.sh
	@./deploy.sh

status:
	@echo "=== Pod Status ==="
	@kubectl get pods -n manufacturing
	@echo ""
	@echo "=== Services ==="
	@kubectl get svc -n manufacturing

logs:
	@echo "Tailing logs from all services (Ctrl+C to stop)..."
	@kubectl logs -n manufacturing -l app=http-server -f --tail=50 &
	@kubectl logs -n manufacturing -l app=order-generator -f --tail=50 &
	@wait

logs-http:
	@kubectl logs -n manufacturing -l app=http-server -f

logs-generator:
	@kubectl logs -n manufacturing -l app=order-generator -f

logs-kafka:
	@kubectl logs -n manufacturing kafka-0 -f

logs-csv:
	@kubectl logs -n manufacturing -l app=csv-writer -f

logs-workers:
	@kubectl logs -n manufacturing -l app=dept-worker -f --max-log-requests=10

logs-analytics:
	@kubectl logs -n manufacturing -l app=analytics-reporter -f

view-csv:
	@echo "=== Current CSV Contents ==="
	@kubectl exec -n manufacturing deployment/csv-writer -- cat /data/logs.csv || echo "CSV file not found yet"

watch-csv:
	@echo "Watching CSV file (Ctrl+C to stop)..."
	@while true; do \
		clear; \
		echo "=== logs.csv - $$(date) ==="; \
		kubectl exec -n manufacturing deployment/csv-writer -- tail -20 /data/logs.csv 2>/dev/null || echo "Waiting for CSV..."; \
		sleep 2; \
	done

view-reports:
	@POD=$$(kubectl get pods -n manufacturing -l app=analytics-reporter -o jsonpath='{.items[0].metadata.name}'); \
	echo "=== Analytics Reports ==="; \
	echo ""; \
	echo "Latest summary:"; \
	kubectl exec -n manufacturing $$POD -- bash -c "cat /data/reports/analytics_summary_*.csv | tail -2"; \
	echo ""; \
	echo "Latest products:"; \
	kubectl exec -n manufacturing $$POD -- bash -c "cat /data/reports/products_*.csv | tail -10"
watch-reports:
	@while true; do \
		clear; \
		POD=$$(kubectl get pods -n manufacturing -l app=analytics-reporter -o jsonpath='{.items[0].metadata.name}'); \
		echo "=== Analytics Reports - $$(date) ==="; \
		echo ""; \
		echo "Latest summary:"; \
		kubectl exec -n manufacturing $$POD -- bash -c "cat /data/reports/analytics_summary_*.csv | tail -1" 2>/dev/null || echo "Waiting for reports..."; \
		echo ""; \
		echo "Latest products:"; \
		kubectl exec -n manufacturing $$POD -- bash -c "find /data/reports -name 'products_*.csv' ! -size 0 -exec cat {} \;" 2>/dev/null || echo "Waiting for reports..."; \
		sleep 5; \
	done

context:
	@echo "Current context: $$(kubectl config current-context)"
	@echo ""
	@echo "All contexts:"
	@kubectl config get-contexts
	@echo ""
	@echo "To switch to minikube:"
	@echo "  kubectl config use-context manufacturing-assignment"

test:
	@echo "Port-forwarding HTTP server to localhost:8000..."
	@echo "Open another terminal and run:"
	@echo ""
	@echo "  # List products"
	@echo "  curl http://localhost:8000/products"
	@echo ""
	@echo "  # Create order"
	@echo "  curl -X POST http://localhost:8000/orders \\"
	@echo "    -H 'Content-Type: application/json' \\"
	@echo "    -d '{\"order_uuid\": \"test-001\", \"product_uuid\": \"320ac39a-8c98-4db1-a30d-53186792757e\", \"quantity\": 2}'"
	@echo ""
	@kubectl port-forward -n manufacturing svc/http-server 8000:8000

clean:
	@chmod +x cleanup.sh
	@./cleanup.sh

stop:
	@echo "Stopping minikube..."
	@minikube stop