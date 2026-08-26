# 多模态 AI 影像分析服务

这是一个基于 FastAPI 和通义千问视觉大模型 (VLM) 构建的影像分析后端系统。

## 🚀 核心特性
- **双模态输入**：支持图片 URL 引用及本地图片二进制上传。
- **结构化输出**：AI 自动返回标准 JSON 格式，包含 summary, objects, scene_type 等字段。
- **工业级标准**：包含文件类型校验、大小限制、异常捕获及环境变量解耦。
- **自动文档**：集成 Swagger UI，支持一键接口调试。

## 🛠️ 技术栈
- **后端框架**: FastAPI
- **AI 模型**: Qwen-VL-Plus (Alibaba DashScope)
- **环境管理**: Conda + Dotenv
- **版本控制**: Git
