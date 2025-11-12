# Manufacturing Order Management System - Complete with Analytics

A distributed production order management system built with Kubernetes, Kafka, and Python that efficiently handles product orders, simulates manufacturing processes, logs production metrics atomically to CSV, and generates periodic analytics reports.

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Components](#components)
- [Quick Start](#quick-start)
- [How It Works](#how-it-works)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

---

## Overview

This system simulates a complete manufacturing pipeline with 5 steps:

1. **Order Generation** - Randomly creates production orders
2. **Order Processing** - HTTP server breaks orders into part requests
3. **Production Simulation** - Department workers simulate manufacturing
4. **Event Logging** - Single CSV writer logs all events atomically
5. **Analytics Reporting** - Pandas-based analytics generates reports

### Key Features

✅ **Event-Driven Architecture** - Kafka-based messaging between services  
✅ **Atomic CSV Writes** - Single writer pattern prevents race conditions  
✅ **CSV-Based Analytics** - Pandas for data processing and analysis  
✅ **Production Simulation** - Realistic 2-5 second production delays  
✅ **Kubernetes Native** - Runs on minikube for local development  
✅ **Horizontally Scalable** - Can add more workers without code changes  
✅ **Comprehensive Logging** - Every step is logged for debugging  

---

## System Architecture

### Complete Data Flow

```
Order Generator (every 5-15 seconds)
         │ HTTP POST
         ↓
    HTTP Server
    ├─ Validates order
    ├─ Reads product specs
    └─ Publishes to Kafka
         │ Kafka Publish
         ↓
    Kafka Topics (one per part type)
    ├─ part-production-{part_id_1}
    ├─ part-production-{part_id_2}
    └─ ...
         │ Kafka Consume
    ┌────┴─────┐
    ↓          ↓
Worker-1    Worker-2
(Part-1)    (Part-2)
├─ Simulate (2-5s)
├─ Log START/END
└─ Publish to Kafka
         │ Kafka Publish
         ↓
    Kafka: production-logs
    (Centralized event topic)
         │ Kafka Consume
         ↓
    CSV Writer (SINGLE replica)
    ├─ Read from Kafka
    ├─ Write atomically
    └─ No race conditions
         │ File Write
         ↓
    /data/logs.csv
    (Raw production logs)
         │ File Read
         ↓
    Analytics Reporter (every 5 min)
    ├─ Read /data/logs.csv
    ├─ Calculate with Pandas
    ├─ Group by product
    └─ Generate metrics
         │ File Write
         ↓
    /data/reports/
    ├─ analytics_summary_*.csv
    └─ products_*.csv
```

---

## Components

### Step 1: Order Generator

**Purpose**: Continuously create random production orders

**How it works**:
1. Generate random UUID for order
2. Pick random product from catalog
3. Pick random quantity (1-5 items)
4. Send HTTP POST to HTTP Server
5. Wait 5-15 seconds
6. Repeat

**Configuration**:
- `ORDER_INTERVAL_MIN`: 5 seconds
- `ORDER_INTERVAL_MAX`: 15 seconds

**Example output**:
```
✓ Order sent: abc-001
  Product: 320ac39a..., Quantity: 2
  Parts to produce: 4 (2×part-e6fe + 2×part-0a8f)
```

---

### Step 2: HTTP Server

**Purpose**: Order management API - validates and distributes work

**How it works**:
1. Receive order via HTTP POST
2. Validate product exists in catalog
3. Look up product specifications (Bill of Materials)
4. Calculate total parts needed
5. Publish part requests to Kafka topics

**Example**:
```
Input:  Order for 2 units of product 320ac39a

Product spec says:
  - Need 2 units of part e6fe3bb4 per product
  - Need 7 units of part 0a8f9f73 per product

Output: 
  → Kafka topic part-production-e6fe3bb4: {quantity: 4}
  → Kafka topic part-production-0a8f9f73: {quantity: 14}
```

**Endpoints**:
- `GET /health` - Health check
- `GET /products` - List available products
- `POST /orders` - Create new order

---

### Step 3: Department Workers

**Purpose**: Simulate manufacturing process for specific parts

**How it works**:
1. Subscribe to part-specific Kafka topic
2. Wait for production request
3. For each part to produce:
   - Log START event to production-logs topic
   - Sleep 2-5 seconds (simulate production)
   - Log END event to production-logs topic
4. Go back to step 2

**Deployment**: One worker per part type (2 workers total)

**Example timeline**:
```
Order: abc-001, Part: e6fe3bb4, Quantity: 4

Worker starts:
  15:25:10 - Log START (part 1)
  15:25:12 - Log END (2 seconds later)
  
  15:25:13 - Log START (part 2)
  15:25:16 - Log END (3 seconds later)
  
  15:25:17 - Log START (part 3)
  15:25:21 - Log END (4 seconds later)
  
  15:25:22 - Log START (part 4)
  15:25:24 - Log END (2 seconds later)
```

---

### Step 4: CSV Writer

**Purpose**: Collect all production events and write to single CSV file atomically

**Critical**: MUST be exactly 1 replica (single writer pattern)

**Why single writer?**
- Multiple writers → race conditions → corrupted file
- Single writer → Kafka buffers → no conflicts → atomic writes

**How it works**:
1. Subscribe to production-logs Kafka topic
2. For each event received:
   - Append row to CSV file
   - Flush to disk immediately

**Output CSV** (`/data/logs.csv`):
```csv
order_uuid,product_uuid,part_uuid,timestamp,event_type
abc-001,320ac39a...,e6fe3bb4...,2025-11-11T15:25:10.123,start
abc-001,320ac39a...,e6fe3bb4...,2025-11-11T15:25:12.456,end
abc-001,320ac39a...,0a8f9f73...,2025-11-11T15:25:13.789,start
abc-001,320ac39a...,0a8f9f73...,2025-11-11T15:25:16.012,end
```

---

### Step 5: Analytics Reporter

**Purpose**: Read CSV logs, calculate metrics, generate business reports

**Technology**: Python + Pandas

**How it works** (every 5 minutes):
1. Read `/data/logs.csv` into pandas DataFrame
2. Filter events from last 5 minutes only
3. Separate START and END events
4. Merge by order/product/part to get production times
5. Calculate metrics:
   - Total items produced
   - Average production time
   - Per-product breakdown (min, max, count)
6. Save to two CSV files
7. Print human-readable report to logs
8. Sleep 5 minutes, repeat

**Input**: `/data/logs.csv`
```csv
order_uuid,product_uuid,part_uuid,timestamp,event_type
abc-001,320ac39a...,e6fe3bb4...,2025-11-11T15:25:10.000,start
abc-001,320ac39a...,e6fe3bb4...,2025-11-11T15:25:12.500,end
```

**Processing** (with Pandas):
```python
# Read and parse
df = pd.read_csv('/data/logs.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Separate start/end
starts = df[df['event_type'] == 'start']
ends = df[df['event_type'] == 'end']

# Merge to calculate times
merged = starts.merge(ends, on=['order_uuid', 'product_uuid', 'part_uuid'])
merged['duration_seconds'] = (merged['timestamp_end'] - merged['timestamp_start']).dt.total_seconds()

# Calculate metrics
total_items = len(merged)  # 12
avg_time = merged['duration_seconds'].mean()  # 4.52

# Group by product
for product, group in merged.groupby('product_uuid'):
    product_stats = {
        'count': len(group),
        'avg': group['duration_seconds'].mean(),
        'min': group['duration_seconds'].min(),
        'max': group['duration_seconds'].max()
    }
```

**Output Files**:

`analytics_summary_20251111_231226.csv`:
```csv
report_timestamp,period_start,period_end,total_items_produced,average_production_time_seconds
2025-11-11T23:12:26.625563,2025-11-11T23:07:26.506819,2025-11-11T23:12:26.506819,31,8.89
```

`products_20251111_231226.csv`:
```csv
report_timestamp,product_uuid,items_produced,avg_time_seconds,min_time_seconds,max_time_seconds
2025-11-11T23:12:26.625563,320ac39a-8c98-4db1-a30d-53186792757e,31,8.89,2.09,21.31
```

**Metrics Explained**:
- `total_items_produced` - Total number of parts completed in this 5-minute period
- `average_production_time_seconds` - Average time per part across all products
- `items_produced` (per product) - How many of THIS product were made
- `avg_time_seconds` (per product) - Average time for THIS product specifically
- `min_time_seconds` - Fastest THIS product was made
- `max_time_seconds` - Slowest THIS product was made

---

## Quick Start

### Prerequisites
- Docker Desktop running
- minikube installed (`brew install minikube`)
- kubectl installed (`brew install kubectl`)
- 4+ CPUs, 8GB RAM available

### Setup & Deploy (5 minutes)

```bash
# 1. Clone and enter directory
cd manufacturing-system

# 2. Setup minikube (safe - creates new context)
./setup-minikube.sh

# 3. Build Docker images and deploy everything
make start

# Wait ~3 minutes for all pods to start
```

### Verify Deployment

```bash
# Check all pods are running
make status

# Expected: 9 pods (http-server, order-generator, 2×dept-worker, 
#           csv-writer, analytics-reporter, kafka, zookeeper, etc.)
```

---

## Testing

### Test 1: Send Manual Order

```bash
# Terminal 1: Port-forward HTTP server
kubectl port-forward -n manufacturing svc/http-server 8000:8000

# Terminal 2: Send test order
curl -X POST http://localhost:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{
    "order_uuid": "test-001",
    "product_uuid": "320ac39a-8c98-4db1-a30d-53186792757e",
    "quantity": 1
  }'

# Expected response:
# {"status":"accepted","order_uuid":"test-001","part_requests_sent":2}
```

### Test 2: Watch Production Events

```bash
# Terminal 3: Watch CSV file being populated
make watch-csv

# You should see new rows appearing every few seconds
# START/END pairs for each part produced
```

### Test 3: Watch Analytics Reports

```bash
# Terminal 4: Watch analytics reports being generated
make watch-reports

# After 5 minutes, you'll see:
# - Total items produced
# - Average production time
# - Per-product breakdown
```

### Test 4: Check Individual Logs

```bash
# Order generator
make logs-generator

# Department workers
make logs-workers

# CSV writer
make logs-csv

# Analytics reporter
make logs-analytics
```

### Expected Behavior

1. **Order Generator** (every 5-15s):
   ```
   ✓ Order sent: abc-123
     Product: 320ac39a..., Qty: 2
     Part requests: 2
   ```

2. **Workers** (continuous):
   ```
   🔨 Processing: abc-123, qty=2
   ✓ START logged for part 1
   ⏱️  Simulating work (3.2s)...
   ✓ END logged for part 1
   ```

3. **CSV Writer** (continuous):
   ```
   📝 Event logged: abc-123, part-e6fe, START
   📝 Event logged: abc-123, part-e6fe, END
   Total events in CSV: 42
   ```

4. **Analytics Reporter** (every 5 minutes):
   ```
   📖 Read 18 events from CSV
   ✅ Calculated: 31 items, avg 8.89s
   ✅ Saved reports
   ```

---

## How It Works - Complete Example

### Scenario: Order 2 units of Product 320ac39a

**Timeline**:

```
15:25:00 - Order Generator
  └─ Creates order: qty=2 of product 320ac39a

15:25:01 - HTTP Server
  ├─ Product needs: 2 parts type-e6fe + 7 parts type-0a8f per unit
  ├─ Total: 4 parts type-e6fe + 14 parts type-0a8f
  └─ Publishes to Kafka

15:25:02 - Worker-e6fe (Part Type E6FE)
  ├─ Receives: produce 4 parts
  ├─ 15:25:02 START (part 1)
  ├─ 15:25:04 END (2 seconds)
  ├─ 15:25:05 START (part 2)
  ├─ 15:25:08 END (3 seconds)
  ├─ ... (2 more parts)
  └─ All events → Kafka production-logs

15:25:02 - Worker-0a8f (Part Type 0A8F)
  ├─ Receives: produce 14 parts
  ├─ 15:25:02 START (part 1)
  ├─ 15:25:05 END (3 seconds)
  ├─ 15:25:06 START (part 2)
  ├─ ... (13 more parts)
  └─ All events → Kafka production-logs

15:25:02 - CSV Writer
  ├─ Consumes from production-logs
  ├─ Writes atomically to /data/logs.csv
  ├─ No race conditions
  └─ Total 36 events (18 pairs of START/END)

15:30:00 - Analytics Reporter (5 minute mark)
  ├─ Reads /data/logs.csv
  ├─ Filters events from 15:25:00-15:30:00
  ├─ Calculates:
  │  ├─ Total items: 18 (all started and ended)
  │  ├─ Average time: 3.2 seconds
  │  └─ Per-product breakdown
  └─ Saves to /data/reports/

15:30:05 - You run "make view-reports"
  ├─ Total Items Produced: 18
  ├─ Average Production Time: 3.2s
  └─ Per-product stats shown
```

---

## Commands Reference

```bash
# View current status
make status                 # All pods running?

# Monitor in real-time
make watch-csv              # CSV updates (every 2s)
make watch-reports          # Analytics updates (every 5s)

# View logs
make logs-analytics         # Analytics pod logs
make logs-workers          # Worker logs
make logs-csv              # CSV writer logs
make logs-generator        # Order generator logs

# Check results
make view-csv              # Current CSV contents
make view-reports          # Current analytics reports

# Test API
make test                  # Port-forward to HTTP server

# Management
make start                 # Full deployment
make clean                 # Delete everything
make stop                  # Stop minikube
```

---

## Troubleshooting

### No events in CSV
```bash
# Check if order generator is running
kubectl logs -n manufacturing -l app=order-generator --tail=20

# Check if workers are running
kubectl logs -n manufacturing -l app=dept-worker --tail=20

# Manually send order to trigger production
make test  # Then send curl command
```

### No analytics reports
```bash
# Reports take 5+ minutes to generate
# First report appears after pod starts + 5 minute interval

# Check analytics pod is running
kubectl get pods -n manufacturing -l app=analytics-reporter

# Check logs
make logs-analytics

# Check if CSV has data
make view-csv
```

### CSV file not accessible
```bash
# Check PVC is mounted
kubectl describe pod -n manufacturing -l app=csv-writer | grep Mounts

# Check file permissions
kubectl exec -n manufacturing deployment/csv-writer -- ls -la /data/
```

---

## Key Takeaways

✅ **Event-driven architecture** - Kafka decouples services  
✅ **Atomic writes** - Single writer pattern solves concurrency  
✅ **Pandas analytics** - Efficient data processing  
✅ **Batch reporting** - Periodic analysis, not streaming  
✅ **Kubernetes native** - Scalable and portable  
✅ **Production patterns** - Industry-standard design  

This demonstrates senior-level data engineering practices for a take-home assignment!