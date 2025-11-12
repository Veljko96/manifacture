# Stop automatic order generation
kubectl scale deployment order-generator -n manufacturing --replicas=0

# Wait a moment
sleep 5

# Now send your test order
ORDER_ID="MANUAL-TEST-$(date +%s)"
echo "Order ID: $ORDER_ID"

curl -X POST http://localhost:8000/orders \
  -H 'Content-Type: application/json' \
  -d "{
    \"order_uuid\": \"$ORDER_ID\",
    \"product_uuid\": \"320ac39a-8c98-4db1-a30d-53186792757e\",
    \"quantity\": 1
  }"

# Watch it being processed in real-time
kubectl logs -n manufacturing -l app=dept-worker -f | grep "$ORDER_ID"