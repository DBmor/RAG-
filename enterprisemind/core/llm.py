"""The only place that creates Gemini clients. Swap models here and nowhere else."""
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

import config


def get_chat_model() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=config.CHAT_MODEL, temperature=0)


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(model=config.EMBED_MODEL)
