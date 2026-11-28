import aiohttp
from config import config

CRYPTOBOT_API_TOKEN = config.CRYPTO_PAY_TOKEN
HEADERS = {"Crypto-Pay-API-Token": CRYPTOBOT_API_TOKEN}
BASE_URL = "https://pay.crypt.bot/api"

async def create_rub_invoice(user_id: int, price_in_rub: float = 150.0):
    """Создает счет на 150 рублей (принимается USDT)"""
    url = f"{BASE_URL}/createInvoice"
    
    payload = {
        "currency_type": "fiat",
        "fiat": "RUB",                  # Клиент видит рубли
        "accepted_assets": "USDT",      # Принимается только USDT
        "amount": str(price_in_rub),    # Сумма 150
        "description": "VPN подписка J43",
        "payload": str(user_id),        # ID пользователя для вебхука
        "paid_btn_name": "openBot",
        "paid_btn_url": "https://t.me/j43NordicVpn_bot"
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload, headers=HEADERS) as response:
            res_data = await response.json()
            
            if res_data.get("ok"):
                invoice = res_data["result"]
                return invoice["bot_invoice_url"], invoice["invoice_id"]
            else:
                raise Exception(f"Ошибка создания счета: {res_data}")