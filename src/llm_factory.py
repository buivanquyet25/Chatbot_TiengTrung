# src/llm_factory.py
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from config import LLM_PROVIDER, GOOGLE_API_KEY, OPENAI_API_KEY

def get_llm(temperature=0.3):
    """
    Factory tạo LLM dựa trên biến LLM_PROVIDER trong file .env.
    temperature=0.3 giúp AI tập trung vào tài liệu giáo trình, hạn chế sáng tạo lan man.
    """
    if LLM_PROVIDER == "gemini":
        if not GOOGLE_API_KEY:
            raise ValueError("Thiếu GOOGLE_API_KEY trong file .env")
        print("🤖 Đang sử dụng mô hình: Google Gemini (gemini-3-flash-preview)")
        return ChatGoogleGenerativeAI(
            model="gemini-3-flash-preview",
            google_api_key=GOOGLE_API_KEY,
            temperature=temperature,
            convert_system_message_to_human=True
        )
    elif LLM_PROVIDER == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("Thiếu OPENAI_API_KEY trong file .env")
        print("🤖 Đang sử dụng mô hình: OpenAI GPT-4o-mini")
        return ChatOpenAI(
            model="gpt-4o-mini",
            openai_api_key=OPENAI_API_KEY,
            temperature=temperature
        )
    else:
        raise ValueError(f"Không hỗ trợ provider: {LLM_PROVIDER}")

# --- KIỂM THỬ ĐỘC LẬP ---
if __name__ == "__main__":
    try:
        llm = get_llm()
        response = llm.invoke("Xin chào, hãy chào lại tôi bằng tiếng Trung kèm pinyin.")
        print("Phản hồi thử nghiệm từ AI:")
        print(response.content)
    except Exception as e:
        print(f"Lỗi kết nối LLM (Kiểm tra lại API Key trong .env): {e}")