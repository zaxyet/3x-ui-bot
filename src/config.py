from pydantic import BaseModel
from typing import List, Dict

class Config(BaseModel):
    BOT_TOKEN: str = "8867709860:AAFyTJt57p6o0mQaZSDLK7J0eRYIn6cw9_o"
    ADMINS: List[int] = [6527796263, 710335355]
    
    # 👇 ТОКЕН ОТ CRYPTOBOT 👇
    CRYPTO_PAY_TOKEN: str = "660536:AA3HfYYdgzocD4hIHMVJFmuzphkjxXavIsO"
    
    XUI_API_URL: str = "https://82.117.84.102:38921"
    XUI_HOST: str = "82.117.84.102"
    XUI_BASE_PATH: str = "wltkjD3Lc2G5xmXPIL" 
    
    XUI_USERNAME: str = "root"
    XUI_PASSWORD: str = "Q02Tl70bXPhm"
    XUI_COOKIE: str = "MTc5MjkzMDE4NXxEdi1MQkFFQ180d0FBUkFCRUFBQV80el9qQUFEQm5OMGNtbHVad3dNQUFwRFUxSkdYMVJQUzBWT0JuTjBjbWx1Wnd3dEFDdFBVMkpaTnpsV1VtaERlRm96WkRBNFkyVmlOMFowZFRONU1rMUxTRnBNYm5WME5rOXRUVVZrVW1KekJuTjBjbWx1Wnd3TUFBcE1UMGRKVGw5VlUwVlNBMmx1ZEFRQ0FBUUdjM1J5YVc1bkRBMEFDMHhQUjBsT1gwVlFUME5JQldsdWREWTBCQUlBQmc9PXxLwPX-O3wXM7yqqR8vqf5uIOWUJvi89TVKhHE9QM6lLg=="
    
    INBOUND_ID: int = 2
    TRIAL_DAYS: int = 5 

    SUB_BASE_URL: str = "https://j43NordicVpn.my.to:4444/w1ienm3zkluldx4l" 

    REALITY_PUBLIC_KEY: str = "MHJwQ-mh4yLCjinWwRNyDFo4znjU6MooQlQJ6MuC6xg"
    REALITY_FINGERPRINT: str = "firefox"
    REALITY_SNI: str = "amd.com"
    REALITY_SHORT_ID: str = "61"
    REALITY_SPIDER_X: str = "/"

    PRICES: Dict[int, Dict[str, int]] = {
        1: {"base_price": 150, "discount_percent": 0}
    }

    def calculate_price(self, months: int) -> int:
        if months not in self.PRICES: return 0
        info = self.PRICES[months]
        return info["base_price"] - (info["base_price"] * info["discount_percent"] // 100)

config = Config()