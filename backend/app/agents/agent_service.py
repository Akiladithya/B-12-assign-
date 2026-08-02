import re
import uuid
import logging
from typing import List, Dict, Generator, Any
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.services.llm_manager import llm_manager
from backend.app.services.vector_service import vector_service
from backend.app.repositories.repository import ChatRepository
from backend.app.agents import prompts

logger = logging.getLogger(__name__)

def is_context_relevant(query: str, search_results: List[Dict[str, Any]], model: str = None) -> bool:
    if not search_results:
        return False
        
    # Check 1: Check if the embedding service is online (i.e. not returning all zeros)
    from backend.app.services.embedding_service import embedding_service
    query_emb = embedding_service.get_embedding(query, model=model)
    is_real_embedding = any(v != 0.0 for v in query_emb)
    
    if is_real_embedding:
        # ChromaDB default metric is L2 squared distance.
        # Typically, a closely related match has distance < 1.3.
        # If the minimum distance is greater than 1.35, it's very likely unrelated.
        best_distance = min(res.get("distance", 999.0) for res in search_results)
        logger.info(f"Vector search best distance: {best_distance:.4f}")
        if best_distance > 1.35:
            logger.info("Vector search distance exceeds threshold. Classifying context as irrelevant.")
            return False
            
    # Check 2: Lexical keyword match (acts as a backup/guardrail)
    # Extracts keywords of length 3 or more (alphanumeric)
    stopwords = {
        "what", "when", "where", "who", "whom", "which", "why", "how", 
        "does", "did", "have", "has", "had", "do", "don", "should", "could", "would",
        "about", "their", "there", "these", "those", "this", "that", "with", "from",
        "then", "them", "they", "your", "mine", "some", "more", "most", "each", "both",
        "said", "says", "say", "talk", "talks", "discussed", "mention", "mentions", "podcast"
    }
    words = re.findall(r'\b[a-zA-Z0-9]{3,}\b', query.lower())
    keywords = [w for w in words if w not in stopwords]
    
    if keywords:
        combined_content = " ".join([res["content"].lower() for res in search_results])
        combined_metadata = " ".join([res["metadata"].get("episode_name", "").lower() for res in search_results])
        full_text = combined_content + " " + combined_metadata
        
        matches = sum(1 for kw in keywords if kw in full_text)
        logger.info(f"Keyword match: {matches} of {len(keywords)} keywords found in retrieved context.")
        
        # If zero keywords match, the context is unrelated
        if matches == 0:
            logger.info("Zero keywords matched retrieved context. Classifying context as irrelevant.")
            return False
            
    return True

def is_query_on_topic(query: str) -> bool:
    query_clean = query.strip().lower()
    
    # Greetings are always allowed
    greetings = {"hi", "hello", "hey", "hola", "greetings", "good morning", "good afternoon", "good evening", "howdy", "sup"}
    if query_clean.rstrip('?.!') in greetings or len(query_clean.split()) <= 2:
        return True
        
    is_question = (
        query_clean.endswith("?") or 
        query_clean.startswith(("who", "what", "where", "why", "how", "when", "which", "is", "are", "do", "does", "can", "could", "would", "tell me", "explain"))
    )
    
    if not is_question:
        return True
        
    # Topic keywords related to growth, product management, startups, software engineering
    topic_keywords = {
        "growth", "product", "pm", "management", "manager", "marketing", "strategy", "strategies", "startup", "startups", 
        "founder", "founders", "user", "users", "customer", "customers", "feature", "features", "design", "designs",
        "code", "coding", "engineering", "engineer", "engineers", "development", "developer", "developers", 
        "architecture", "architectures", "api", "apis", "funnel", "funnels", "metric", "metrics", "retention", 
        "acquisition", "onboarding", "conversion", "revenue", "sales", "career", "careers", "lenny", "podcast", 
        "podcasts", "transcript", "transcripts", "guest", "guests", "interview", "interviews", "essay", "essays", 
        "newsletter", "newsletters", "widget", "widgets", "component", "components", "calculator", "calculators",
        "loop", "loops", "advice", "lessons", "tips", "team", "teams", "hire", "hiring", "interviewing", "build", "building",
        "pricing", "subscription", "monetization", "active", "metrics", "analytics", "data", "test", "testing"
    }
    
    # Extract words of length 2 or more from the query
    words = set(re.findall(r'\b[a-zA-Z0-9]{2,}\b', query_clean))
    
    # Check if there is any overlap
    has_overlap = not words.isdisjoint(topic_keywords)
    return has_overlap

