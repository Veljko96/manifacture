from kafka import KafkaConsumer
import csv
import json
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [CSV-Writer] - %(message)s'
)
logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP = os.environ.get('KAFKA_BOOTSTRAP_SERVERS', 'kafka:9092')
CSV_PATH = os.environ.get('CSV_PATH', '/data/logs.csv')

logger.info("🔧 Starting CSV Writer Service")
logger.info(f"   Kafka: {KAFKA_BOOTSTRAP}")
logger.info(f"   CSV File: {CSV_PATH}")

# Kafka consumer - reads from centralized logging topic
consumer = KafkaConsumer(
    'production-logs',
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    group_id='csv-writer',
    auto_offset_reset='earliest',
    enable_auto_commit=True
)

logger.info("✓ Connected to Kafka")
logger.info("✓ Consuming from topic: production-logs")

# Create CSV file with header if it doesn't exist
if not os.path.exists(CSV_PATH):
    logger.info(f"Creating new CSV file: {CSV_PATH}")
    with open(CSV_PATH, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['order_uuid', 'product_uuid', 'part_uuid', 'timestamp', 'event_type'])
    logger.info("✓ CSV file created with header")
else:
    logger.info(f"✓ CSV file exists: {CSV_PATH}")

# Main loop - single writer ensures atomic writes to CSV
logger.info("🎯 Ready to write events to CSV...")
logger.info("   (This is the ONLY process writing to the CSV file)")

event_count = 0

try:
    with open(CSV_PATH, 'a', newline='') as csvfile:
        writer = csv.writer(csvfile)
        
        for message in consumer:
            event = message.value
            
            # Write event to CSV
            writer.writerow([
                event['order_uuid'],
                event['product_uuid'],
                event['part_uuid'],
                event['timestamp'],
                event['event_type']
            ])
            csvfile.flush()  # Ensure immediate write to disk
            
            event_count += 1
            
            if event_count % 10 == 0:
                logger.info(f"📝 Total events logged: {event_count}")
            else:
                logger.debug(f"   Written: {event['event_type']} for order {event['order_uuid'][:8]}...")

except KeyboardInterrupt:
    logger.info("Shutting down gracefully...")
except Exception as e:
    logger.error(f"Error in CSV writer: {e}", exc_info=True)
finally:
    consumer.close()
    logger.info(f"CSV Writer stopped. Total events written: {event_count}")