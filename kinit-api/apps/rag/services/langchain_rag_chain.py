#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : langchain_rag_chain.py
# @IDE            : PyCharm
# @desc           : LangChain对话式RAG链服务

from typing import List, Dict, Any, Optional, AsyncIterator
from enum import Enum

from langchain.chains import (
    ConversationalRetrievalChain,
    RetrievalQA,
)
from langchain.chains.conversational_retrieval.base import BaseConversationalRetrievalChain
from langchain.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
    PromptTemplate,
)
from langchain.memory import ConversationBufferMemory, ConversationBufferWindowMemory
from langchain_core.retrievers import BaseRetriever
from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_core.output_parsers import StrOutputParser


class RAGMode(str, Enum):
    """RAG模式枚举"""
    SIMPLE = "simple"  # 简单QA
    CONVERSATIONAL = "conversational"  # 对话式（带历史）
    REFINE = "refine"  # 逐步精炼
    MAP_REDUCE = "map_reduce"  # 映射归约（处理长文档）


class ConversationalRAGChain:
    """
    对话式RAG链
    支持多轮对话、历史记忆、来源引用
    """
    
    def __init__(
        self,
        llm: BaseLanguageModel,
        retriever: BaseRetriever,
        mode: RAGMode = RAGMode.CONVERSATIONAL,
        memory_type: str = "buffer",
        memory_k: int = 5,
        return_source_documents: bool = True,
        verbose: bool = False,
        **kwargs
    ):
        """
        初始化对话式RAG链
        
        Args:
            llm: 语言模型
            retriever: 检索器
            mode: RAG模式
            memory_type: 记忆类型（buffer/window）
            memory_k: 记忆窗口大小
            return_source_documents: 是否返回来源文档
            verbose: 是否详细输出
        """
        self.llm = llm
        self.retriever = retriever
        self.mode = mode
        self.return_source_documents = return_source_documents
        self.verbose = verbose
        
        # 创建记忆
        self.memory = self._create_memory(memory_type, memory_k)
        
        # 创建RAG链
        self.chain = self._create_chain(**kwargs)
    
    def _create_memory(
        self,
        memory_type: str,
        memory_k: int
    ):
        """创建对话记忆"""
        if memory_type == "window":
            return ConversationBufferWindowMemory(
                k=memory_k,
                memory_key="chat_history",
                return_messages=True,
                output_key="answer"
            )
        else:  # buffer
            return ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True,
                output_key="answer"
            )
    
    def _create_chain(
        self,
        custom_prompt: Optional[str] = None,
        **kwargs
    ) -> BaseConversationalRetrievalChain:
        """创建RAG链"""
        
        if self.mode == RAGMode.SIMPLE:
            return self._create_simple_qa_chain(custom_prompt, **kwargs)
        
        elif self.mode == RAGMode.CONVERSATIONAL:
            return self._create_conversational_chain(custom_prompt, **kwargs)
        
        elif self.mode == RAGMode.REFINE:
            return self._create_refine_chain(custom_prompt, **kwargs)
        
        elif self.mode == RAGMode.MAP_REDUCE:
            return self._create_map_reduce_chain(custom_prompt, **kwargs)
        
        else:
            raise ValueError(f"不支持的RAG模式: {self.mode}")
    
    def _create_simple_qa_chain(
        self,
        custom_prompt: Optional[str] = None,
        **kwargs
    ):
        """创建简单QA链（无历史）"""
        
        # 默认提示词
        if not custom_prompt:
            custom_prompt = """使用以下上下文信息回答问题。如果你不知道答案，就说不知道，不要编造答案。

上下文信息:
{context}

问题: {question}

有用的回答:"""
        
        prompt = PromptTemplate(
            template=custom_prompt,
            input_variables=["context", "question"]
        )
        
        return RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.retriever,
            return_source_documents=self.return_source_documents,
            chain_type_kwargs={"prompt": prompt},
            verbose=self.verbose
        )
    
    def _create_conversational_chain(
        self,
        custom_prompt: Optional[str] = None,
        **kwargs
    ):
        """创建对话式RAG链（带历史）"""
        
        # 系统提示词
        if not custom_prompt:
            system_template = """你是一个专业的AI助手，基于提供的上下文信息回答用户问题。

规则:
1. 仅基于提供的上下文信息回答问题
2. 如果上下文中没有相关信息，明确告知用户
3. 保持回答简洁、准确、有帮助
4. 可以结合对话历史理解用户意图
5. 如果可能，引用信息来源

上下文信息:
{context}
"""
        else:
            system_template = custom_prompt
        
        # 创建提示词模板
        qa_prompt = ChatPromptTemplate.from_messages([
            ("system", system_template),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}"),
        ])
        
        # 创建对话式检索链
        return ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=self.retriever,
            memory=self.memory,
            return_source_documents=self.return_source_documents,
            combine_docs_chain_kwargs={"prompt": qa_prompt},
            verbose=self.verbose,
            **kwargs
        )
    
    def _create_refine_chain(
        self,
        custom_prompt: Optional[str] = None,
        **kwargs
    ):
        """创建精炼链（逐步优化答案）"""
        
        return RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="refine",
            retriever=self.retriever,
            return_source_documents=self.return_source_documents,
            verbose=self.verbose
        )
    
    def _create_map_reduce_chain(
        self,
        custom_prompt: Optional[str] = None,
        **kwargs
    ):
        """创建Map-Reduce链（处理大量文档）"""
        
        return RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="map_reduce",
            retriever=self.retriever,
            return_source_documents=self.return_source_documents,
            verbose=self.verbose
        )
    
    async def arun(
        self,
        query: str,
        chat_history: Optional[List[tuple]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        异步执行RAG查询
        
        Args:
            query: 用户查询
            chat_history: 对话历史 [(human, ai), ...]
            
        Returns:
            Dict: {
                "answer": str,
                "source_documents": List[Document],
                "chat_history": List[tuple]
            }
        """
        if self.mode == RAGMode.SIMPLE:
            # 简单QA模式
            result = await self.chain.ainvoke({"query": query})
            return {
                "answer": result["result"],
                "source_documents": result.get("source_documents", []),
                "chat_history": []
            }
        else:
            # 对话模式
            if chat_history:
                # 加载历史到memory
                for human, ai in chat_history:
                    self.memory.chat_memory.add_user_message(human)
                    self.memory.chat_memory.add_ai_message(ai)
            
            result = await self.chain.ainvoke({"question": query})
            
            return {
                "answer": result["answer"],
                "source_documents": result.get("source_documents", []),
                "chat_history": self.memory.load_memory_variables({})["chat_history"]
            }
    
    async def astream(
        self,
        query: str,
        chat_history: Optional[List[tuple]] = None,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        异步流式执行RAG查询
        
        Yields:
            Dict: 流式响应块
        """
        # 加载历史
        if chat_history and self.mode != RAGMode.SIMPLE:
            for human, ai in chat_history:
                self.memory.chat_memory.add_user_message(human)
                self.memory.chat_memory.add_ai_message(ai)
        
        # 流式执行
        if self.mode == RAGMode.SIMPLE:
            async for chunk in self.chain.astream({"query": query}):
                yield chunk
        else:
            async for chunk in self.chain.astream({"question": query}):
                yield chunk
    
    def clear_memory(self):
        """清除对话记忆"""
        self.memory.clear()


class LCELRAGChain:
    """
    使用LCEL（LangChain Expression Language）构建的RAG链
    更灵活、可组合性更强
    """
    
    def __init__(
        self,
        llm: BaseLanguageModel,
        retriever: BaseRetriever,
        system_prompt: Optional[str] = None
    ):
        """
        初始化LCEL RAG链
        
        Args:
            llm: 语言模型
            retriever: 检索器
            system_prompt: 系统提示词
        """
        self.llm = llm
        self.retriever = retriever
        
        # 默认系统提示词
        if not system_prompt:
            system_prompt = """你是一个专业的AI助手。基于以下上下文信息回答用户问题。

上下文信息:
{context}

如果上下文中没有相关信息，明确告知用户。"""
        
        # 构建提示词模板
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{question}"),
        ])
        
        # 构建LCEL链
        self.chain = self._build_chain()
    
    def _build_chain(self):
        """构建LCEL链"""
        
        # 定义检索和格式化上下文的函数
        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)
        
        # 构建链: 检索 -> 格式化 -> LLM -> 解析
        rag_chain = (
            RunnableParallel(
                context=self.retriever | format_docs,
                question=RunnablePassthrough(),
                chat_history=lambda x: x.get("chat_history", [])
            )
            | self.prompt
            | self.llm
            | StrOutputParser()
        )
        
        return rag_chain
    
    async def arun(
        self,
        query: str,
        chat_history: Optional[List] = None,
        **kwargs
    ) -> str:
        """
        异步执行RAG查询
        
        Args:
            query: 用户查询
            chat_history: 对话历史（LangChain消息格式）
            
        Returns:
            str: AI回答
        """
        return await self.chain.ainvoke({
            "question": query,
            "chat_history": chat_history or []
        })
    
    async def astream(
        self,
        query: str,
        chat_history: Optional[List] = None,
        **kwargs
    ) -> AsyncIterator[str]:
        """
        异步流式执行RAG查询
        
        Yields:
            str: 流式响应块
        """
        async for chunk in self.chain.astream({
            "question": query,
            "chat_history": chat_history or []
        }):
            yield chunk


