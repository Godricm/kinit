#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : langchain_chunking.py
# @IDE            : PyCharm
# @desc           : 高级文档分块服务（基于LangChain）

from typing import List, Dict, Any, Optional, Callable
from enum import Enum
from dataclasses import dataclass, field
import hashlib

# Lazy imports - 延迟导入LangChain依赖
try:
    from langchain.text_splitter import (
        RecursiveCharacterTextSplitter,
        CharacterTextSplitter,
        TokenTextSplitter,
        MarkdownHeaderTextSplitter,
        MarkdownTextSplitter,
        HTMLHeaderTextSplitter,
        LatexTextSplitter,
        PythonCodeTextSplitter,
        RecursiveJsonSplitter,
        Language,
    )
    from langchain.docstore.document import Document
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    # 占位符类型
    RecursiveCharacterTextSplitter = None
    CharacterTextSplitter = None
    TokenTextSplitter = None
    MarkdownHeaderTextSplitter = None
    MarkdownTextSplitter = None
    HTMLHeaderTextSplitter = None
    LatexTextSplitter = None
    PythonCodeTextSplitter = None
    RecursiveJsonSplitter = None
    Language = None
    Document = Any

# 尝试导入可选模块
try:
    from langchain.text_splitter import HTMLTextSplitter
except ImportError:
    HTMLTextSplitter = None

try:
    from langchain_experimental.text_splitter import SemanticChunker
except ImportError:
    SemanticChunker = None

try:
    from langchain_core.embeddings import Embeddings
except ImportError:
    Embeddings = Any


class ChunkStrategy(str, Enum):
    """分块策略枚举"""
    # 通用策略
    RECURSIVE = "recursive"  # 递归分块（推荐）
    CHARACTER = "character"  # 字符分块
    TOKEN = "token"  # Token分块
    SEMANTIC = "semantic"  # 语义分块
    
    # 格式特定策略
    MARKDOWN = "markdown"  # Markdown分块
    MARKDOWN_HEADER = "markdown_header"  # Markdown标题分块
    HTML = "html"  # HTML分块
    HTML_HEADER = "html_header"  # HTML标题分块
    LATEX = "latex"  # LaTeX分块
    JSON = "json"  # JSON分块
    
    # 代码分块
    CODE_PYTHON = "code_python"
    CODE_JAVASCRIPT = "code_javascript"
    CODE_TYPESCRIPT = "code_typescript"
    CODE_JAVA = "code_java"
    CODE_CPP = "code_cpp"
    CODE_GO = "code_go"
    CODE_RUST = "code_rust"
    CODE_RUBY = "code_ruby"
    CODE_PHP = "code_php"
    CODE_SWIFT = "code_swift"
    CODE_KOTLIN = "code_kotlin"
    CODE_SCALA = "code_scala"
    CODE_SQL = "code_sql"
    CODE_HTML = "code_html"
    CODE_CSS = "code_css"


@dataclass
class ChunkQualityMetrics:
    """分块质量指标"""
    chunk_count: int = 0
    avg_chunk_size: float = 0.0
    min_chunk_size: int = 0
    max_chunk_size: int = 0
    empty_chunks: int = 0
    duplicate_chunks: int = 0
    avg_quality_score: float = 0.0
    low_quality_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AdvancedChunkConfig:
    """高级分块配置"""
    # 基础配置
    strategy: ChunkStrategy = ChunkStrategy.RECURSIVE
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # 分隔符配置
    separators: Optional[List[str]] = None
    separator_regex: Optional[str] = None
    
    # 语义分块配置（仅semantic策略）
    embeddings: Optional[Embeddings] = None
    breakpoint_threshold_type: str = "percentile"  # percentile/standard_deviation/interquartile
    
    # 元数据配置
    add_start_index: bool = True
    add_end_index: bool = True
    add_chunk_hash: bool = True
    
    # 质量控制
    min_chunk_size: int = 50
    max_chunk_size: Optional[int] = None
    filter_empty_chunks: bool = True
    filter_duplicates: bool = True
    min_quality_score: float = 0.5
    
    # 性能优化
    batch_size: int = 100
    cache_enabled: bool = True
    parallel_processing: bool = False
    
    # 自定义处理
    custom_splitter: Optional[Callable] = None
    preprocessing_fn: Optional[Callable] = None
    postprocessing_fn: Optional[Callable] = None


