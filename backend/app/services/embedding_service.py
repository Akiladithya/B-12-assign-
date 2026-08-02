import os
import logging
import requests
from typing import List, Union
from openai import OpenAI
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.openai_client = None
        self.openai_offline = False
        self.ollama_offline = False
        self.gemini_offline = False
        if settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            
    def get_provider_and_model(self, model: str = None) -> tuple[str, str]:
        """
        Determine the embedding provider and model name based on current settings.
        """
        active_model = model or settings.MODEL_NAME
        model_lower = active_model.lower()
        if model_lower in ["local", "local_onnx", "onnx"]:
            return "local_onnx", "onnx-minilm-l6-v2"
        elif settings.GEMINI_API_KEY and "gemini" in model_lower:
            return "gemini", "models/gemini-embedding-2"
        elif settings.OPENAI_API_KEY and (model_lower.startswith("gpt") or model_lower.startswith("claude")):
            return "openai", "text-embedding-3-small"
        elif settings.OLLAMA_URL and not model_lower.startswith("gemini") and not model_lower.startswith("gpt"):
            return "ollama", "nomic-embed-text"
        else:
            return "local_onnx", "onnx-minilm-l6-v2"

    def get_embedding(self, text: str, model: str = None) -> List[float]:
        """
        Generate embedding for a single text chunk.
        """
        provider, emb_model = self.get_provider_and_model(model)

        if provider == "local_onnx":
            try:
                import chromadb.utils.embedding_functions as ef
                onnx_ef = ef.ONNXMiniLM_L6_V2()
                result = onnx_ef([text])
                return result[0]
            except Exception as e:
                logger.error(f"Local ONNX embedding failed: {e}. Falling back to zero-vectors.")
                return [0.0] * 384

        if provider == "gemini":
            import time
            retries = 10
            backoff = 2.0
            for attempt in range(retries):
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=settings.GEMINI_API_KEY)
                    result = genai.embed_content(
                        model=emb_model,
                        content=text,
                        task_type="retrieval_document"
                    )
                    return result['embedding']
                except Exception as e:
                    if "429" in str(e) or "quota" in str(e).lower() or "limit" in str(e).lower():
                        logger.warning(f"Gemini embedding hit rate limit (attempt {attempt+1}/{retries}). Retrying in {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2.0
                    else:
                        logger.error(f"Gemini embedding failed: {e}")
                        break
            return [0.0] * 3072

        if provider == "openai":
            if self.openai_offline:
                return [0.0] * 1536
            try:
                if not self.openai_client:
                    self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                response = self.openai_client.embeddings.create(
                    input=[text],
                    model=emb_model
                )
                return response.data[0].embedding
            except Exception as e:
                logger.error(f"OpenAI embedding failed: {e}. Caching offline status.")
                self.openai_offline = True
                return [0.0] * 1536

        if provider == "ollama":
            if self.ollama_offline:
                return [0.0] * 1536
            try:
                response = requests.post(
                    f"{settings.OLLAMA_URL}/api/embed",
                    json={"model": emb_model, "input": text},
                    timeout=2
                )
                if response.status_code == 200:
                    return response.json()["embeddings"][0]
                
                response = requests.post(
                    f"{settings.OLLAMA_URL}/api/embeddings",
                    json={"model": emb_model, "prompt": text},
                    timeout=2
                )
                if response.status_code == 200:
                    return response.json()["embedding"]
                
                raise Exception(f"Ollama returned status code {response.status_code}")
            except Exception as e:
                logger.error(f"Ollama embedding failed: {e}. Caching offline status.")
                self.ollama_offline = True
                return [0.0] * 1536

        if provider == "gemini":
            return [0.0] * 3072
        elif provider == "local_onnx":
            return [0.0] * 384
        else:
            return [0.0] * 1536

    def get_embeddings(self, texts: List[str], model: str = None) -> List[List[float]]:
        """
        Batch generate embeddings using the appropriate API.
        """
        provider, emb_model = self.get_provider_and_model(model)

        if provider == "local_onnx":
            try:
                import chromadb.utils.embedding_functions as ef
                onnx_ef = ef.ONNXMiniLM_L6_V2()
                return onnx_ef(texts)
            except Exception as e:
                logger.error(f"Local ONNX batch embedding failed: {e}. Falling back to zero-vectors.")
                return [[0.0] * 384 for _ in texts]

        if provider == "gemini":
            import time
            retries = 10
            backoff = 2.0
            for attempt in range(retries):
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=settings.GEMINI_API_KEY)
                    result = genai.embed_content(
                        model=emb_model,
                        content=texts,
                        task_type="retrieval_document"
                    )
                    return result['embedding']
                except Exception as e:
                    if "429" in str(e) or "quota" in str(e).lower() or "limit" in str(e).lower():
                        logger.warning(f"Gemini batch embedding hit rate limit (attempt {attempt+1}/{retries}). Retrying in {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2.0
                    else:
                        logger.error(f"Gemini batch embedding failed: {e}")
                        break
            return [[0.0] * 3072 for _ in texts]

        if provider == "openai" and not self.openai_offline:
            try:
                if not self.openai_client:
                    self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                response = self.openai_client.embeddings.create(
                    input=texts,
                    model=emb_model
                )
                return [item.embedding for item in response.data]
            except Exception as e:
                logger.error(f"OpenAI batch embedding failed: {e}. Caching offline status.")
                self.openai_offline = True
                return [[0.0] * 1536 for _ in texts]

        # For Ollama and fallbacks, map get_embedding over list
        return [self.get_embedding(text, model) for text in texts]

embedding_service = EmbeddingService()