class RAGChainFactory:
    """RAG链工厂"""
    
    @classmethod
    def create_chain(
        cls,
        llm: BaseLanguageModel,
        retriever: BaseRetriever,
        mode: RAGMode = RAGMode.CONVERSATIONAL,
        use_lcel: bool = False,
        **kwargs
    ):
        """
        创建RAG链
        
        Args:
            llm: 语言模型
            retriever: 检索器
            mode: RAG模式
            use_lcel: 是否使用LCEL（更现代的实现）
            **kwargs: 其他配置参数
            
        Returns:
            RAG链实例
        """
        if use_lcel:
            return LCELRAGChain(
                llm=llm,
                retriever=retriever,
                system_prompt=kwargs.get("system_prompt")
            )
        else:
            return ConversationalRAGChain(
                llm=llm,
                retriever=retriever,
                mode=mode,
                **kwargs
            )
    
    @classmethod
    def create_conversational_chain(
        cls,
        llm: BaseLanguageModel,
        retriever: BaseRetriever,
        memory_k: int = 5,
        **kwargs
    ) -> ConversationalRAGChain:
        """快捷方式：创建对话式RAG链"""
        return ConversationalRAGChain(
            llm=llm,
            retriever=retriever,
            mode=RAGMode.CONVERSATIONAL,
            memory_k=memory_k,
            **kwargs
        )
    
    @classmethod
    def create_simple_qa_chain(
        cls,
        llm: BaseLanguageModel,
        retriever: BaseRetriever,
        **kwargs
    ) -> ConversationalRAGChain:
        """快捷方式：创建简单QA链"""
        return ConversationalRAGChain(
            llm=llm,
            retriever=retriever,
            mode=RAGMode.SIMPLE,
            **kwargs
        )








