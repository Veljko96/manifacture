from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from kafka import KafkaProducer
import json
import logging
from typing import List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Manufacturing Order Management")

# Kafka producer
producer = KafkaProducer(
    bootstrap_servers='kafka:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    retries=5,
    acks='all'
)

# Load product specifications
with open('/config/product_spec.json', 'r') as f:
    data = json.load(f)
    PRODUCT_SPECS = {p['product_uuid']: p for p in data['products']}

logger.info(f"Loaded {len(PRODUCT_SPECS)} product specifications")


class Order(BaseModel):
    order_uuid: str
    product_uuid: str
    quantity: int


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/products")
def list_products():
    """List available products"""
    return {"products": list(PRODUCT_SPECS.keys())}


@app.post("/orders")
async def create_order(order: Order):
    """
    Create a production order. 
    Breaks down the order into part production requests and sends to Kafka.
    """
    logger.info(f"Received order: {order.order_uuid} for product {order.product_uuid}, qty: {order.quantity}")
    
    # Validate product exists
    if order.product_uuid not in PRODUCT_SPECS:
        raise HTTPException(status_code=404, detail=f"Product {order.product_uuid} not found")
    
    product_spec = PRODUCT_SPECS[order.product_uuid]
    
    # Send part production requests to respective Kafka topics
    part_requests_sent = 0
    
    for part in product_spec['parts']:
        # Each product order requires these parts
        part_request = {
            'order_uuid': order.order_uuid,
            'product_uuid': order.product_uuid,
            'part_uuid': part['part_uuid'],
            'quantity': part['quantity'] * order.quantity  # Total parts needed
        }
        
        # Send to part-specific topic
        topic = f"part-production-{part['part_uuid']}"
        
        try:
            future = producer.send(topic, part_request)
            future.get(timeout=10)  # Wait for confirmation
            part_requests_sent += 1
            logger.info(f"Sent part request to {topic}: {part['quantity'] * order.quantity} units")
        except Exception as e:
            logger.error(f"Failed to send to {topic}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to process order: {e}")
    
    return {
        "status": "accepted",
        "order_uuid": order.order_uuid,
        "product_uuid": order.product_uuid,
        "quantity": order.quantity,
        "part_requests_sent": part_requests_sent
    }


@app.on_event("shutdown")
def shutdown_event():
    producer.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)