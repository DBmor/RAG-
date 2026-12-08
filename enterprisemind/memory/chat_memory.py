"""Conversational memory: a windowed chat history (last N messages).
Chat history lives here, NOT in ChromaDB - Chroma is for company knowledge.
"""
from langchain_core.chat_history import InMemoryChatMessageHistory

import config


def new_history() -> InMemoryChatMessageHistory:
    return InMemoryChatMessageHistory()


def recent_messages(history: InMemoryChatMessageHistory) -> list:
    """Only the last HISTORY_WINDOW messages go to the LLM (keeps cost and noise low)."""
    return history.messages[-config.HISTORY_WINDOW:]


def remember(history: InMemoryChatMessageHistory, question: str, answer: str) -> None:
    history.add_user_message(question)
    history.add_ai_message(answer)
