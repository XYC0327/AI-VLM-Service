import os
import shutil
import uuid
import json
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
import dashscope
from dashscope import MultiModalConversation
from dotenv import load_dotenv

load_dotenv()
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")

app = FastAPI(title="AI 多模态影像分析系统")

TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

# --- 任务 A: 定义结构化 Prompt 模板 ---
# 这样无论用户问什么，AI 都会尝试以 JSON 格式回答，方便后续程序处理
STRUCTURED_PROMPT_SUFFIX = """
\n请严格按照以下 JSON 格式回答，不要有任何开场白或解释文字：
{
  "summary": "一句话总结描述",
  "objects": ["物体1", "物体2"],
  "scene_type": "场景类型(如遥感/室内/街道)",
  "details": "详细分析"
}
"""

@app.get("/")
def home():
    return {"message": "AI 影像后端已就绪", "docs": "/docs"}

def call_vlm_api(image_path: str, user_prompt: str):
    # 合并用户问题和结构化要求
    final_prompt = user_prompt + STRUCTURED_PROMPT_SUFFIX
    
    messages = [
        {"role": "user", "content": [{"image": image_path}, {"text": final_prompt}]}
    ]
    response = MultiModalConversation.call(model='qwen-vl-plus', messages=messages)
    
    if response.status_code == 200:
        raw_text = response.output.choices[0].message.content[0]['text']
        # 尝试清理可能出现的 Markdown 代码块标记 ```json ... ```
        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
        try:
            return json.loads(clean_text) # 转化为 Python 字典
        except:
            return {"raw_output": raw_text, "status": "json_parse_error"}
    else:
        raise Exception(f"AI 调用失败: {response.message}")

class UrlRequest(BaseModel):
    image_url: str
    prompt: str = "描述这张图"

@app.post("/analyze/url")
async def analyze_by_url(request: UrlRequest):
    try:
        result = call_vlm_api(request.image_url, request.prompt)
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/upload")
async def analyze_by_upload(
    prompt: str = Form("描述这张图"), 
    file: UploadFile = File(...)
):
    # --- 任务 B: 增加工程化异常拦截 ---
    # 1. 校验文件类型
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只允许上传图片文件")

    file_extension = os.path.splitext(file.filename)[1]
    temp_filename = f"{uuid.uuid4()}{file_extension}"
    temp_path = os.path.join(TEMP_DIR, temp_filename)

    try:
        # 2. 保存文件
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 3. 校验文件大小 (简单示例：限制 5MB)
        if os.path.getsize(temp_path) > 5 * 1024 * 1024:
            raise Exception("文件超过 5MB 限制")

        abs_path = f"file:///{os.path.abspath(temp_path)}"
        result = call_vlm_api(abs_path, prompt)
        return {"status": "success", "filename": file.filename, "result": result}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)