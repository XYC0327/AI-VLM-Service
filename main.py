import os
from dotenv import load_dotenv

def init_check():
    # 加载 .env
    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    
    if not api_key:
        print("❌ 环境配置失败：未找到 DASHSCOPE_API_KEY")
        return

    # 安全检查：只打印部分字符
    masked_key = f"{api_key[:4]}****{api_key[-4:]}"
    print(f"✅ 环境配置成功！")
    print(f"🔑 当前使用的 API Key 是: {masked_key}")
    
    # 验证库导入
    try:
        import dashscope
        import fastapi
        print(f"📦 核心工程库 (dashscope, fastapi) 已就绪")
    except ImportError as e:
        print(f"❌ 库缺失: {e}")

if __name__ == "__main__":
    init_check()