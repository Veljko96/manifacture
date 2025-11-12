import requests
import time
import random
import uuid
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HTTP_SERVER_URL = os.environ.get('HTTP_SERVER_URL', 'http://http-server:8000')
ORDER_INTERVAL_MIN = int(os.environ.get('ORDER_INTERVAL_MIN', '5'))
ORDER_INTERVAL_MAX = int(os.environ.get('ORDER_INTERVAL_MAX', '15'))

# Available products (will be fetched from server)
PRODUCTS = []


def fetch_products():
    """Fetch available products from HTTP server"""
    try:
        response = requests.get(f"{HTTP_SERVER_URL}/products", timeout=10)
        response.raise_for_status()
        products = response.json()['products']
        logger.info(f"Fetched {len(products)} products from server")
        return products
    except Exception as e:
        logger.error(f"Failed to fetch products: {e}")
        return []


def generate_order():
    """Generate a random order"""
    if not PRODUCTS:
        logger.warning("No products available, skipping order generation")
        return None
    
    order = {
        "order_uuid": str(uuid.uuid4()),
        "product_uuid": random.choice(PRODUCTS),
        "quantity": random.randint(1, 5)
    }
    
    return order


def send_order(order):
    """Send order to HTTP server"""
    try:
        response = requests.post(
            f"{HTTP_SERVER_URL}/orders",
            json=order,
            timeout=10
        )
        response.raise_for_status()
        result = response.json()
        logger.info(f"✓ Order sent successfully: {order['order_uuid']} - "
                   f"Product: {order['product_uuid']}, Qty: {order['quantity']}, "
                   f"Part requests sent: {result.get('part_requests_sent', 0)}")
        return True
    except requests.exceptions.RequestException as e:
        logger.error(f"✗ Failed to send order: {e}")
        return False


def main():
    logger.info(f"Order Generator starting - HTTP Server: {HTTP_SERVER_URL}")
    logger.info(f"Order interval: {ORDER_INTERVAL_MIN}-{ORDER_INTERVAL_MAX} seconds")
    
    # Wait for HTTP server to be ready
    logger.info("Waiting for HTTP server to be ready...")
    for i in range(30):
        try:
            response = requests.get(f"{HTTP_SERVER_URL}/health", timeout=5)
            if response.status_code == 200:
                logger.info("HTTP server is ready!")
                break
        except Exception:
            pass
        time.sleep(2)
    else:
        logger.error("HTTP server not ready after 60 seconds, continuing anyway...")
    
    # Fetch available products
    global PRODUCTS
    PRODUCTS = fetch_products()
    
    if not PRODUCTS:
        logger.error("No products available, cannot generate orders")
        return
    
    # Generate orders continuously
    order_count = 0
    while True:
        try:
            order = generate_order()
            if order:
                if send_order(order):
                    order_count += 1
                    logger.info(f"Total orders sent: {order_count}")
            
            # Wait random interval before next order
            wait_time = random.randint(ORDER_INTERVAL_MIN, ORDER_INTERVAL_MAX)
            logger.info(f"Waiting {wait_time} seconds before next order...")
            time.sleep(wait_time)
            
        except KeyboardInterrupt:
            logger.info("Shutting down order generator")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            time.sleep(5)


if __name__ == "__main__":
    main()