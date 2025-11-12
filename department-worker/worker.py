from kafka import KafkaConsumer, KafkaProducer
import json
import time
import random
import logging
import os
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(message)s'
)
logger = logging.getLogger(f"DeptWorker-{os.environ.get('PART_UUID', 'unknown')[:8]}")

# Get configuration from environment
PART_UUID = os.environ.get('PART_UUID')
KAFKA_BOOTSTRAP = os.environ.get('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')

if not PART_UUID:
    raise ValueError("PART_UUID environment variable is required")

logger.info(f"🏭 Starting Department Worker for part: {PART_UUID}")

# Kafka consumer - reads from part-specific topic
consumer = KafkaConsumer(
    f'part-production-{PART_UUID}',
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    group_id=f'dept-worker-{PART_UUID}',
    auto_offset_reset='earliest',
    enable_auto_commit=True
)

# Kafka producer - sends logs to centralized logging topic
log_producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    acks='all'
)

logger.info(f"✓ Connected to Kafka at {KAFKA_BOOTSTRAP}")
logger.info(f"✓ Consuming from: part-production-{PART_UUID}")
logger.info(f"✓ Producing logs to: production-logs")


def log_event(order_uuid, product_uuid, part_uuid, event_type):
    """
    Send production event to centralized logging topic.
    The CSV Writer service will consume from this topic and write to CSV atomically.
    """
    event = {
        'order_uuid': order_uuid,
        'product_uuid': product_uuid,
        'part_uuid': part_uuid,
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type
    }
    
    log_producer.send('production-logs', event)
    log_producer.flush()  # Ensure immediate delivery


def simulate_production(part_uuid, quantity, order_uuid):
    """
    Simulate production of parts.
    Production time varies to simulate real-world manufacturing.
    """
    base_time = 2.0  # Base production time in seconds
    variance = 3.0   # Random variance
    
    for i in range(quantity):
        production_time = random.uniform(base_time, base_time + variance)
        logger.info(f"⚙️  Producing part {i+1}/{quantity} (order: {order_uuid[:8]}...)")
        time.sleep(production_time)
        logger.info(f"✓ Part {i+1}/{quantity} completed in {production_time:.2f}s")


# Main processing loop
logger.info("🎯 Ready to process production requests...")

try:
    for message in consumer:
        request = message.value
        # request = {order_uuid, product_uuid, part_uuid, quantity}
        
        logger.info(f"📦 New order received: {request['order_uuid'][:8]}... - "
                   f"{request['quantity']} parts needed")
        
        for i in range(request['quantity']):
            # Log START event
            log_event(
                request['order_uuid'],
                request['product_uuid'],
                request['part_uuid'],
                'start'
            )
            logger.info(f"  → START logged for part {i+1}/{request['quantity']}")
            
            # SIMULATE PRODUCTION
            production_time = random.uniform(2.0, 5.0)
            logger.info(f"  ⚙️  Manufacturing part {i+1}/{request['quantity']}...")
            time.sleep(production_time)
            
            # Log END event
            log_event(
                request['order_uuid'],
                request['product_uuid'],
                request['part_uuid'],
                'end'
            )
            logger.info(f"  ✓ END logged for part {i+1}/{request['quantity']} "
                       f"(took {production_time:.2f}s)")
        
        logger.info(f"✅ Order {request['order_uuid'][:8]}... completed - "
                   f"{request['quantity']} parts produced")

except KeyboardInterrupt:
    logger.info("Shutting down gracefully...")
except Exception as e:
    logger.error(f"Error in worker: {e}", exc_info=True)
finally:
    consumer.close()
    log_producer.close()
    logger.info("Worker stopped")