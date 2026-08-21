import redis
import uuid
from src.config.settings import settings

def get_redis_client() -> redis.Redis:
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        password=settings.redis_password,
        decode_responses=True,
    )

def publish_print_job(attendee_id: str) -> str:
    """
    Publishes a print job request to the Redis stream.
    Returns the generated print_job_id (our own UUID, not Redis's stream entry ID).
    """
    r = get_redis_client()
    print_job_id = str(uuid.uuid4())
    r.xadd(settings.print_stream_name, {
        "print_job_id": print_job_id,
        "attendee_id": attendee_id,
    })
    return print_job_id