from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import aio_pika
import httpx
import json
import os
from typing import Optional

app = FastAPI(title="User Service")

# Environment variables
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
ORDER_SERVICE_URL = os.getenv("ORDER_SERVICE_URL", "http://order-service:8001")


class User(BaseModel):
    id: int
    name: str
    email: str


class OrderRequest(BaseModel):
    user_id: int
    product: str
    quantity: int


# In-memory storage (use database in production)
users_db = {}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "user-service"}


@app.post("/users")
async def create_user(user: User):
    """Create a new user (synchronous operation)"""
    users_db[user.id] = user.dict()
    return {"message": "User created", "user": user}


@app.get("/users/{user_id}")
async def get_user(user_id: int):
    """Get user by ID (synchronous operation)"""
    user = users_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/users/{user_id}/orders/sync")
async def create_order_sync(user_id: int, product: str, quantity: int):
    """Create order synchronously via HTTP"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{ORDER_SERVICE_URL}/orders",
                json={"user_id": user_id, "product": product, "quantity": quantity},
                timeout=10.0,
            )
            response.raise_for_status()
            return {"message": "Order created synchronously", "order": response.json()}
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=500, detail=f"Order service error: {str(e)}"
            )


@app.post("/users/{user_id}/orders/async")
async def create_order_async(user_id: int, product: str, quantity: int):
    """Create order asynchronously via RabbitMQ"""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        connection = await aio_pika.connect_robust(RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue("orders", durable=True)

            message_body = json.dumps(
                {"user_id": user_id, "product": product, "quantity": quantity}
            )

            await channel.default_exchange.publish(
                aio_pika.Message(body=message_body.encode()), routing_key="orders"
            )

        return {"message": "Order request queued", "user_id": user_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RabbitMQ error: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
