from typing import Tuple, Optional, Any, Coroutine


async def async_task(coroutine: Coroutine) -> Tuple[Optional[Exception], Any]:
    """
    Execute an async task and return a tuple of (error, result).

    Args:
        coroutine: The coroutine to execute

    Returns:
        Tuple of (error, result) where error is None on success
    """
    try:
        result = await coroutine
        return (None, result)
    except Exception as err:
        return (err, None)
