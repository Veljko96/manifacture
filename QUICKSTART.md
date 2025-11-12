# Quick Start Guide - Manufacturing System with Analytics

## ⚠️ Working with Existing Clusters?

**Don't worry!** Minikube adds a new context without touching your existing kubeconfig.

```bash
# Check your current context
kubectl config current-context

# After setup, you can easily switch back
kubectl config use-context <your-original-context>
```

See [KUBECONFIG_GUIDE.md](KUBECONFIG_GUIDE.md) for detailed instructions on managing multiple contexts.

## Prerequisites

```bash
# Install minikube and kubectl
brew install minikube kubectl  # macOS
# or follow instructions at https://minikube.sigs.k8s.io/docs/start/
```

## Complete Setup (5 minutes)

### 1. Setup Minikube (Safe)
```bash
chmod +x setup-minikube.sh
./setup-minikube.sh
# This creates a new context called 'manufacturing-assignment'
# Your existing clusters are NOT affected
```

### 2. Build & Deploy Everything
```bash
make start
# or manually:
# ./build.sh && ./deploy.sh
```

Wait ~3 minutes for all pods to start.

### 3. Check Status
```bash
make status

# Expected output:
# NAME                                     READY   STATUS    AGE
# analytics-reporter-xxx                   1/1     Running   2m
# csv-writer-xxx                           1/1     Running   2m
# dept-worker-part-0a8f9f73-xxx           1/1     Running   2m
# dept-worker-part-e6fe3bb4-xxx           1/1     Running   2m
# http-server-xxx                          1/1     Running   3m
# kafka-0                                  1/1     Running   4m
# order-generator-xxx                      1/1     Running   2m
# zookeeper-0                              1/1     Running   5m
```

### 4. View Logs & CSV

```bash
# Watch workers produce parts
make logs-workers

# Watch CSV writer logging events
make logs-csv

# View the CSV file
make view-csv

# Watch CSV updates in real-time
make watch-csv

# View analytics reports
make view-reports

# Watch analytics reports in real-time
make watch-reports
```

## What You Should See

### Order Generator
```bash
kubectl logs -n manufacturing -l app=order-generator --tail=10

# Output:
# ✓ Order sent successfully: 123e4567... 
#   Product: 320ac39a..., Qty: 2, Part requests sent: 2
# Waiting 8 seconds before next order...
```

### Department Workers
```bash
kubectl logs -n manufacturing -l app=dept-worker --tail=20

# Output:
# 📦 New order received: 123e4567... - 4 parts needed
#   → START logged for part 1/4
#   ⚙️  Manufacturing part 1/4...
#   ✓ END logged for part 1/4 (took 3.45s)
```

### CSV Writer
```bash
kubectl logs -n manufacturing -l app=csv-writer --tail=10

# Output:
# 📝 Total events logged: 10
# 📝 Total events logged: 20
```

### Analytics Reporter
```bash
kubectl logs -n manufacturing -l app=analytics-reporter --tail=20

# Output:
# 📊 Retrieved 12 events from CSV
# ✅ Analytics calculated: 6 items, avg time 4.52s
# ✅ Reports saved to /data/reports/
#    - analytics_summary_20241111_153015.csv
#    - products_20241111_153015.csv
```

### CSV File
```bash
make view-csv

# Output:
# order_uuid,product_uuid,part_uuid,timestamp,event_type
# 123e4567-...,320ac39a-...,e6fe3bb4-...,2024-11-12T10:30:15.123,start
# 123e4567-...,320ac39a-...,e6fe3bb4-...,2024-11-12T10:30:18.456,end
```

### Analytics Reports
```bash
make view-reports

# Output:
# === Analytics Reports ===
# 
# Latest summary report:
# Metric,Value
# Report Generated,2024-11-11T15:30:15
# Period Start,2024-11-11 15:25:15
# Period End,2024-11-11 15:30:15
# Total Items Produced,12
# Average Production Time (seconds),4.52
```

## Test It Manually

### Send Custom Order

