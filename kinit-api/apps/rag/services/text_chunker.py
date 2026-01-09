#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : text_chunker.py
# @IDE            : PyCharm
# @desc           : 文本分段服务

from typing import List, Dict, Any
import re


class TextChunker:
    """
    文本分段服务
    将长文本分割成适合向量化的小段
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separator: str = "\n\n"
    ):
        """
        初始化文本分段器

        Args:
            chunk_size: 每段的最大字符数
            chunk_overlap: 段与段之间的重叠字符数
            separator: 分段分隔符
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separator = separator

    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        将文本分段

        Args:
            text: 要分段的文本
            metadata: 原始文档的元数据

        Returns:
            分段列表，每个分段包含:
            {
                'content': str,        # 分段内容
                'position': int,       # 分段位置
                'word_count': int,     # 字数
                'metadata': dict       # 元数据
            }
        """
        if not text or not text.strip():
            return []

        # 使用智能分段策略
        chunks = self._smart_chunk(text)
        
        # 组装结果
        result = []
        for idx, chunk_text in enumerate(chunks):
            chunk_data = {
                'content': chunk_text.strip(),
                'position': idx,
                'word_count': len(chunk_text.strip()),
                'metadata': {
                    **(metadata or {}),
                    'chunk_method': 'smart',
                    'chunk_size': self.chunk_size,
                    'chunk_overlap': self.chunk_overlap
                }
            }
            result.append(chunk_data)
        
        return result

    def _smart_chunk(self, text: str) -> List[str]:
        """
        智能分段策略

        优先按段落分割，如果段落过长则进一步分割
        """
        # 首先按段落分割
        paragraphs = text.split(self.separator)
        
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # 如果当前段落加上新段落不超过限制，就合并
            if len(current_chunk) + len(para) + len(self.separator) <= self.chunk_size:
                if current_chunk:
                    current_chunk += self.separator + para
                else:
                    current_chunk = para
            else:
                # 如果当前块不为空，先保存
                if current_chunk:
                    chunks.append(current_chunk)
                
                # 如果单个段落就超过限制，需要进一步分割
                if len(para) > self.chunk_size:
                    sub_chunks = self._split_long_paragraph(para)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = para
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk)
        
        # 添加重叠
        if self.chunk_overlap > 0 and len(chunks) > 1:
            chunks = self._add_overlap(chunks)
        
        return chunks

    def _split_long_paragraph(self, paragraph: str) -> List[str]:
        """
        分割过长的段落

        使用句子边界进行分割
        """
        # 按句子分割（中文句号、英文句号、问号、感叹号）
        sentences = re.split(r'([。！？\.\!\?])', paragraph)
        
        # 重新组合句子和标点
        sentences = [''.join(i) for i in zip(sentences[0::2], sentences[1::2] + [''])]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if not sentence.strip():
                continue
            
            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                
                # 如果单个句子就超过限制，强制分割
                if len(sentence) > self.chunk_size:
                    chunks.extend(self._force_split(sentence))
                    current_chunk = ""
                else:
                    current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks

    def _force_split(self, text: str) -> List[str]:
        """
        强制分割文本（用于处理超长句子）
        """
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - self.chunk_overlap
        
        return chunks

    def _add_overlap(self, chunks: List[str]) -> List[str]:
        """
        为分段添加重叠部分

        重叠有助于保持上下文连贯性
        """
        if not chunks or len(chunks) < 2:
            return chunks
        
        overlapped_chunks = [chunks[0]]
        
        for i in range(1, len(chunks)):
            prev_chunk = chunks[i - 1]
            current_chunk = chunks[i]
            
            # 从前一个块的末尾提取重叠部分
            overlap_text = prev_chunk[-self.chunk_overlap:] if len(prev_chunk) > self.chunk_overlap else prev_chunk
            
            # 添加到当前块的开头
            overlapped_chunk = overlap_text + " " + current_chunk
            overlapped_chunks.append(overlapped_chunk)
        
        return overlapped_chunks

    def chunk_by_tokens(self, text: str, max_tokens: int = 500, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        按 Token 数量分段（用于 OpenAI 等模型）

        Args:
            text: 要分段的文本
            max_tokens: 每段的最大 token 数
            metadata: 元数据

        Returns:
            分段列表
        """
        try:
            import tiktoken
        except ImportError:
            # 如果没有 tiktoken，退回到字符数分段
            return self.chunk(text, metadata)
        
        # 使用 GPT 的编码器
        encoding = tiktoken.get_encoding("cl100k_base")
        
        # 将文本编码为 tokens
        tokens = encoding.encode(text)
        
        chunks = []
        start = 0
        overlap_tokens = int(max_tokens * 0.1)  # 10% 重叠
        
        while start < len(tokens):
            end = start + max_tokens
            chunk_tokens = tokens[start:end]
            chunk_text = encoding.decode(chunk_tokens)
            
            chunk_data = {
                'content': chunk_text.strip(),
                'position': len(chunks),
                'word_count': len(chunk_text.strip()),
                'metadata': {
                    **(metadata or {}),
                    'chunk_method': 'token',
                    'max_tokens': max_tokens,
                    'token_count': len(chunk_tokens)
                }
            }
            chunks.append(chunk_data)
            
            start = end - overlap_tokens
        
        return chunks