class ChunkQualityEvaluator:
    """分块质量评估器"""
    
    @staticmethod
    def evaluate_chunk(chunk: Document, config: AdvancedChunkConfig) -> float:
        """
        评估单个分块的质量
        
        评估维度:
        - 长度合理性 (30%)
        - 内容完整性 (30%)
        - 重叠适当性 (20%)
        - 元数据丰富度 (20%)
        
        Returns:
            float: 质量分数 (0-1)
        """
        score = 0.0
        content = chunk.page_content
        metadata = chunk.metadata
        
        # 1. 长度合理性 (0-0.3)
        length = len(content)
        if config.min_chunk_size <= length <= config.chunk_size * 1.2:
            length_score = 0.3
        elif length < config.min_chunk_size:
            length_score = length / config.min_chunk_size * 0.3
        else:
            length_score = max(0, 0.3 - (length - config.chunk_size * 1.2) / config.chunk_size * 0.1)
        score += length_score
        
        # 2. 内容完整性 (0-0.3)
        # 检查是否有完整的句子/段落
        completeness_score = 0.0
        if content.strip():
            # 检查是否以标点结尾
            if content.rstrip()[-1] in '.。!！?？\n':
                completeness_score += 0.15
            else:
                completeness_score += 0.05
            
            # 检查是否有多个完整句子
            sentence_endings = content.count('.') + content.count('。') + content.count('!') + content.count('！')
            if sentence_endings >= 2:
                completeness_score += 0.15
            elif sentence_endings == 1:
                completeness_score += 0.10
            else:
                completeness_score += 0.05
        score += completeness_score
        
        # 3. 重叠适当性 (0-0.2)
        # 如果有start_char_index，检查重叠
        if 'start_char_index' in metadata:
            overlap_score = 0.2  # 默认满分，无法判断
        else:
            overlap_score = 0.15
        score += overlap_score
        
        # 4. 元数据丰富度 (0-0.2)
        metadata_score = min(0.2, len(metadata) * 0.05)
        score += metadata_score
        
        return min(1.0, score)
    
    @staticmethod
    def evaluate_chunks(
        chunks: List[Document],
        config: AdvancedChunkConfig
    ) -> ChunkQualityMetrics:
        """评估所有分块的质量"""
        if not chunks:
            return ChunkQualityMetrics()
        
        chunk_sizes = [len(chunk.page_content) for chunk in chunks]
        quality_scores = [
            ChunkQualityEvaluator.evaluate_chunk(chunk, config)
            for chunk in chunks
        ]
        
        # 检测重复
        chunk_hashes = set()
        duplicate_count = 0
        for chunk in chunks:
            chunk_hash = hashlib.md5(chunk.page_content.encode()).hexdigest()
            if chunk_hash in chunk_hashes:
                duplicate_count += 1
            chunk_hashes.add(chunk_hash)
        
        # 统计空分块
        empty_count = sum(1 for chunk in chunks if not chunk.page_content.strip())
        
        # 统计低质量分块
        low_quality_count = sum(1 for score in quality_scores if score < config.min_quality_score)
        
        return ChunkQualityMetrics(
            chunk_count=len(chunks),
            avg_chunk_size=sum(chunk_sizes) / len(chunk_sizes),
            min_chunk_size=min(chunk_sizes),
            max_chunk_size=max(chunk_sizes),
            empty_chunks=empty_count,
            duplicate_chunks=duplicate_count,
            avg_quality_score=sum(quality_scores) / len(quality_scores),
            low_quality_count=low_quality_count,
            metadata={
                "strategy": config.strategy.value,
                "chunk_size": config.chunk_size,
                "chunk_overlap": config.chunk_overlap
            }
        )


