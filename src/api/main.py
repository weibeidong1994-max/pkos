"""PKOS - Personal Knowledge Operating System
统一的个人知识操作系统
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
import logging
import yaml

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Config:
    """配置加载器"""
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                "config", "config.yaml"
            )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
    
    def get(self, key: str, default=None):
        """获取配置值"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default


config = Config()


from src.llm.client import LLMClient
from src.storage.markdown_storage import MarkdownStorage
from src.core.message_handler import MessageHandler
from src.compile.compiler import CompileEngine
from src.spark.spark_engine import SparkEngine
from src.output.output_engine import OutputEngine
from src.onepager.onepager_engine import OnepagerEngine
from src.minimax_mcp.minimax_client import MiniMaxMCPClient
from src.ingest.ingest_engine import IngestEngine


storage: MarkdownStorage = None
llm_client: LLMClient = None
message_handler: MessageHandler = None
compile_engine: CompileEngine = None
spark_engine: SparkEngine = None
output_engine: OutputEngine = None
onepager_engine: OnepagerEngine = None
mcp_client: MiniMaxMCPClient = None
ingest_engine: IngestEngine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global storage, llm_client, message_handler, compile_engine, spark_engine, output_engine, onepager_engine, mcp_client, ingest_engine
    
    logger.info("🚀 启动 PKOS 服务...")
    
    paths_config = config._config.get('paths', {})
    base_path = Path(__file__).parent.parent.parent
    data_dir = base_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    
    storage = MarkdownStorage(str(data_dir))
    storage.ensure_directories()
    logger.info("✅ 存储目录已初始化")
    
    llm_config = config.get('llm.primary', {})
    llm_client = LLMClient(
        provider=llm_config.get('provider', 'openai'),
        model=llm_config.get('model'),
        api_key=llm_config.get('api_key'),
        max_tokens=llm_config.get('max_tokens', 4096),
        base_url=llm_config.get('base_url')
    )
    logger.info("✅ LLM 客户端已初始化")
    
    compile_engine = CompileEngine(storage, llm_client)
    spark_engine = SparkEngine(storage, llm_client)
    output_engine = OutputEngine(storage, llm_client, config)
    onepager_engine = OnepagerEngine(llm_client, config)
    message_handler = MessageHandler(storage, llm_client, compile_engine, output_engine)
    
    # 初始化 MCP 客户端
    mcp_enabled = config.get('mcp.enabled', False)
    if mcp_enabled:
        mcp_config = config.get('mcp.minimax', {})
        api_key = mcp_config.get('api_key') or llm_config.get('api_key')
        mcp_client = MiniMaxMCPClient(
            api_key=api_key,
            api_host=mcp_config.get('api_host', 'https://api.minimaxi.com'),
            command=mcp_config.get('command', 'uvx'),
            timeout=mcp_config.get('timeout', 60.0),
        )
        logger.info("✅ MCP 客户端已初始化")
    else:
        logger.info("ℹ️ MCP 功能已禁用")

    ingest_engine = IngestEngine(
        storage=storage,
        mcp_client=mcp_client,
        output_engine=output_engine,
    )
    logger.info("✅ Ingest 引擎已初始化")

    logger.info("✅ PKOS 服务已启动")
    
    yield
    
    logger.info("👋 PKOS 服务已关闭")


app = FastAPI(
    title="PKOS - Personal Knowledge Operating System",
    description="统一的个人知识操作系统",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ContentItem(BaseModel):
    """Content 数组项"""
    type: str = Field(..., description="text | image | video | link | file")
    data: str = Field(..., description="内容数据或 URL")
    meta: dict = Field(default_factory=dict, description="附加元数据")


class MessageEnvelopeRequest(BaseModel):
    """OpenClaw 消息信封"""
    msg_id: str
    user_id: str
    chat_id: str
    timestamp: int
    content: List[ContentItem]


class OutputRequest(BaseModel):
    """输出请求"""
    query: str
    genre: Optional[str] = None
    channel: Optional[str] = None
    source_topics: Optional[List[str]] = None
    extra_instructions: Optional[str] = None


class OnepagerRequest(BaseModel):
    """Onepager 请求"""
    content: str = Field(..., description="要转换的内容（Markdown 或纯文本）")
    title: str = Field(..., description="标题")
    size: Optional[str] = Field("portrait", description="尺寸: portrait/landscape/square")
    style: Optional[str] = Field("modern_business", description="设计风格: cyber/modern_business/fresh/neumorphism/memphis/soft_ui")
    density: Optional[str] = Field("medium", description="信息密度: low/medium/high")


class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., description="搜索查询词，建议 3-5 个关键词")


