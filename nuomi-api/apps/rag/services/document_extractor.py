#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : document_extractor.py
# @IDE            : PyCharm
# @desc           : 文档提取服务

import os
import tempfile
from typing import Dict, Any
from pathlib import Path
import mimetypes


class DocumentExtractor:
    """
    文档提取服务
    支持多种文档格式的文本提取
    """

    def __init__(self):
        """初始化文档提取器"""
        self.supported_types = {
            'pdf': self._extract_pdf,
            'docx': self._extract_docx,
            'doc': self._extract_docx,
            'txt': self._extract_txt,
            'md': self._extract_markdown
        }

    async def extract(self, file_path: str, file_type: str = None) -> Dict[str, Any]:
        """
        提取文档内容

        Args:
            file_path: 文件路径
            file_type: 文件类型（可选，如果不提供则从文件名推断）

        Returns:
            {
                'content': str,        # 提取的文本内容
                'word_count': int,     # 字数统计
                'metadata': dict       # 文档元数据
            }
        """
        # 确定文件类型
        if not file_type:
            file_type = Path(file_path).suffix.lower().replace('.', '')

        if file_type not in self.supported_types:
            raise ValueError(f"不支持的文件类型: {file_type}")

        # 调用对应的提取方法
        extract_func = self.supported_types[file_type]
        content, metadata = await extract_func(file_path)

        # 计算字数
        word_count = len(content)

        return {
            'content': content,
            'word_count': word_count,
            'metadata': metadata or {}
        }

    async def _extract_pdf(self, file_path: str) -> tuple[str, Dict[str, Any]]:
        """
        提取 PDF 文档内容

        使用 pypdfium2 库进行 PDF 解析
        """
        try:
            import pypdfium2 as pdfium
        except ImportError:
            raise ImportError("请安装 pypdfium2: pip install pypdfium2")

        pdf = pdfium.PdfDocument(file_path)
        pages_text = []
        
        for page_num, page in enumerate(pdf, start=1):
            textpage = page.get_textpage()
            text = textpage.get_text_range()
            pages_text.append(text)
            textpage.close()
            page.close()

        content = "\n\n".join(pages_text)
        
        metadata = {
            'page_count': len(pdf),
            'format': 'pdf'
        }
        
        pdf.close()
        
        return content, metadata

    async def _extract_docx(self, file_path: str) -> tuple[str, Dict[str, Any]]:
        """
        提取 DOCX 文档内容

        使用 python-docx 库进行 DOCX 解析
        """
        try:
            from docx import Document
        except ImportError:
            raise ImportError("请安装 python-docx: pip install python-docx")

        doc = Document(file_path)
        
        # 提取段落文本
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        content = "\n\n".join(paragraphs)
        
        # 提取表格文本
        tables_text = []
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text.strip() for cell in row.cells])
                tables_text.append(row_text)
        
        if tables_text:
            content += "\n\n表格内容:\n" + "\n".join(tables_text)
        
        metadata = {
            'paragraph_count': len(doc.paragraphs),
            'table_count': len(doc.tables),
            'format': 'docx'
        }
        
        return content, metadata

    async def _extract_txt(self, file_path: str) -> tuple[str, Dict[str, Any]]:
        """
        提取 TXT 文件内容

        简单读取文本文件
        """
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
        content = None
        used_encoding = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                used_encoding = encoding
                break
            except (UnicodeDecodeError, LookupError):
                continue
        
        if content is None:
            raise ValueError("无法解析文件编码")
        
        metadata = {
            'encoding': used_encoding,
            'format': 'txt'
        }
        
        return content, metadata

    async def _extract_markdown(self, file_path: str) -> tuple[str, Dict[str, Any]]:
        """
        提取 Markdown 文件内容

        读取 Markdown 源文件
        """
        try:
            import markdown
        except ImportError:
            # 如果没有 markdown 库，就直接读取文本
            return await self._extract_txt(file_path)
        
        # 读取原始 Markdown 内容
        with open(file_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        # 可选：转换为纯文本（去除 Markdown 标记）
        # html = markdown.markdown(md_content)
        # 这里我们保留原始 Markdown 格式，因为对于 RAG 来说更有用
        
        metadata = {
            'format': 'markdown',
            'has_code_blocks': '```' in md_content,
            'has_links': '[' in md_content and '](' in md_content
        }
        
        return md_content, metadata

    async def extract_from_url(self, file_url: str, storage_type: str = 'minio') -> Dict[str, Any]:
        """
        从 URL 下载并提取文档内容

        Args:
            file_url: 文件 URL
            storage_type: 存储类型（minio/oss/local）

        Returns:
            提取结果字典
        """
        if storage_type == 'minio':
            return await self._extract_from_minio(file_url)
        elif storage_type == 'local':
            return await self.extract(file_url)
        else:
            raise ValueError(f"不支持的存储类型: {storage_type}")

    async def _extract_from_minio(self, file_url: str) -> Dict[str, Any]:
        """
        从 MinIO 下载文件并提取内容

        Args:
            file_url: MinIO 文件 URL

        Returns:
            提取结果字典
        """
        from application import settings
        from minio import Minio
        from urllib.parse import urlparse
        
        # 解析 URL 获取对象路径
        parsed = urlparse(file_url)
        # URL 格式: http://host:port/bucket/path/to/file
        path_parts = parsed.path.strip('/').split('/', 1)
        if len(path_parts) < 2:
            raise ValueError(f"无效的 MinIO URL: {file_url}")
        
        bucket = path_parts[0]
        object_name = path_parts[1]
        
        # 获取 MinIO 配置
        minio_config = getattr(settings, 'MINIO_CONFIG', {})
        endpoint = minio_config.get('endpoint', '127.0.0.1:9000')
        access_key = minio_config.get('access_key', 'minioadmin')
        secret_key = minio_config.get('secret_key', 'minioadmin')
        secure = minio_config.get('secure', False)
        
        # 创建 MinIO 客户端
        client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        
        # 从 URL 获取文件扩展名
        file_ext = Path(file_url).suffix
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        try:
            # 使用 MinIO SDK 下载文件
            client.fget_object(bucket, object_name, tmp_path)
            
            # 提取内容
            result = await self.extract(tmp_path)
            return result
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

