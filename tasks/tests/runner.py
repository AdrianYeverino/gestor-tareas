from django.test.runner import DiscoverRunner
from django.test.utils import override_settings

from config.celery import app


class IsolatedRunner(DiscoverRunner):
    """Keeps tests away from the real Redis: they neither queue emails nor share limits."""

    settings = override_settings(
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
        # The fast hasher is only for tests; it saves most of their running time.
        PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    )

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self.settings.enable()
        app.conf.broker_url = "memory://"

    def teardown_test_environment(self, **kwargs):
        self.settings.disable()
        super().teardown_test_environment(**kwargs)