class UnderstandImageRequest(BaseModel):
    """图片理解请求"""
    image_url: str = Field(..., description="图片路径或 URL，支持本地路径或 HTTP/HTTPS URL")
    prompt: Optional[str] = Field("请详细描述这张图片的内容", description="分析要求/提问")


class IngestRequest(BaseModel):
    """SNS 内容采集请求"""
    source: str = Field(..., description="来源平台: xiaohongshu / weibo / zhihu / jike / twitter")
    url: str = Field(..., description="原始分享链接")
    title: str = Field(..., description="笔记/文章标题")
    text: str = Field("", description="正文内容")
    images: List[str] = Field(default_factory=list, description="图片本地路径列表")
    image_urls: List[str] = Field(default_factory=list, description="图片远程 URL 列表")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    chat_id: str = Field("hermes-session", description="对话 ID")
    intent_prefix: str = Field("保存：", description="意图前缀")
    timestamp: Optional[int] = Field(None, description="时间戳")
    msg_id: Optional[str] = Field(None, description="消息 ID")


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "PKOS",
        "version": "2.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "ok",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/agent/receive")
async def agent_receive(envelope: MessageEnvelopeRequest, background_tasks: BackgroundTasks):
    """
    接收 OpenClaw 转发的消息信封
    
    - 同步阶段：<500ms，立即返回确认
    - 异步阶段：知识处理后回调通知
    """
    try:
        result = await message_handler.handle_envelope_sync(
            msg_id=envelope.msg_id,
            user_id=envelope.user_id,
            chat_id=envelope.chat_id,
            timestamp=envelope.timestamp,
            content=[item.model_dump() for item in envelope.content]
        )
        
        background_tasks.add_task(
            message_handler.process_envelope_async,
            envelope.msg_id,
            result["inbox_id"],
            result["msg_type"],
            envelope.chat_id
        )
        
        logger.info(f"[agent/receive] 收到消息 {envelope.msg_id}，类型: {result['msg_type']}")
        
        return {
            "status": "received",
            "inbox_id": result["inbox_id"],
            "msg_type": result["msg_type"]
        }
    
    except Exception as e:
        logger.error(f"[agent/receive] 处理失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/output")
async def create_output(request: OutputRequest, background_tasks: BackgroundTasks):
    """
    创建输出任务
    
    支持手动触发输出任务
    """
    try:
        result = await output_engine.create_output(
            query=request.query,
            genre=request.genre,
            channel=request.channel,
            source_topics=request.source_topics or [],
            extra_instructions=request.extra_instructions
        )
        
        return result
    
    except Exception as e:
        logger.error(f"[api/output] 创建输出任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/retry/{inbox_id}")
