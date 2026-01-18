#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : text_chunker.py
# @IDE            : PyCharm
# @desc           : 文本分段服务（支持多种分块策略）

from typing import List, Dict, Any, Optional
import re
from loguru import logger


class TextChunker:
    """
    文本分段服务
    将长文本分割成适合向量化的小段
    支持多种分块策略：recursive（递归）、markdown、semantic（语义）
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separator: str = "\n\n",
        strategy: str = "recursive"
    ):
        """
        初始化文本分段器

        Args:
            chunk_size: 每段的最大字符数
            chunk_overlap: 段与段之间的重叠字符数
            separator: 分段分隔符
            strategy: 分块策略（recursive/markdown/semantic）
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separator = separator
        self.strategy = strategy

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

        # 根据策略选择分块方式
        if self.strategy == "markdown":
            chunks = self._markdown_chunk(text)
            chunk_method = "markdown"
        elif self.strategy == "semantic":
            chunks = self._semantic_chunk(text)
            chunk_method = "semantic"
        else:  # recursive（默认）
            chunks = self._smart_chunk(text)
            chunk_method = "recursive"
        
        logger.info(f"使用 {chunk_method} 策略分块，生成 {len(chunks)} 个分段")
        
        # 组装结果
        result = []
        for idx, chunk_text in enumerate(chunks):
            chunk_data = {
                'content': chunk_text.strip(),
                'position': idx,
                'word_count': len(chunk_text.strip()),
                'metadata': {
                    **(metadata or {}),
                    'chunk_method': chunk_method,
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

    def _markdown_chunk(self, text: str) -> List[str]:
        """
        Markdown 分块策略
        
        根据 Markdown 标题结构进行分块，保持文档层级完整性
        """
        # Markdown 标题正则
        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        
        # 找到所有标题及其位置
        headings = []
        for match in heading_pattern.finditer(text):
            level = len(match.group(1))
            title = match.group(2).strip()
            start = match.start()
            headings.append({
                'level': level,
                'title': title,
                'start': start
            })
        
        if not headings:
            # 没有 Markdown 标题，退回到普通分块
            return self._smart_chunk(text)
        
        # 按标题切分文档
        sections = []
        for i, heading in enumerate(headings):
            start = heading['start']
            end = headings[i + 1]['start'] if i + 1 < len(headings) else len(text)
            section_text = text[start:end].strip()
            
            if section_text:
                sections.append({
                    'level': heading['level'],
                    'title': heading['title'],
                    'content': section_text
                })
        
        # 处理第一个标题之前的内容
        if headings[0]['start'] > 0:
            intro = text[:headings[0]['start']].strip()
            if intro:
                sections.insert(0, {
                    'level': 0,
                    'title': 'Introduction',
                    'content': intro
                })
        
        # 合并小节，拆分大节
        chunks = []
        current_chunk = ""
        current_context = []  # 存储当前层级上下文
        
        for section in sections:
            section_content = section['content']
            
            # 如果单个 section 就超过 chunk_size，需要拆分
            if len(section_content) > self.chunk_size:
                # 先保存当前块
                if current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = ""
                
                # 拆分大 section，保留标题上下文
                header_line = f"{'#' * section['level']} {section['title']}\n\n" if section['level'] > 0 else ""
                sub_chunks = self._split_long_paragraph(section_content)
                
                for j, sub_chunk in enumerate(sub_chunks):
                    # 第一个子块包含完整标题，后续子块添加 "(续)" 标记
                    if j == 0:
                        chunks.append(sub_chunk)
                    else:
                        context_prefix = f"[{section['title']} - 续]\n\n" if section['title'] else ""
                        chunks.append(context_prefix + sub_chunk)
            else:
                # 尝试合并小 section
                if len(current_chunk) + len(section_content) + 2 <= self.chunk_size:
                    if current_chunk:
                        current_chunk += "\n\n" + section_content
                    else:
                        current_chunk = section_content
                else:
                    # 保存当前块，开始新块
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = section_content
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk)
        
        # 添加重叠
        if self.chunk_overlap > 0 and len(chunks) > 1:
            chunks = self._add_overlap(chunks)
        
        return chunks

    def _semantic_chunk(self, text: str) -> List[str]:
        """
        语义分块策略
        
        基于句子边界和语义相似度进行分块，保持语义完整性
        优先在句子边界切分，避免打断语义单元
        """
        # 首先按句子分割
        sentences = self._split_into_sentences(text)
        
        if not sentences:
            return []
        
        # 使用滑动窗口算法，基于语义边界合并句子
        chunks = []
        current_chunk = ""
        current_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 检查是否是语义边界（段落开头、列表项、标题等）
            is_semantic_boundary = self._is_semantic_boundary(sentence, current_sentences)
            
            # 如果加入这个句子会超过 chunk_size
            if len(current_chunk) + len(sentence) + 1 > self.chunk_size:
                # 保存当前块
                if current_chunk:
                    chunks.append(current_chunk)
                
                # 如果单个句子就超过限制，强制分割
                if len(sentence) > self.chunk_size:
                    sub_chunks = self._force_split(sentence)
                    chunks.extend(sub_chunks[:-1])  # 添加除最后一个外的所有
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                    current_sentences = [current_chunk] if current_chunk else []
                else:
                    current_chunk = sentence
                    current_sentences = [sentence]
            else:
                # 检查是否应该在语义边界处开始新块
                if is_semantic_boundary and len(current_chunk) > self.chunk_size * 0.5:
                    # 当前块已经足够大，且遇到语义边界，开始新块
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = sentence
                    current_sentences = [sentence]
                else:
                    # 继续合并
                    if current_chunk:
                        current_chunk += " " + sentence
                    else:
                        current_chunk = sentence
                    current_sentences.append(sentence)
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk)
        
        # 添加重叠
        if self.chunk_overlap > 0 and len(chunks) > 1:
            chunks = self._add_overlap(chunks)
        
        return chunks

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        将文本分割成句子
        支持中英文标点
        """
        # 中英文句子分隔符
        sentence_endings = r'([。！？.!?])'
        
        # 分割文本
        parts = re.split(sentence_endings, text)
        
        # 重新组合句子和标点
        sentences = []
        for i in range(0, len(parts) - 1, 2):
            sentence = parts[i] + (parts[i + 1] if i + 1 < len(parts) else "")
            if sentence.strip():
                sentences.append(sentence.strip())
        
        # 处理最后一个可能没有标点的部分
        if len(parts) % 2 == 1 and parts[-1].strip():
            sentences.append(parts[-1].strip())
        
        return sentences

    def _is_semantic_boundary(self, sentence: str, previous_sentences: List[str]) -> bool:
        """
        判断当前句子是否是语义边界
        
        语义边界特征：
        1. 新段落开头（以缩进或空行开头）
        2. 列表项（以数字、字母或符号开头）
        3. 标题（以 # 开头或全大写）
        4. 转折词开头
        """
        if not sentence:
            return False
        
        # 列表项模式
        list_patterns = [
            r'^\d+[.、)）]\s',        # 1. 或 1、 或 1) 或 1）
            r'^[a-zA-Z][.、)）]\s',   # a. 或 a、
            r'^[-•●○]\s',            # - 或 • 或 ● 或 ○
            r'^\*\s',                 # * 开头
        ]
        
        for pattern in list_patterns:
            if re.match(pattern, sentence):
                return True
        
        # 标题模式（Markdown）
        if sentence.startswith('#'):
            return True
        
        # 转折词/连接词开头
        transition_words = [
            '但是', '然而', '不过', '可是', '尽管', '虽然',
            '因此', '所以', '于是', '总之', '综上所述',
            '首先', '其次', '最后', '另外', '此外', '同时',
            'However', 'But', 'Therefore', 'Thus', 'Moreover',
            'Furthermore', 'In addition', 'Finally', 'First', 'Second',
        ]
        
        for word in transition_words:
            if sentence.startswith(word):
                return True
        
        return False

