"""Usage limits, counted in Redis. If Redis is down they let the request through."""

import logging
import time

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser
from django.core.cache import cache
from redis.exceptions import RedisError
from rest_framework.throttling import UserRateThrottle

HOUR = 60 * 60
DAY = 24 * HOUR

logger = logging.getLogger(__name__)


class EmailLimitReached(Exception):
    """The user already caused as many emails as allowed today."""

    def __init__(self, wait: int) -> None:
        super().__init__("Daily email limit reached")
        self.wait = wait


class ApiRateThrottle(UserRateThrottle):
    def allow_request(self, request, view) -> bool:
        try:
            return super().allow_request(request, view)
        except RedisError as error:
            _log_unavailable(error)
            return True


def count_email(user: AbstractBaseUser) -> None:
    if not _within_limit(f"emails:{user.pk}", settings.EMAILS_PER_USER_PER_DAY, DAY):
        raise EmailLimitReached(wait=_seconds_left(DAY))


def allow_registration(ip_address: str) -> bool:
    return _within_limit(
        f"registrations:{ip_address}", settings.REGISTRATIONS_PER_IP_PER_HOUR, HOUR
    )


def _within_limit(name: str, limit: int, window: int) -> bool:
    # The window number is part of the key, so each window starts counting from zero.
    key = f"limit:{name}:{int(time.time()) // window}"
    try:
        cache.add(key, 0, timeout=window)
        return cache.incr(key) <= limit
    except RedisError as error:
        _log_unavailable(error)
        return True


def _seconds_left(window: int) -> int:
    return window - int(time.time()) % window


def _log_unavailable(error: RedisError) -> None:
    logger.error("Limits not applied, Redis is unavailable: %s", type(error).__name__)
