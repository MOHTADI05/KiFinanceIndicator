"""RQ worker entrypoint (analysis jobs land here later)."""

from redis import Redis
from rq import Worker, Queue

from app.core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    conn = Redis.from_url(settings.redis_url)
    Worker([Queue("default", connection=conn)], connection=conn).work(with_scheduler=False)