async def retry_output(inbox_id: str, background_tasks: BackgroundTasks):
    """
    重新处理指定的 inbox 消息
    
    用于处理失败或超时的消息，支持重新生成输出
    """
    try:
        entry = storage.load_inbox(inbox_id)
        if not entry:
            raise HTTPException(status_code=404, detail=f"Inbox 条目不存在: {inbox_id}")
        
        logger.info(f"[retry] 重新处理 inbox: {inbox_id}")
        
        background_tasks.add_task(
            message_handler.process_envelope_async,
            f"retry-{inbox_id}",
            inbox_id,
            entry.type
        )
        
        return {
            "status": "retry_started",
            "inbox_id": inbox_id,
            "message": "✅ 已开始重新处理"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[retry] 重试失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/compile")
async def compile_inbox():
    """
    手动触发编译任务
    将 inbox 中的原始记录编译到 wiki
    """
    try:
        min_items = config.get('compile.min_inbox_items', 1)
        result = await compile_engine.compile_all(min_items=min_items)
        return result
    
    except Exception as e:
        logger.error(f"[api/compile] 编译失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/onepager")
async def create_onepager(request: OnepagerRequest):
    """
    生成 OnePage 信息图
    
    将内容转换为精美的单页可视化海报
    """
    try:
        result = await onepager_engine.generate_onepage(
            content=request.content,
            title=request.title,
            size=request.size,
            style=request.style,
            density=request.density
        )
        
        return result
    
    except Exception as e:
        logger.error(f"[api/onepager] 生成 OnePage 失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/onepager/styles")
async def get_onepager_styles():
    """获取可用的 OnePage 设计风格"""
    return onepager_engine.get_available_styles()


@app.get("/api/onepager/sizes")
async def get_onepager_sizes():
    """获取可用的 OnePage 尺寸"""
    return onepager_engine.get_available_sizes()


@app.get("/api/onepager/densities")
async def get_onepager_densities():
    """获取可用的 OnePage 信息密度"""
    return onepager_engine.get_available_densities()


@app.post("/api/search")
async def search(request: SearchRequest):
    """
    使用 MiniMax MCP 进行网络搜索
    
    返回结构化搜索结果，包含标题、链接、摘要和日期。
    需要 config.yaml 中 mcp.enabled 为 true。
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP 客户端未初始化，请在 config.yaml 中启用 mcp.enabled")
    
    try:
        result = await mcp_client.web_search(query=request.query)
        if not result.get("success"):
            raise HTTPException(status_code=500, detail=result.get("error", "搜索失败"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[api/search] 搜索失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/understand_image")
async def understand_image(request: UnderstandImageRequest):
    """
    使用 MiniMax MCP 分析图片内容
    
    支持本地文件路径或 HTTP/HTTPS URL。
    图片格式: JPEG, PNG, GIF, WebP（最大 20MB）
    需要 config.yaml 中 mcp.enabled 为 true。
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP 客户端未初始化，请在 config.yaml 中启用 mcp.enabled")
    
    try:
        result = await mcp_client.understand_image(
            image_url=request.image_url,
            prompt=request.prompt,
        )
        if not result.get("success"):
            raise HTTPException(status_code=500, detail=result.get("error", "图片分析失败"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[api/understand_image] 图片分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ingest")
async def ingest_sns_content(request: IngestRequest, background_tasks: BackgroundTasks):
    """
    SNS 内容采集端点

    接收 Hermes 抓取的结构化内容（标题、正文、图片路径等），
    同步保存到 inbox，异步执行图片 OCR 和可选文章生成。
    """
    if not ingest_engine:
        raise HTTPException(status_code=503, detail="Ingest 引擎未初始化")

    try:
        payload = request.model_dump()

        # 同步阶段：保存到 inbox
        result = await ingest_engine.process_sync(payload)

        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message", "处理失败"))

        # 异步阶段：OCR + 可选输出
        ingest_id = result["ingest_id"]
        background_tasks.add_task(
            ingest_engine.process_async,
            ingest_id,
            payload,
            request.intent_prefix,
        )

        logger.info(f"[api/ingest] 收到 SNS 内容: {request.source} - {request.title[:30]}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[api/ingest] 处理失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/mcp/health")
async def mcp_health():
    """
    MCP 健康检查
    
    测试 MiniMax MCP 服务器连接并返回可用工具列表。
    """
    if not mcp_client:
        return {
            "enabled": False,
            "status": "disabled",
            "message": "MCP 功能未启用，请在 config.yaml 中设置 mcp.enabled: true"
        }
    
    try:
        result = await mcp_client.health_check()
        return {
            "enabled": True,
            "status": "ok" if result.get("success") else "error",
            "available_tools": result.get("available_tools", []),
            "error": result.get("error"),
        }
    except Exception as e:
        logger.error(f"[api/mcp/health] MCP 健康检查失败: {e}")
        return {
            "enabled": True,
            "status": "error",
            "available_tools": [],
            "error": str(e),
        }


if __name__ == "__main__":
    import uvicorn
    
    server_config = config.get('server', {})
    host = server_config.get('host', '0.0.0.0')
    port = server_config.get('port', 8001)
    
    uvicorn.run(app, host=host, port=port)