```bash
# Terminal 1: Port-forward
kubectl port-forward -n manufacturing svc/http-server 8000:8000 &

# Terminal 2: Send order
curl -X POST http://localhost:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{
    "order_uuid": "manual-test-001",
    "product_uuid": "320ac39a-8c98-4db1-a30d-53186792757e",
    "quantity": 1
  }'

# Response:
# {"status":"accepted","order_uuid":"manual-test-001",...}

# Wait 10-20 seconds, then:
make view-csv
# Should see your order's start/end events

# In another terminal:
make view-reports
# Should see updated analytics
```

### Check Kafka Topics

```bash
kubectl exec -it -n manufacturing kafka-0 -- bash

# Inside Kafka pod:
kafka-topics --bootstrap-server localhost:9092 --list

# Expected:
# part-production-0a8f9f73-aa12-49c6-bd3d-dc8dce445f1e
# part-production-e6fe3bb4-9e9f-488d-9faa-1ff53b9b1d83
# production-logs
```

## Complete System Overview

### Data Flow

```
Order Generator (every 5-15s)
    ↓ (HTTP POST)
HTTP Server (validates, breaks down orders)
    ↓ (Kafka publish)
Kafka Topics (one per part type + production-logs)
    ↓ (Kafka consume)
Department Workers (parallel production simulation)
    ↓ (Kafka publish)
Kafka: production-logs (centralized events)
    ↙                      ↘
CSV Writer              Analytics Reporter
    ↓                      ↓
/data/logs.csv         /data/reports/*.csv
```

### What Each Component Does

1. **Order Generator** - Creates random orders every 5-15 seconds
2. **HTTP Server** - Receives orders, reads product specs, publishes part requests to Kafka
3. **Department Workers** - Consume part requests, simulate production, log START/END events
4. **CSV Writer** - Single consumer writes all events atomically to CSV (prevents race conditions)
5. **Analytics Reporter** - Reads CSV every 5 minutes, calculates metrics, generates reports

## Useful Commands

```bash
# View all pods
kubectl get pods -n manufacturing

# View all logs in real-time
kubectl logs -n manufacturing -l app=http-server -f
kubectl logs -n manufacturing -l app=order-generator -f
kubectl logs -n manufacturing -l app=dept-worker -f
kubectl logs -n manufacturing -l app=csv-writer -f
kubectl logs -n manufacturing -l app=analytics-reporter -f
kubectl logs -n manufacturing kafka-0 -f

# Check CSV file
make view-csv              # See full contents
make watch-csv             # Real-time updates

# Check analytics reports
make view-reports          # See latest reports
make watch-reports         # Real-time updates

# Check context
make context               # Show current context

# Using make (recommended)
make status               # Show pod status
make logs-workers         # Department worker logs
make logs-csv             # CSV writer logs
make logs-analytics       # Analytics reporter logs
```

## Cleanup

```bash
# Delete all resources
make clean

# Stop minikube
minikube stop -p manufacturing-assignment

# Switch back to your original cluster
kubectl config use-context <your-cluster-name>
```

## Troubleshooting

**Pods not starting?**
```bash
kubectl describe pod -n manufacturing <pod-name>
```

**Images not found?**
```bash
eval $(minikube docker-env -p manufacturing-assignment)
./build.sh
```

**No events in CSV?**
```bash
# Check each component
kubectl logs -n manufacturing -l app=order-generator --tail=10
kubectl logs -n manufacturing -l app=http-server --tail=10
kubectl logs -n manufacturing -l app=dept-worker --tail=10
kubectl logs -n manufacturing -l app=csv-writer --tail=10
```

**No analytics reports?**
```bash
# Check analytics pod
kubectl logs -n manufacturing -l app=analytics-reporter --tail=20

# Verify CSV has events
kubectl exec -n manufacturing deployment/csv-writer -- wc -l /data/logs.csv

# Wait 5+ minutes (default reporting interval)
make watch-reports
```

## Next Steps

Ready to dive deeper? 

- Read [README.md](README.md) for detailed architecture
- Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues
- Review [KUBECONFIG_GUIDE.md](KUBECONFIG_GUIDE.md) for cluster management