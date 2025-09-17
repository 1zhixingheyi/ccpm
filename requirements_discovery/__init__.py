"""
Requirements Discovery Simple - 简化独立模块

完全自包含的需求发现模块，不依赖任何外部组件。
所有功能集成在一个独立包中，可以直接使用pip安装。

版本: 1.0.0
作者: lianghuakaifa_v2开发团队
许可证: MIT
"""

# 版本信息
__version__ = "1.0.0"
__author__ = "lianghuakaifa_v2开发团队"
__license__ = "MIT"

# 主要导出接口
__all__ = [
    # 核心组件
    "RequirementEngine",
    "RequirementStorage",
    "RequirementWebApp",

    # 便捷函数
    "create_engine",
    "create_storage",
    "create_web_app",

    # 数据模型
    "RequirementData",
    "ExtractionResult",

    # 版本信息
    "__version__",
    "__author__",
    "__license__",
]

# 延迟导入，避免循环依赖
def create_engine(config=None):
    """创建需求提取引擎"""
    from .engine import RequirementEngine
    return RequirementEngine(config or {})

def create_storage(database_url=None, **kwargs):
    """创建存储管理器"""
    from .storage import RequirementStorage
    return RequirementStorage(database_url or "sqlite:///requirements.db", **kwargs)

def create_web_app(engine=None, storage=None, **kwargs):
    """创建Web应用"""
    from .web import RequirementWebApp
    return RequirementWebApp(engine, storage, **kwargs)

# 数据模型
class RequirementData:
    """简化的需求数据模型"""
    def __init__(self, title="", description="", source="manual", **kwargs):
        self.title = title
        self.description = description
        self.source = source
        self.confidence = kwargs.get('confidence', 1.0)
        self.priority = kwargs.get('priority', 'medium')
        self.category = kwargs.get('category', 'functional')
        self.status = kwargs.get('status', 'discovered')
        self.tags = kwargs.get('tags', [])
        self.metadata = kwargs.get('metadata', {})
        for k, v in kwargs.items():
            if not hasattr(self, k):
                setattr(self, k, v)

class ExtractionResult:
    """简化的提取结果模型"""
    def __init__(self, requirements=None, total_files=0, successful=0, **kwargs):
        self.requirements = requirements or []
        self.total_files = total_files
        self.successful = successful
        self.failed = kwargs.get('failed', 0)
        self.processing_time = kwargs.get('processing_time', 0.0)

# 延迟导入类
class _LazyLoader:
    def __init__(self, module_name, class_name):
        self.module_name = module_name
        self.class_name = class_name
        self._class = None

    def __call__(self, *args, **kwargs):
        if self._class is None:
            module = __import__(f"{__name__}.{self.module_name}", fromlist=[self.class_name])
            self._class = getattr(module, self.class_name)
        return self._class(*args, **kwargs)

# 延迟加载的类
RequirementEngine = _LazyLoader("engine", "RequirementEngine")
RequirementStorage = _LazyLoader("storage", "RequirementStorage")
RequirementWebApp = _LazyLoader("web", "RequirementWebApp")