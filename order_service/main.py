from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import aio_pika
import asyncio
import json
import os
from datetime import datetime

app = FastAPI(title="Order Service")

# Environment variables
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")


class Order(BaseModel):
    user_id: int
    product: str
    quantity: int


# In-memory storage
orders_db = []


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "order-service"}


@app.post("/orders")
async def create_order(order: Order):
    """Create order synchronously (via HTTP)"""
    order_data = order.dict()
    order_data["id"] = len(orders_db) + 1
    order_data["status"] = "confirmed"
    order_data["created_at"] = datetime.now().isoformat()
    order_data["method"] = "sync"

    orders_db.append(order_data)
    return order_data


@app.get("/orders")
async def get_orders():
    """Get all orders"""
    return {"orders": orders_db, "total": len(orders_db)}


@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    """Get order by ID"""
    for order in orders_db:
        if order["id"] == order_id:
            return order
    raise HTTPException(status_code=404, detail="Order not found")


async def process_rabbitmq_messages():
    """Background task to process RabbitMQ messages"""
    connection = await aio_pika.connect_robust(RABBITMQ_URL)

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)

        queue = await channel.declare_queue("orders", durable=True)

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    try:
                        order_data = json.loads(message.body.decode())

                        # Process the order
                        order_data["id"] = len(orders_db) + 1
                        order_data["status"] = "processing"
                        order_data["created_at"] = datetime.now().isoformat()
                        order_data["method"] = "async"

                        orders_db.append(order_data)
                        print(f"Processed async order: {order_data['id']}")

                        # Simulate processing time
                        await asyncio.sleep(1)

                        # Update status
                        order_data["status"] = "completed"

                    except Exception as e:
                        print(f"Error processing message: {e}")


@app.on_event("startup")
async def startup_event():
    """Start RabbitMQ consumer on startup"""
    asyncio.create_task(process_rabbitmq_messages())


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
