## listening to post call of the user and then redirect to the llm
## all http stuf and in this validation and transformation for ahead service
import datetime
import os
import time
import uuid
import json

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from datetime import datetime, timezone

from tenacity import (
    retry,
    retry_if_exception,
    wait_exponential,
    stop_after_attempt,
)

router = APIRouter()

load_dotenv(verbose=True)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "google/gemini-2.0-flash-exp:free")

# Debugging: Check if key is loaded (don't print full key)
if not OPENROUTER_API_KEY:
    print("WARNING: OPENROUTER_API_KEY is NOT loaded!")
else:
    print(f"DEBUG: Key loaded, length: {len(OPENROUTER_API_KEY)}, prefix: {OPENROUTER_API_KEY[:5]}...")

class Type(BaseModel):
    level: str = "low"
    persons: str = "general"

class Question(BaseModel):
    description: str = Field(..., min_length=1)
    model: str = DEFAULT_MODEL
    type: Type

def is_retryable_exception(exception):
    """Check if the exception is a 429 or 5xx error from httpx."""
    if isinstance(exception, httpx.HTTPStatusError):
        return exception.response.status_code == 429 or exception.response.status_code >= 500
    if isinstance(exception, (httpx.ConnectError, httpx.TimeoutException)):
        return True
    return False

@retry(
    retry=retry_if_exception(is_retryable_exception),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    stop=stop_after_attempt(3),
    reraise=True
)
async def call_openrouter(model: str, content: str):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",  # ✅ f-string
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "LLM Gateway",
    }
    data = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0,
        "top_p": 0.95,
        "max_tokens": 500,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        print(f"DEBUG: Making request to {url} with model {model}")
        resp = await client.post(url, headers=headers, json=data)  # ✅ awaited directly
        if resp.status_code != 200:
            print(f"DEBUG: Error response: {resp.status_code} - {resp.text}")
        resp.raise_for_status()
        return resp.json()

def build_response(
        request_id: str,
        model: str,
        start_time: float,
        llm_response
):
    latency_ms = round(
        (time.time() - start_time) * 1000,
        2
    )

    # OpenRouter/OpenAI schema mapping
    usage = llm_response.get("usage", {})
    prompt_tokens = usage.get("prompt_tokens")
    completion_tokens = usage.get("completion_tokens")
    total_tokens = usage.get("total_tokens")

    choices = llm_response.get("choices", [])
    text = ""
    finish_reason = None
    if choices:
        text = choices[0].get("message", {}).get("content", "")
        finish_reason = choices[0].get("finish_reason")

    return {
        "request_id": request_id,
        "status": "SUCCESS",
        "request": {
            "provider": "openrouter",
            "model": model
        },

        "response": {
            "text": text,
            "finish_reason": finish_reason
        },

        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        },

        "metadata": {
            "provider": "openrouter",
            "latency_ms": latency_ms
        },

        "provider_response": llm_response
    }

@router.post("/answer")
async def answer(request: Question):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    try:
        response_json = await call_openrouter(
            model=request.model,
            content=request.description
        )
        
        normalized_response = build_response(
            request_id=request_id,
            model=request.model,
            start_time=start_time,
            llm_response=response_json
        )
        return normalized_response

    except httpx.HTTPStatusError as e:
        # Non-retryable or exhausted retries
        status_code = e.response.status_code
        try:
            error_detail = e.response.json()
        except:
            error_detail = e.response.text

        raise HTTPException(
            status_code=status_code,
            detail={
                "request_id": request_id,
                "status": "FAILED",
                "message": f"OpenRouter API Error: {error_detail}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "request_id": request_id,
                "status": "FAILED",
                "message": str(e)
            }
        )