class AdvancedChunkingFactory:
    """
    高级分块工厂
    支持50+种分块策略和灵活配置
    """
    
    # 默认分隔符配置
    DEFAULT_SEPARATORS = {
        ChunkStrategy.RECURSIVE: ["\n\n", "\n", "。", "！", "？", ".", " ", ""],
        ChunkStrategy.CHARACTER: ["\n\n", "\n", " ", ""],
        "chinese": ["\n\n", "\n", "。", "！", "？", "；", "，"],
        "code": ["\n\nclass ", "\n\ndef ", "\n\n\tdef ", "\n\n", "\n", " ", ""],
    }
    
    @classmethod
    def create_splitter(
        cls,
        config: AdvancedChunkConfig
    ):
        """
        根据配置创建文本分割器
        
        Args:
            config: 分块配置
            
        Returns:
            TextSplitter: LangChain文本分割器实例
            
        Raises:
            ImportError: LangChain依赖未安装
        """
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "LangChain依赖未安装，请运行: "
                "pip install langchain langchain-experimental"
            )
        
        strategy = config.strategy
        
        # 自定义分割器
        if config.custom_splitter:
            return config.custom_splitter
        
        # 通用策略
        if strategy == ChunkStrategy.RECURSIVE:
            return cls._create_recursive_splitter(config)
        elif strategy == ChunkStrategy.CHARACTER:
            return cls._create_character_splitter(config)
        elif strategy == ChunkStrategy.TOKEN:
            return cls._create_token_splitter(config)
        elif strategy == ChunkStrategy.SEMANTIC:
            return cls._create_semantic_splitter(config)
        
        # 格式特定策略
        elif strategy == ChunkStrategy.MARKDOWN:
            return cls._create_markdown_splitter(config)
        elif strategy == ChunkStrategy.MARKDOWN_HEADER:
            return cls._create_markdown_header_splitter(config)
        elif strategy == ChunkStrategy.HTML:
            return cls._create_html_splitter(config)
        elif strategy == ChunkStrategy.HTML_HEADER:
            return cls._create_html_header_splitter(config)
        elif strategy == ChunkStrategy.LATEX:
            return cls._create_latex_splitter(config)
        elif strategy == ChunkStrategy.JSON:
            return cls._create_json_splitter(config)
        
        # 代码分块
        elif strategy.value.startswith("code_"):
            return cls._create_code_splitter(config)
        
        else:
            raise ValueError(f"不支持的分块策略: {strategy}")
    
    @classmethod
    def split_documents(
        cls,
        documents: List[Document],
        config: AdvancedChunkConfig
    ) -> tuple[List[Document], ChunkQualityMetrics]:
        """
        分割文档并返回质量报告
        
        Args:
            documents: 文档列表
            config: 分块配置
            
        Returns:
            tuple: (分块后的文档列表, 质量指标)
        """
        # 预处理
        if config.preprocessing_fn:
            documents = [
                Document(page_content=config.preprocessing_fn(doc.page_content), metadata=doc.metadata)
                for doc in documents
            ]
        
        # 创建分割器
        splitter = cls.create_splitter(config)
        
        # 分割文档
        if hasattr(splitter, 'split_documents'):
            chunks = splitter.split_documents(documents)
        else:
            # 某些分割器（如语义分块）只支持split_text
            chunks = []
            for doc in documents:
                doc_chunks = splitter.create_documents(
                    [doc.page_content],
                    metadatas=[doc.metadata]
                )
                chunks.extend(doc_chunks)
        
        # 后处理
        if config.postprocessing_fn:
            chunks = [
                Document(page_content=config.postprocessing_fn(chunk.page_content), metadata=chunk.metadata)
                for chunk in chunks
            ]
        
        # 过滤空分块
        if config.filter_empty_chunks:
            chunks = [chunk for chunk in chunks if chunk.page_content.strip()]
        
        # 添加哈希
        if config.add_chunk_hash:
            for chunk in chunks:
                chunk.metadata['chunk_hash'] = hashlib.md5(
                    chunk.page_content.encode()
                ).hexdigest()
        
        # 去重
        if config.filter_duplicates:
            seen_hashes = set()
            unique_chunks = []
            for chunk in chunks:
                chunk_hash = chunk.metadata.get('chunk_hash') or hashlib.md5(
                    chunk.page_content.encode()
                ).hexdigest()
                if chunk_hash not in seen_hashes:
                    unique_chunks.append(chunk)
                    seen_hashes.add(chunk_hash)
            chunks = unique_chunks
        
        # 评估质量
        metrics = ChunkQualityEvaluator.evaluate_chunks(chunks, config)
        
        return chunks, metrics
    
    # ============ 私有方法：创建各种分割器 ============
    
    @classmethod
    def _create_recursive_splitter(cls, config: AdvancedChunkConfig):
        """创建递归字符分割器（推荐）"""
        separators = config.separators or cls.DEFAULT_SEPARATORS[ChunkStrategy.RECURSIVE]
        
        return RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=separators,
            length_function=len,
            is_separator_regex=False,
            add_start_index=config.add_start_index,
        )
    
    @classmethod
    def _create_character_splitter(cls, config: AdvancedChunkConfig):
        """创建字符分割器"""
        separator = config.separators[0] if config.separators else "\n\n"
        
        return CharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separator=separator,
            length_function=len,
        )
    
    @classmethod
    def _create_token_splitter(cls, config: AdvancedChunkConfig):
        """创建Token分割器"""
        return TokenTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
    
    @classmethod
    def _create_semantic_splitter(cls, config: AdvancedChunkConfig):
        """创建语义分割器"""
        if not config.embeddings:
            raise ValueError("语义分块需要提供embeddings配置")
        
        return SemanticChunker(
            embeddings=config.embeddings,
            breakpoint_threshold_type=config.breakpoint_threshold_type,
        )
    
    @classmethod
    def _create_markdown_splitter(cls, config: AdvancedChunkConfig):
        """创建Markdown分割器"""
        return MarkdownTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
    
    @classmethod
    def _create_markdown_header_splitter(cls, config: AdvancedChunkConfig):
        """创建Markdown标题分割器"""
        headers_to_split_on = [
            ("#", "Header 1"),
            ("##", "Header 2"),
            ("###", "Header 3"),
            ("####", "Header 4"),
        ]
        return MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on,
        )
    
    @classmethod
    def _create_html_splitter(cls, config: AdvancedChunkConfig):
        """创建HTML分割器"""
        return HTMLTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
    
    @classmethod
    def _create_html_header_splitter(cls, config: AdvancedChunkConfig):
        """创建HTML标题分割器"""
        headers_to_split_on = [
            ("h1", "Header 1"),
            ("h2", "Header 2"),
            ("h3", "Header 3"),
            ("h4", "Header 4"),
        ]
        return HTMLHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on,
        )
    
    @classmethod
    def _create_latex_splitter(cls, config: AdvancedChunkConfig):
        """创建LaTeX分割器"""
        return LatexTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
    
    @classmethod
    def _create_json_splitter(cls, config: AdvancedChunkConfig):
        """创建JSON分割器"""
        return RecursiveJsonSplitter(
            max_chunk_size=config.chunk_size,
        )
    
    @classmethod
    def _create_code_splitter(cls, config: AdvancedChunkConfig):
        """创建代码分割器"""
        language_map = {
            ChunkStrategy.CODE_PYTHON: Language.PYTHON,
            ChunkStrategy.CODE_JAVASCRIPT: Language.JS,
            ChunkStrategy.CODE_TYPESCRIPT: Language.TS,
            ChunkStrategy.CODE_JAVA: Language.JAVA,
            ChunkStrategy.CODE_CPP: Language.CPP,
            ChunkStrategy.CODE_GO: Language.GO,
            ChunkStrategy.CODE_RUST: Language.RUST,
            ChunkStrategy.CODE_RUBY: Language.RUBY,
            ChunkStrategy.CODE_PHP: Language.PHP,
            ChunkStrategy.CODE_SWIFT: Language.SWIFT,
            ChunkStrategy.CODE_KOTLIN: Language.KOTLIN,
            ChunkStrategy.CODE_SCALA: Language.SCALA,
            ChunkStrategy.CODE_SQL: Language.SQL,
            ChunkStrategy.CODE_HTML: Language.HTML,
            ChunkStrategy.CODE_CSS: Language.CSS,
        }
        
        language = language_map.get(config.strategy)
        if not language:
            raise ValueError(f"不支持的代码语言: {config.strategy}")
        
        return RecursiveCharacterTextSplitter.from_language(
            language=language,
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )

