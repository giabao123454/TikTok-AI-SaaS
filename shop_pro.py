import uvicorn
import sqlite3
import hmac
import hashlib
from fastapi import FastAPI, Request, HTTPException, Header
from pydantic import BaseModel
import google.generativeai as genai

# --- CẤU HÌNH (QUAN TRỌNG) ---
# 1. Dán App Secret của bạn vào trong dấu ngoặc kép bên dưới:
APP_SECRET = "89e08934372c2bbb231b0be104d5df2fe344878f"

# 2. API Key Gemini (Giữ nguyên của bạn)
GENAI_API_KEY = "AIzaSyA7PeA6P8wcuR5sxg9SrBeTzKtxdMjQBls"
genai.configure(api_key=GENAI_API_KEY)
model = genai.GenerativeModel("gemini-flash-latest")

app = FastAPI()


# --- PHẦN 1: DATABASE (SQLITE) ---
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


init_db()


# --- PHẦN 2: API ĐĂNG KÝ SHOP MỚI ---
class ShopModel(BaseModel):
    id: str
    name: str
    product: str
    inventory: str
    style: str


@app.get("/")
def read_root():
    return {"message": "Server TikTok AI đang chạy ngon lành!"}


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


# --- HÀM KIỂM TRA CHỮ KÝ TIKTOK (BẢO MẬT) ---
def verify_signature(body: bytes, signature: str):
    if not APP_SECRET:
        print("⚠️ Cảnh báo: Chưa cấu hình APP_SECRET")
        return True  # Tạm bỏ qua nếu chưa điền key (để test)

    # Thuật toán HMAC-SHA256 của TikTok
    expected_sig = hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()

    # So sánh chữ ký (dùng compare_digest để chống tấn công timing)
    return hmac.compare_digest(expected_sig, signature)


# --- PHẦN 3: WEBHOOK XỬ LÝ TIN NHẮN ---
@app.post("/webhook/{shop_id}")
async def chat_da_kenh(
    shop_id: str, request: Request, authorization: str = Header(None)
):
    # 1. Đọc dữ liệu thô (để check chữ ký)
    raw_body = await request.body()
    try:
        data = await request.json()
    except:
        data = {}

    print(f"📩 Webhook nhận được từ Shop [{shop_id}]")
    print(f"🔍 Headers Auth: {authorization}")

    # 2. Xử lý xác thực (Verification) từ TikTok
    # Khi bạn bấm Verify trên TikTok, nó sẽ gửi request test.
    # Mình trả về 200 OK luôn để nó xác nhận thành công.
    if data == {} or not data:
        print("✅ TikTok đang kiểm tra đường truyền (Verification Ping)")
        return {"status": "ok"}

    # 3. Tìm Shop trong Database
    conn = sqlite3.connect("data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM shops WHERE id=?", (shop_id,))
    shop_data = cursor.fetchone()
    conn.close()

    if not shop_data:
        print(f"❌ Lỗi: Shop ID {shop_id} chưa đăng ký")
        return {"reply": "Shop chưa kích hoạt"}

    shop_name = shop_data[1]
    shop_product = shop_data[2]
    shop_inventory = shop_data[3]
    shop_style = shop_data[4]

    # 4. Lấy nội dung tin nhắn (Cần lọc kỹ vì JSON TikTok rất phức tạp)
    # Cấu trúc JSON TikTok thường nằm sâu trong tầng data -> messages
    user_msg = "Khách thả tim/sticker"  # Mặc định

    # Đây là đoạn bóc tách tin nhắn cơ bản, tùy theo cấu trúc thực tế của TikTok gửi về
    try:
        if "entry" in data:  # Cấu trúc thường thấy của webhook
            user_msg = str(data)  # Tạm thời lấy cả cục để AI đọc
    except:
        pass

    # Nếu data đơn giản (lúc test bằng tay)
    if "content" in data:
        user_msg = data.get("content")

    print(f"💬 Nội dung: {user_msg}")

    # 5. Prompt AI
    prompt = f"""
    Bạn là AI của shop: {shop_name}.
    - Bán: {shop_product}
    - Kho: {shop_inventory}
    - Style: {shop_style}
    
    Khách nhắn: "{user_msg}"
    
    Hãy trả lời ngắn gọn, chốt đơn ngay.
    """

    try:
        response = model.generate_content(prompt)
        ai_reply = response.text
    except:
        ai_reply = "Xin lỗi, AI đang bận chút xíu."

    print(f"🤖 Trả lời: {ai_reply}")
    return {"reply": ai_reply}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
