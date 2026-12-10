from app.logging_config import logger


async def log_requests(request, call_next):

    logger.info(f"Request: {request.method} {request.url.path}")

    response = await call_next(request)

    logger.info(f"Response: {response.status_code}")

    return response