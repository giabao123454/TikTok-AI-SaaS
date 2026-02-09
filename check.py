import google.generativeai as genai

# Dán API Key của bạn vào đây
GENAI_API_KEY = "AIzaSyA7PeA6P8wcuR5sxg9SrBeTzKtxdMjQBls"
genai.configure(api_key=GENAI_API_KEY)

print("Đang hỏi Google xem có model nào...")
try:
    for m in genai.list_models():
        if "generateContent" in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Lỗi rồi: {e}")