class AgentService:
    def __init__(self):
        pass

    def route_query(self, query: str, history: List[Dict[str, str]], model_name: str) -> str:
        """
        Invokes the routing agent to classify user intent.
        Returns one of: 'TRANSCRIPT_QA', 'SHIP30_ESSAY', 'ARTIFACT_GEN', 'GENERAL_CHAT'.
        """
        # Format conversation history context for the routing decision
        history_context = ""
        for msg in history[-4:]: # look at last 4 messages for context
            history_context += f"{msg['role'].upper()}: {msg['content'][:100]}...\n"

        prompt = f"History:\n{history_context}\nLatest User Query: {query}\n"
        
        # Route query using a fast completion call
        try:
            tokens_gen = llm_manager.stream_chat(
                messages=[{"role": "user", "content": prompt}],
                model_name=model_name,
                system_prompt=prompts.ROUTER_PROMPT
            )
            decision = "".join(list(tokens_gen)).strip().upper()
            
            # Clean up the output in case LLM added extra markdown formatting
            decision = re.sub(r'[^A-Z_]', '', decision)
            
            valid_routes = ["TRANSCRIPT_QA", "SHIP30_ESSAY", "ARTIFACT_GEN", "GENERAL_CHAT"]
            for route in valid_routes:
                if route in decision:
                    logger.info(f"Routing classification decision: {route}")
                    return route
                    
            logger.warning(f"Invalid route decision: '{decision}'. Defaulting to GENERAL_CHAT.")
            return "GENERAL_CHAT"
        except Exception as e:
            logger.error(f"Routing failed: {e}. Defaulting to GENERAL_CHAT.")
            return "GENERAL_CHAT"

    def execute_chat_stream(
        self, 
        session_id: uuid.UUID, 
        query: str, 
        model_name: str, 
        db: Session
    ) -> Generator[str, None, None]:
        """
        Main orchestration loop:
        1. Classifies intent.
        2. Gathers context (RAG if needed).
        3. Invokes appropriate skill.
        4. Streams response tokens.
        5. Saves user & assistant messages, and parses/saves artifacts to the DB.
        """
        repo = ChatRepository(db)
        
        # 1. Fetch recent history for context
        db_messages = repo.get_session_messages(session_id)
        history = [{"role": msg.role, "content": msg.content} for msg in db_messages]

        # 2. Route the query
        route = self.route_query(query, history, model_name)
        yield f"__ROUTE__:{route}\n" # Emit route metadata for frontend consumption
        
        # Check semantic cache (CDN Edge strategy)
        from backend.app.services.cache_service import cache_service
        cached_response = cache_service.get(query, model=model_name)
        if cached_response:
            logger.info(f"Serving cached response for: '{query}'")
            yield cached_response
            # Save user & assistant messages to db
            repo.create_message(session_id=session_id, role="user", content=query)
            repo.create_message(session_id=session_id, role="assistant", content=cached_response)
            return
        
        context_str = ""
        system_prompt = "You are a helpful assistant for Lenny Growth Assistant."
        
        # 3. Handle specific skills
        if route == "TRANSCRIPT_QA":
            try:
                # Retrieve from Vector DB
                logger.info(f"Querying vector database for: '{query}'")
                search_results = vector_service.query(query, n_results=4, model=model_name)
                
                # Check context relevance programmatically
                if not is_context_relevant(query, search_results, model=model_name):
                    logger.info("Programmatic guardrail triggered: Context is irrelevant. Bypassing LLM call.")
                    fallback_response = "I cannot find this information in Lenny's podcast transcripts."
                    yield fallback_response
                    # Save user & assistant messages to db
                    repo.create_message(session_id=session_id, role="user", content=query)
                    repo.create_message(session_id=session_id, role="assistant", content=fallback_response)
                    return
                
                if search_results:
                    context_blocks = []
                    for idx, res in enumerate(search_results):
                        meta = res["metadata"]
                        ep_name = meta.get("episode_name", "Unknown Episode")
                        source_file = meta.get("source", "unknown")
                        context_blocks.append(
                            f"Source [{idx+1}]: Episode '{ep_name}' ({source_file})\nContent:\n{res['content']}"
                        )
                    context_str = "\n\n---\n\n".join(context_blocks)
                else:
                    context_str = "No transcript chunks matched the query."
                    
                system_prompt = prompts.TRANSCRIPT_QA_PROMPT.format(context=context_str)
            except Exception as e:
                logger.error(f"RAG query retrieval failed: {e}")
                system_prompt = (
                    "You are a transcript search assistant. A system failure occurred. "
                    "Please inform the user that vector database search is currently offline and answer "
                    "using only general information, specifying it is not a verified transcript quote."
                )
                
        elif route == "SHIP30_ESSAY":
            # Seed the essay writer with any matching transcript info to ground details
            try:
                search_results = vector_service.query(query, n_results=3, model=model_name)
                if search_results:
                    context_str = "\n\n".join([r["content"] for r in search_results])
            except Exception as e:
                logger.warning(f"Vector search failed for Ship30 essay grounding: {e}")
                
            system_prompt = prompts.SHIP30_ESSAY_PROMPT.format(context=context_str)
            
        elif route == "ARTIFACT_GEN":
            system_prompt = prompts.ARTIFACT_GEN_PROMPT
            
        else: # GENERAL_CHAT
            if not is_query_on_topic(query):
                logger.info("Programmatic guardrail triggered: Query is off-topic. Bypassing LLM call.")
                fallback_response = "I can only assist you with topics related to growth, product management, start-ups, and Lenny's podcast transcripts."
                yield fallback_response
                # Save user & assistant messages to db
                repo.create_message(session_id=session_id, role="user", content=query)
                repo.create_message(session_id=session_id, role="assistant", content=fallback_response)
                return

            system_prompt = (
                "You are The Lenny Growth Assistant, a helpful AI assistant modeled after Lenny Rachitsky. "
                "You provide growth, product management, and engineering tips based on product best practices."
            )

        # 4. Stream response from LLM
        # Formulate payload messages
        if route == "TRANSCRIPT_QA":
            # Reinforce the constraint at the end of the user query to keep local models in context
            reinforced_query = query + "\n\n(Remember: You must answer ONLY using the provided podcast transcript context. If the answer is not explicitly mentioned in the context, you MUST reply with exactly: 'I cannot find this information in Lenny's podcast transcripts.')"
            api_messages = history + [{"role": "user", "content": reinforced_query}]
        else:
            api_messages = history + [{"role": "user", "content": query}]
        
        full_response = ""
        try:
            tokens_stream = llm_manager.stream_chat(
                messages=api_messages,
                model_name=model_name,
                system_prompt=system_prompt
            )
            for token in tokens_stream:
                full_response += token
                yield token
        except Exception as e:
            logger.error(f"Streaming LLM failed: {e}")
            yield f"\n[LLM connection failure: {e}]"
            return

        # 5. Save interaction history & parse artifacts
        try:
            # Save user message
            repo.create_message(session_id=session_id, role="user", content=query)
            # Save assistant message
            repo.create_message(session_id=session_id, role="assistant", content=full_response)
            
            # Store response in semantic cache
            cache_service.set(query, full_response, model=model_name)
            
            # Extract and save artifacts
            self.extract_and_save_artifacts(session_id, full_response, repo)
            
        except Exception as e:
            logger.error(f"Failed to persist chat messages/artifacts: {e}")
            # Do not raise here so the user at least gets their streamed answer.

    def extract_and_save_artifacts(self, session_id: uuid.UUID, text: str, repo: ChatRepository):
        """
        Parses text content to search for <lenny-artifact> tags, 
        and updates or creates them in the database.
        """
        # Regex to capture <lenny-artifact attr="...">...</lenny-artifact>
        pattern = r'<lenny-artifact\s+identifier="([^"]+)"\s+type="([^"]+)"\s+title="([^"]+)"[^>]*>(.*?)</lenny-artifact>'
        matches = re.finditer(pattern, text, re.DOTALL)
        
        for match in matches:
            identifier = match.group(1).strip()
            artifact_type = match.group(2).strip()
            title = match.group(3).strip()
            content = match.group(4).strip()
            
            logger.info(f"Extracted artifact: ID='{identifier}', type='{artifact_type}', title='{title}'")
            try:
                repo.create_or_update_artifact(
                    session_id=session_id,
                    identifier=identifier,
                    artifact_type=artifact_type,
                    content=content
                )
            except Exception as e:
                logger.error(f"Error saving extracted artifact {identifier}: {e}")

agent_service = AgentService()
