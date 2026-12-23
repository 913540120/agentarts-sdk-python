"""
Unit tests for User-Agent construction utilities
"""

from importlib.metadata import PackageNotFoundError
from unittest.mock import MagicMock

from agentarts.sdk.utils.user_agent import (
    build_user_agent,
    get_os_metadata,
    get_sdk_version,
)


def _raise_package_not_found(_name: str) -> str:
    raise PackageNotFoundError()


class TestUserAgent:
    """Test User-Agent construction utilities"""

    def test_get_sdk_version_is_not_placeholder(self):
        """Version should come from package metadata, not the 0.0.1 placeholder."""
        assert get_sdk_version() != "0.0.1"

    def test_get_sdk_version_fallback(self, monkeypatch):
        """Fallback version is returned when the package is not installed."""
        import agentarts.sdk.utils.user_agent as ua_module

        monkeypatch.setattr(ua_module, "version", _raise_package_not_found)
        assert get_sdk_version() == "0.1.0"

    def test_get_os_metadata_format(self):
        """OS metadata uses the os/<system>/<release> format."""
        meta = get_os_metadata()
        assert meta.startswith("os/")
        assert meta.count("/") == 2

    def test_build_user_agent_without_original(self):
        """Without an original value, output is exactly os metadata + version."""
        assert build_user_agent() == (
            f"{get_os_metadata()} agentarts-sdk-python/{get_sdk_version()}"
        )

    def test_build_user_agent_preserves_original(self):
        """The original User-Agent value is preserved, not replaced."""
        original = "python-requests/2.31.0"
        ua = build_user_agent(original)
        assert ua == (
            f"{original} {get_os_metadata()} agentarts-sdk-python/{get_sdk_version()}"
        )

    def test_build_user_agent_ordering(self):
        """Format is <original> os/<system>/<release> agentarts-sdk-python/<version>."""
        ua = build_user_agent("python-requests/2.31.0")
        assert ua.startswith("python-requests/2.31.0 os/")
        assert " agentarts-sdk-python/" in ua
        assert ua.count("agentarts-sdk-python/") == 1

    def test_build_user_agent_stringifies_non_string_original(self):
        """A truthy non-string value (e.g. a mocked session header) is stringified, not rejected."""
        original = MagicMock()
        assert build_user_agent(original) == f"{original} {_expected_suffix()}"


def _expected_suffix() -> str:
    return f"{get_os_metadata()} agentarts-sdk-python/{get_sdk_version()}"


class TestUserAgentDeduplication:
    """Wrapping an already decorated User-Agent must not stack the SDK suffix."""

    CALLER = "my-app/2.0 python-requests/2.31.0"

    def test_three_consecutive_calls_keep_caller_identity(self):
        """Calling build_user_agent three times in a row keeps the caller's
        own tokens and yields exactly one system and one version suffix."""
        ua = self.CALLER
        for _ in range(3):
            ua = build_user_agent(ua)

        assert ua == f"{self.CALLER} {_expected_suffix()}"
        # The caller identity survives untouched at the front...
        assert ua.startswith(f"{self.CALLER} os/")
        assert "my-app/2.0" in ua
        assert "python-requests/2.31.0" in ua
        # ...and neither the system nor the version suffix is repeated.
        assert ua.count("os/") == 1
        assert ua.count("agentarts-sdk-python/") == 1
        assert ua.endswith(_expected_suffix())

    def test_three_consecutive_calls_equal_single_call(self):
        """Every additional layer returns the same value as the first one."""
        once = build_user_agent(self.CALLER)
        twice = build_user_agent(once)
        thrice = build_user_agent(twice)
        assert twice == once
        assert thrice == once

    def test_is_idempotent(self):
        """build_user_agent(build_user_agent(x)) == build_user_agent(x)."""
        for original in (self.CALLER, "", None):
            once = build_user_agent(original)
            assert build_user_agent(once) == once

    def test_stale_sdk_version_is_replaced_by_current(self):
        """A suffix left by an older SDK version is replaced, not kept twice."""
        ua = build_user_agent(f"{self.CALLER} {get_os_metadata()} agentarts-sdk-python/0.0.1")
        assert ua == f"{self.CALLER} {_expected_suffix()}"
        assert "agentarts-sdk-python/0.0.1" not in ua

    def test_suffix_from_other_system_is_replaced(self):
        """A suffix built on another system does not stack next to the current one."""
        ua = build_user_agent(
            f"{self.CALLER} os/OtherOS/1.0 agentarts-sdk-python/{get_sdk_version()}"
        )
        assert ua == f"{self.CALLER} {_expected_suffix()}"
        assert "os/OtherOS/1.0" not in ua

    def test_caller_tokens_between_suffixes_are_kept(self):
        """Tokens a middle layer added between two suffixes are preserved."""
        original = (
            f"{self.CALLER} os/OtherOS/1.0 agentarts-sdk-python/0.0.1 "
            f"wrapper/3.0 {get_os_metadata()} agentarts-sdk-python/{get_sdk_version()}"
        )
        ua = build_user_agent(original)
        assert ua == f"{self.CALLER} wrapper/3.0 {_expected_suffix()}"

    def test_only_sdk_tokens_yield_bare_suffix(self):
        """Nothing but the suffix remains when the original holds only SDK tokens."""
        assert build_user_agent(_expected_suffix()) == _expected_suffix()
        assert build_user_agent(f"{_expected_suffix()} {_expected_suffix()}") == _expected_suffix()
        assert build_user_agent("os/OtherOS/1.0") == _expected_suffix()
        assert build_user_agent(f"agentarts-sdk-python/{get_sdk_version()}") == _expected_suffix()

    def test_similar_looking_caller_tokens_are_kept(self):
        """Only exact SDK token shapes are removed; look-alikes stay."""
        original = (
            "myos/Linux/6 agentarts-sdk-python-extra/1.0 xagentarts-sdk-python/1.0 "
            "agentarts-sdk-python/0.1.11/extra"
        )
        ua = build_user_agent(original)
        assert ua == f"{original} {_expected_suffix()}"

    def test_caller_value_is_kept_verbatim(self):
        """Whitespace inside the caller's value is not normalised."""
        original = "Mozilla/5.0 (X11; Linux x86_64)  MyApp/1.0"
        assert build_user_agent(original) == f"{original} {_expected_suffix()}"
