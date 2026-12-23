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
    """Only an exact copy of the current suffix at the very end of the value is
    removed; everything else in the original belongs to the caller."""

    CALLER = "my-app/2.0 python-requests/2.31.0"

    def _kept_verbatim(self, original: str) -> None:
        """``original`` survives untouched, followed by exactly one current suffix."""
        assert build_user_agent(original) == f"{original} {_expected_suffix()}"

    # Three consecutive calls (requested coverage) -----------------------------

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

    def test_three_consecutive_calls_keep_caller_content(self):
        """Three calls on caller content that already ends with the current
        suffix keep that content and still return a single suffix."""
        expected = f"{self.CALLER} wrapper/3.0 {_expected_suffix()}"
        ua = expected
        for _ in range(3):
            ua = build_user_agent(ua)
        assert ua == expected

    # Exact current suffix at the end ------------------------------------------

    def test_is_idempotent(self):
        """build_user_agent(build_user_agent(x)) == build_user_agent(x)."""
        for original in (self.CALLER, "", None):
            once = build_user_agent(original)
            assert build_user_agent(once) == once

    def test_only_current_suffix_yields_bare_suffix(self):
        """Nothing but the suffix remains when the original is only the suffix."""
        assert build_user_agent(_expected_suffix()) == _expected_suffix()
        assert build_user_agent(f"  {_expected_suffix()}  ") == _expected_suffix()

    def test_stacked_trailing_suffixes_collapse_to_one(self):
        """Several copies of the current suffix at the end (as the previous
        implementation produced) collapse to one."""
        suffix = _expected_suffix()
        stacked = f"{self.CALLER} {suffix} {suffix} {suffix}"
        assert build_user_agent(stacked) == f"{self.CALLER} {suffix}"

    def test_only_trailing_suffix_is_removed(self):
        """A copy that is not at the end is the caller's and stays put."""
        original = f"{self.CALLER} {_expected_suffix()} wrapper/3.0 {_expected_suffix()}"
        assert build_user_agent(original) == original

    # Caller content kept verbatim ---------------------------------------------

    def test_suffix_with_different_version_is_kept(self):
        """A complete suffix carrying another SDK version is the caller's."""
        original = f"{self.CALLER} {get_os_metadata()} agentarts-sdk-python/0.0.1"
        self._kept_verbatim(original)

    def test_suffix_with_different_system_is_kept(self):
        """A complete suffix carrying another system is the caller's."""
        original = f"{self.CALLER} os/OtherOS/1.0 agentarts-sdk-python/{get_sdk_version()}"
        self._kept_verbatim(original)

    def test_isolated_sdk_tokens_are_kept(self):
        """A lone system or version token (no complete suffix) is the caller's."""
        self._kept_verbatim(f"{self.CALLER} {get_os_metadata()}")
        self._kept_verbatim(f"{self.CALLER} agentarts-sdk-python/{get_sdk_version()}")
        self._kept_verbatim(get_os_metadata())
        self._kept_verbatim(f"agentarts-sdk-python/{get_sdk_version()}")

    def test_my_prefixed_lookalikes_are_kept(self):
        """Look-alikes carrying a ``my-`` prefix are the caller's, even when the
        rest matches the current system and version exactly."""
        self._kept_verbatim(
            f"{self.CALLER} my-{get_os_metadata()} my-agentarts-sdk-python/{get_sdk_version()}"
        )
        self._kept_verbatim(
            f"{self.CALLER} my-{get_os_metadata()} agentarts-sdk-python/{get_sdk_version()}"
        )
        self._kept_verbatim(
            f"{self.CALLER} {get_os_metadata()} my-agentarts-sdk-python/{get_sdk_version()}"
        )

    def test_other_lookalike_tokens_are_kept(self):
        """Tokens merely shaped like the SDK ones are the caller's."""
        self._kept_verbatim(
            "myos/Linux/6 agentarts-sdk-python-extra/1.0 xagentarts-sdk-python/1.0 "
            "agentarts-sdk-python/0.1.11/extra"
        )

    def test_caller_value_is_kept_verbatim(self):
        """Whitespace inside the caller's value is not normalised."""
        self._kept_verbatim("Mozilla/5.0 (X11; Linux x86_64)  MyApp/1.0")
