import asyncio
import logging
from typing import TypeVar, Callable, Awaitable

from core.exceptions import LLMExecutionError

T =TypeVar("T")



async def execute_with_llm_retry(
        func: Callable[[], Awaitable[None]],
        *,
        max_retries: int = 3,) ->T:
    last_error = None
    for attempt in range(max_retries+1):
        try:
            logging.info(f"attempt:{attempt+1}")
            return await func()
        except Exception as e:
            last_error = e
            if attempt >= max_retries:
                raise LLMExecutionError(
                    f"llm execution error{str(e)} ",
                    retryable=True,
                )from e
            delay = 2 ** attempt
            logging.warning(f"LLM execute Failed, attempt{attempt+1},retrying in {delay} ,error:{str(e)}")
            await asyncio.sleep(delay)
        raise LLMExecutionError(
            str(last_error),
            retryable=True,
        )
