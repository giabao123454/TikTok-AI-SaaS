import uvicorn
import sqlite3
from fastapi import FastAPI, Request
from pydantic import BaseModel
import google.generativeai as genai

# --- CẤU HÌNH ---
GENAI_API_KEY = "AIzaSyA7PeA6P8wcuR5sxg9SrBeTzKtxdMjQBls"
genai.configure(api_key=GENAI_API_KEY)
model = genai.GenerativeModel("gemini-flash-latest")

app = FastAPI()


# --- PHẦN 1: DATABASE (SQLITE) ---
# Hàm kết nối và tạo bảng nếu chưa có
def init_db():
    conn = sqlite3.connect("data.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shops (
            id TEXT PRIMARY KEY,
            name TEXT,
            product TEXT,
            inventory TEXT,
            style TEXT
        )
    """)
    conn.commit()
    conn.close()


# Chạy hàm tạo bảng ngay khi khởi động
init_db()


# --- PHẦN 2: API ĐĂNG KÝ SHOP MỚI (Admin dùng) ---
class ShopModel(BaseModel):
    id: str
    name: str
    product: str
    inventory: str
    style: str


@app.post("/dang-ky")
async def dang_ky_shop(shop: ShopModel):
    conn = sqlite3.connect("data.db")
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO shops (id, name, product, inventory, style) VALUES (?, ?, ?, ?, ?)",
            (shop.id, shop.name, shop.product, shop.inventory, shop.style),
        )
        conn.commit()
        return {"status": "Thành công", "msg": f"Đã tạo shop {shop.name}"}
    except Exception as e:
        return {"status": "Lỗi", "msg": str(e)}
    finally:
        conn.close()


# --- PHẦN 3: WEBHOOK XỬ LÝ TIN NHẮN (AI) ---
@app.post("/webhook/{shop_id}")
async def chat_da_kenh(shop_id: str, request: Request):
    # 1. Tìm Shop trong Database
    conn = sqlite3.connect("data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops WHERE id=?", (shop_id,))
    shop_data = cursor.fetchone()
    conn.close()

    if not shop_data:
        return {"reply": "Lỗi: Shop ID không tồn tại hoặc chưa thanh toán!"}

    # shop_data trả về dạng tuple: (id, name, product, inventory, style)
    shop_name = shop_data[1]
    shop_product = shop_data[2]
    shop_inventory = shop_data[3]
    shop_style = shop_data[4]

    # 2. Lấy tin nhắn khách
    data = await request.json()
    user_msg = data.get("content", "")
    print(f"📩 Khách của [{shop_name}] hỏi: {user_msg}")

    # 3. Prompt AI thông minh
    prompt = f"""
    Bạn là nhân viên CSKH của: {shop_name}.
    - Sản phẩm chính: {shop_product}
    - Tồn kho hiện tại: {shop_inventory}
    - Phong cách: {shop_style}
    
    Khách hỏi: "{user_msg}"
    Hãy trả lời khéo léo. Nếu hết hàng hãy gợi ý món khác tương tự.
    """

    response = model.generate_content(prompt)
    ai_reply = response.text

    print(f"🤖 AI trả lời: {ai_reply}")
    return {"reply": ai_reply}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
