import os
import uuid
import json
import logging
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
import dashscope
from dashscope import MultiModalConversation
from dotenv import load_dotenv
from fastapi.concurrency import run_in_threadpool

# 配置日志：确保编码为 utf-8
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AI-App")

load_dotenv()
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")

app = FastAPI(title="AI 影像分析系统")

TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

STRUCTURED_PROMPT_SUFFIX = """
\n请严格按照以下 JSON 格式回答，不要有任何辅助文字：
{
  "summary": "一句话描述",
  "objects": ["物体1"],
  "scene_type": "场景类型",
  "details": "详细分析"
}
"""

@app.get("/")
async def home():
    return {"message": "ready", "docs": "/docs"}

def sync_dashscope_call(image_path, prompt):
    # 核心修复：确保路径使用正斜杠 /
    fixed_path = image_path.replace("\\", "/")
    messages = [{"role": "user", "content": [{"image": fixed_path}, {"text": prompt}]}]
    return MultiModalConversation.call(model='qwen-vl-plus', messages=messages)

async def call_vlm_api(image_path: str, user_prompt: str):
    final_prompt = user_prompt + STRUCTURED_PROMPT_SUFFIX
    logger.info(f"准备调用 API，路径: {image_path}")
    
    try:
        # 使用线程池执行同步请求
        response = await run_in_threadpool(sync_dashscope_call, image_path, final_prompt)
        
        if response.status_code == 200:
            raw_text = response.output.choices[0].message.content[0]['text']
            clean_text = raw_text.replace("```json", "").replace("```", "").strip()
            logger.info("API 返回成功")
            return json.loads(clean_text)
        else:
            logger.error(f"API 报错: {response.code} - {response.message}")
            raise Exception(response.message)
    except Exception as e:
        logger.error(f"发生异常: {str(e)}")
        raise e

class UrlRequest(BaseModel):
    image_url: str
    prompt: str = "描述这张图"

@app.post("/analyze/url")
async def analyze_by_url(request: UrlRequest):
    try:
        result = await call_vlm_api(request.image_url, request.prompt)
        return {"status": "success", "result": result}
    except Exception as e:
        return {"status": "error", "reason": str(e)}

@app.post("/analyze/upload")
async def analyze_by_upload(prompt: str = Form("描述这张图"), file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only images allowed")

    # 使用绝对路径并规范化
    ext = os.path.splitext(file.filename)[1]
    save_path = os.path.abspath(os.path.join(TEMP_DIR, f"{uuid.uuid4()}{ext}"))
    
    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
        
        # 构造 file:/// 协议路径
        file_url = f"file:///{save_path}"
        result = await call_vlm_api(file_url, prompt)
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"处理失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(save_path):
            os.remove(save_path)