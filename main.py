import uvicorn
from fastapi import FastAPI, Request
import google.generativeai as genai

# --- CẤU HÌNH ---
# Dán lại API Key của bạn vào đây (nhớ giữ bí mật)
GENAI_API_KEY = "AIzaSyA7PeA6P8wcuR5sxg9SrBeTzKtxdMjQBls"
genai.configure(api_key=GENAI_API_KEY)
model = genai.GenerativeModel("gemini-flash-latest")

app = FastAPI()

# --- GIẢ LẬP DATABASE (SAU NÀY BẠN SẼ DÙNG SQL THẬT) ---
# Đây là danh sách khách hàng thuê phần mềm của bạn
DATABASE_SHOPS = {
    "shop_ga_ran": {
        "name": "Gà Rán Bảo Bảo",
        "product": "Gà rán giòn cay, đùi gà chiên mắm",
        "style": "Vui vẻ, thèm ăn, dùng nhiều icon 🍗",
        "inventory": "Đùi gà còn 50 cái, Cánh gà hết hàng.",
    },
    "shop_thoi_trang": {
        "name": "Bảo Fashion",
        "product": "Áo thun, Quần Jean, Váy đầm",
        "style": "Sang chảnh, lịch sự, tôn trọng khách",
        "inventory": "Áo thun còn size L, Quần Jean còn màu Xanh.",
    },
}


@app.post("/webhook/{shop_id}")
async def chat_da_kenh(shop_id: str, request: Request):
    # 1. Kiểm tra xem Shop này có mua gói phần mềm của bạn chưa?
    shop_info = DATABASE_SHOPS.get(shop_id)

    if not shop_info:
        return {"reply": "Lỗi: Shop này chưa đăng ký dịch vụ!"}

    # 2. Lấy nội dung khách chat
    data = await request.json()
    user_msg = data.get("content", "")
    print(f"📩 Khách của [{shop_info['name']}] hỏi: {user_msg}")

    # 3. Kỹ thuật RAG: Nhồi thông tin của Shop vào đầu con AI
    prompt = f"""
    Bạn là nhân viên của shop: {shop_info["name"]}.
    - Sản phẩm bán: {shop_info["product"]}
    - Tình trạng kho: {shop_info["inventory"]}
    - Phong cách nói chuyện: {shop_info["style"]}
    
    Khách hàng hỏi: "{user_msg}"
    
    Hãy trả lời dựa trên tình trạng kho hàng ở trên. Nếu hết hàng phải báo hết.
    """

    # 4. Gửi cho AI xử lý
    response = model.generate_content(prompt)
    ai_reply = response.text

    print(f"🤖 AI trả lời cho [{shop_info['name']}]: {ai_reply}")
    return {"reply": ai_reply}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
