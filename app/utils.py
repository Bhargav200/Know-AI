import time
import logging

logger = logging.getLogger("ai_agent_intern")


def retry(func, retries=2, delay=1, backoff=2, *args, **kwargs):
    cur = 0
    d = delay
    while cur <= retries:
        try:
            return func(*args, **kwargs)
        except Exception as e:
            cur += 1
            if cur > retries:
                raise
            time.sleep(d)
            d *= backoff
