import json
import logging
import requests
from typing import List, Dict, Generator
from openai import OpenAI
from anthropic import Anthropic
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

class LLMManager:
    def __init__(self):
        self._init_clients()
        
    def _init_clients(self):
        """Initialize API clients for OpenAI, Anthropic, Gemini, and Local OpenAI if keys/urls are present."""
        self.openai_client = None
        self.anthropic_client = None
        self.local_openai_client = None
        
        if settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        if settings.ANTHROPIC_API_KEY:
            self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
            except Exception as e:
                logger.error(f"Failed to initialize Gemini API SDK: {e}")
        if settings.LOCAL_OPENAI_URL:
            self.local_openai_client = OpenAI(
                base_url=settings.LOCAL_OPENAI_URL,
                api_key="lm-studio"
            )

    def get_provider(self, model_name: str) -> str:
        """Determines the LLM provider based on the model name."""
        name_lower = model_name.lower()
        if "gpt" in name_lower or "o1" in name_lower or "o3" in name_lower:
            return "openai"
        elif "claude" in name_lower:
            return "anthropic"
        elif "gemini" in name_lower:
            return "gemini"
        elif "local" in name_lower:
            return "local_openai"
        else:
            return "ollama"

    def stream_chat(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str = ""
    ) -> Generator[str, None, None]:
        """
        Streams response tokens from the chosen model.
        Converts generic message formats to provider-specific formats automatically.
        """
        provider = self.get_provider(model_name)
        logger.info(f"Routing completion to provider: {provider} using model: {model_name}")

        if provider == "openai":
            yield from self._stream_openai(messages, model_name, system_prompt)
        elif provider == "anthropic":
            yield from self._stream_anthropic(messages, model_name, system_prompt)
        elif provider == "gemini":
            yield from self._stream_gemini(messages, model_name, system_prompt)
        elif provider == "local_openai":
            yield from self._stream_local_openai(messages, model_name, system_prompt)
        else:
            yield from self._stream_ollama(messages, model_name, system_prompt)


    def _stream_openai(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str
    ) -> Generator[str, None, None]:
        if not self.openai_client:
            # Re-init if key was updated dynamically
            if settings.OPENAI_API_KEY:
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            else:
                yield "Error: OpenAI API Key is missing. Please configure it in your settings/env."
                return

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
            
        for msg in messages:
            formatted_messages.append({"role": msg["role"], "content": msg["content"]})
            
        try:
            stream = self.openai_client.chat.completions.create(
                model=model_name,
                messages=formatted_messages,
                stream=True
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"OpenAI streaming error: {e}")
            yield f"\n[OpenAI Streaming Error: {e}]"

    def _stream_anthropic(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str
    ) -> Generator[str, None, None]:
        if not self.anthropic_client:
            # Re-init if key was updated dynamically
            if settings.ANTHROPIC_API_KEY:
                self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            else:
                yield "Error: Anthropic API Key is missing. Please configure it in your settings/env."
                return

        # Anthropic message formats must only be 'user' and 'assistant'. System prompt is a separate parameter.
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({"role": msg["role"], "content": msg["content"]})
            
        try:
            with self.anthropic_client.messages.stream(
                model=model_name,
                max_tokens=4000,
                system=system_prompt,
                messages=formatted_messages
            ) as stream:
                for text in stream.text_stream:
                    yield text
        except Exception as e:
            logger.error(f"Anthropic streaming error: {e}")
            yield f"\n[Anthropic Streaming Error: {e}]"

    def _stream_gemini(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str
    ) -> Generator[str, None, None]:
        if not settings.GEMINI_API_KEY:
            yield "Error: Gemini API Key is missing. Please configure it in your settings/env."
            return

        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            
            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=system_prompt if system_prompt else None
            )
            
            # Map messages: Gemini requires 'user' and 'model' roles
            formatted_contents = []
            for msg in messages:
                role = "user" if msg["role"] == "user" else "model"
                formatted_contents.append({
                    "role": role,
                    "parts": [msg["content"]]
                })
                
            response = model.generate_content(formatted_contents, stream=True)
            for chunk in response:
                try:
                    if chunk.text:
                        yield chunk.text
                except Exception:
                    # Ignore chunks that do not contain valid text blocks (e.g. metadata or safety blocks)
                    pass
        except Exception as e:
            logger.error(f"Gemini streaming error: {e}")
            yield f"\n[Gemini Streaming Error: {e}]"

    def _stream_local_openai(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str
    ) -> Generator[str, None, None]:
        if not self.local_openai_client:
            yield "Error: Local OpenAI base URL is not configured. Please verify in your settings/env."
            return

        # Strip 'local-' prefix so the local server receives the exact model name it expects
        target_model = model_name
        if target_model.startswith("local-"):
            target_model = target_model[6:]

        # Auto-resolve model ID from LM Studio's loaded models to prevent 400 mismatch errors
        try:
            response = requests.get(f"{settings.LOCAL_OPENAI_URL}/models", timeout=2)
            if response.status_code == 200:
                models_data = response.json()
                if "data" in models_data and len(models_data["data"]) > 0:
                    # Filter out embedding models
                    text_models = [m["id"] for m in models_data["data"] if "embed" not in m["id"].lower()]
                    if text_models:
                        # If our requested model is generic or not present, fallback to the loaded text model
                        if target_model == "model" or target_model not in text_models:
                            target_model = text_models[0]
                    else:
                        target_model = models_data["data"][0]["id"]
                    logger.info(f"Resolved local model query to loaded model ID: {target_model}")
        except Exception as e:
            logger.warning(f"Could not auto-resolve loaded model ID from local server: {e}")

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
            
        for msg in messages:
            formatted_messages.append({"role": msg["role"], "content": msg["content"]})
            
        try:
            stream = self.local_openai_client.chat.completions.create(
                model=target_model,
                messages=formatted_messages,
                stream=True
            )
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"Local OpenAI streaming error: {e}")
            yield f"\n[Local Server Connection Error: Make sure your local server (e.g. LM Studio or Llamafile) is running at {settings.LOCAL_OPENAI_URL} and has the model '{target_model}' loaded. Error details: {e}]"

    def _stream_ollama(
        self, 
        messages: List[Dict[str, str]], 
        model_name: str, 
        system_prompt: str
    ) -> Generator[str, None, None]:
        """Streams conversation from local Ollama model."""
        url = f"{settings.OLLAMA_URL}/api/chat"
        
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
            
        for msg in messages:
            formatted_messages.append({"role": msg["role"], "content": msg["content"]})
            
        payload = {
            "model": model_name,
            "messages": formatted_messages,
            "stream": True
        }
        
        try:
            response = requests.post(url, json=payload, stream=True, timeout=10)
            if response.status_code != 200:
                yield f"Error: Ollama service is offline or returned an error (status {response.status_code}): {response.text}"
                return
                
            for line in response.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    data = json.loads(decoded)
                    if "message" in data and "content" in data["message"]:
                        yield data["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama streaming error: {e}")
            yield f"\n[Ollama Connection Error: Make sure Ollama is running and has model '{model_name}' downloaded. Error details: {e}]"

llm_manager = LLMManager()
