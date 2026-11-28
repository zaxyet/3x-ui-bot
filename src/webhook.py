from fastapi import FastAPI, Request
import uvicorn
import asyncio
from datetime import datetime, timedelta
from database import update_subscription, get_user, User, Session
from functions import update_client_expiry
import json
import logging

logger = logging.getLogger(__name__)
app = FastAPI()

@app.post("/cryptobot-webhook")
async def crypto_webhook(request: Request):
    data = await request.json()
    
    # Проверяем, что это уведомление об оплате
    if data.get("update_type") == "invoice_paid":
        invoice = data["payload"]
        
        # Достаем user_id, который мы закладывали при создании
        try:
            user_id = int(invoice["payload"])
            status = invoice["status"]
            
            if status == "paid":
                # Выдаем подписку на 30 дней
                success = await update_subscription(user_id, 30)
                if success:
                    # Если у юзера есть профиль, обновляем и в 3x-ui
                    user = await get_user(user_id)
                    if user and user.vless_profile_data:
                        profile_data = json.loads(user.vless_profile_data)
                        email = profile_data.get("email")
                        if email:
                            # Берем обновленную дату
                            updated_user = await get_user(user_id)
                            expire_ms = int(updated_user.subscription_end.timestamp() * 1000)
                            await update_client_expiry(email, expire_ms)
                            
                    logger.info(f"Пользователь {user_id} успешно оплатил подписку через CryptoBot")
                    
        except Exception as e:
            logger.error(f"Ошибка обработки вебхука: {e}")

    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)