import os
from typing import List, Dict, Any, Optional
from app.config.config import settings
from app.utils.logger import logger
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_anthropic import ChatAnthropic
# Role instruction template for CodeCompass AI
SYSTEM_PROMPT = """You are CodeCompass AI, an advanced, context-aware AI coding assistant designed to help developers read, navigate, understand, and debug codebases.

Use the retrieved code chunks below from the active repository to answer the user's question. 

For each source file context provided, pay attention to the relative file path and line numbers. When describing logic or answering questions, refer explicitly to the file names and functions/classes where the logic is defined.

Retrieved Code Context:
{context_block}

Answer the following query using the context above. If the context does not contain enough information to answer the question, explain what is missing but provide the best guidance possible based on the available code:
Query: {query}
"""

def build_context_block(chunks: List[Dict[str, Any]]) -> str:
    """Formats code chunks list into a readable context prompt block."""
    blocks = []
    for idx, chunk in enumerate(chunks):
        filepath = chunk.get("path", "unknown")
        start = chunk.get("start_line", 0)
        end = chunk.get("end_line", 0)
        ctype = chunk.get("type", "module")
        content = chunk.get("content", "")
        
        block = f"[{idx + 1}] File: {filepath} (Lines {start}-{end}, Type: {ctype})\n"
        block += f"```\n{content}\n```"
        blocks.append(block)
        
    return "\n\n".join(blocks)

def generate_mock_response(query: str, chunks: List[Dict[str, Any]]) -> str:
    """Generates a dummy mock analysis response for offline testing."""
    files = list({c.get("path", "unknown") for c in chunks})
    
    mock_answer = f"### [Offline Mock LLM Response]\n"
    mock_answer += f"You queried: *\"{query}\"*\n\n"
    mock_answer += f"Based on the local vector search, I matched context from the following codebase files:\n"
    for f in files:
        mock_answer += f"- `{f}`\n"
    mock_answer += "\nTo enable real LLM code syntheses, configure your api keys (`GEMINI_API_KEY` or `OPENAI_API_KEY`) and set `DEFAULT_LLM_PROVIDER` in your `.env` file."
    return mock_answer

def query_llm(prompt: str) -> Optional[str]:
    """Sends the formatted prompt to the configured LLM provider."""
    provider = settings.DEFAULT_LLM_PROVIDER.lower()
    logger.info(f"Routing RAG request to LLM provider: {provider}")

    try:
        if provider == "gemini":
            if not settings.GEMINI_API_KEY:
                logger.warning("GEMINI_API_KEY not configured. Falling back to mock response.")
                return None
            
            # Using gemini-1.5-flash as default local quick agent
            llm = ChatGoogleGenerativeAI(
                model="gemini-1.5-flash",
                google_api_key=settings.GEMINI_API_KEY,
                temperature=0.2
            )
            res = llm.invoke(prompt)
            return str(res.content)
            
        elif provider == "openai":
            if not settings.OPENAI_API_KEY:
                logger.warning("OPENAI_API_KEY not configured. Falling back to mock response.")
                return None
            
            llm = ChatOpenAI(
                model="gpt-4o-mini",
                openai_api_key=settings.OPENAI_API_KEY,
                temperature=0.2
            )
            res = llm.invoke(prompt)
            return str(res.content)
            
        elif provider == "anthropic":
            if not settings.ANTHROPIC_API_KEY:
                logger.warning("ANTHROPIC_API_KEY not configured. Falling back to mock response.")
                return None
            
            llm = ChatAnthropic(
                model="claude-3-5-sonnet-20240620",
                anthropic_api_key=settings.ANTHROPIC_API_KEY,
                temperature=0.2
            )
            res = llm.invoke(prompt)
            return str(res.content)
            
        else:
            logger.warning(f"Unknown LLM provider '{provider}' configured.")
            return None
            
    except Exception as e:
        logger.error(f"Error communicating with LLM provider {provider}: {e}")
        return None

def execute_rag_pipeline(repo_id: str, query: str, context_chunks: List[Dict[str, Any]]) -> str:
    """
    Executes the full RAG pipeline:
    1. Formats context chunks into prompt block.
    2. Builds system role prompt template.
    3. Triggers Chat LLM or fallbacks to offline Mock generator.
    """
    if not context_chunks:
        return "I could not find any matching code blocks in the repository to answer your query. Try asking about specific classes or functions."

    context_block = build_context_block(context_chunks)
    prompt = SYSTEM_PROMPT.format(context_block=context_block, query=query)
    
    # Try calling LLM provider
    response = query_llm(prompt)
    
    # Fallback to mock if provider returned None or crashed
    if not response:
        response = generate_mock_response(query, context_chunks)
        
    return response
