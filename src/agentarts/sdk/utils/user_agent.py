"""User-Agent construction utilities.

Builds a User-Agent suffix of the form
``os/<system>/<release> agentarts-sdk-python/<version>`` and appends it to an
existing value rather than replacing it. Tokens of that form already present in
the existing value are removed first, so wrapping a User-Agent that an earlier
layer already decorated does not stack the same suffix again.
"""

import platform
import re
from importlib.metadata import PackageNotFoundError, version

SDK_DISTRIBUTION = "agentarts-sdk"
SDK_PRODUCT = "agentarts-sdk-python"
_OS_TOKEN_PREFIX = "os/"
_FALLBACK_VERSION = "0.1.0"

# The two tokens this module appends, matched by shape: ``os/<system>/<release>``
# and ``agentarts-sdk-python/<version>``. Only whole whitespace-delimited tokens
# match, so a caller's own product token is never touched. The leading ``\s*``
# swallows the separator in front of a removed token so no gap is left behind.
_SDK_TOKEN_RE = re.compile(
    r"\s*(?<!\S)(?:"
    rf"{re.escape(_OS_TOKEN_PREFIX)}[^/\s]*/[^/\s]*"
    rf"|{re.escape(SDK_PRODUCT)}/[^/\s]*"
    r")(?!\S)"
)


def get_sdk_version() -> str:
    """Return the installed SDK version from package metadata."""
    try:
        return version(SDK_DISTRIBUTION)
    except PackageNotFoundError:
        return _FALLBACK_VERSION


def get_os_metadata() -> str:
    """Return the operating system metadata in ``os/<system>/<release>`` form."""
    return f"{_OS_TOKEN_PREFIX}{platform.system()}/{platform.release()}"


def build_user_agent(original: str | None = None) -> str:
    """Append the SDK version and OS metadata to an existing User-Agent.

    Any ``os/<system>/<release>`` and ``agentarts-sdk-python/<version>`` tokens
    already present in ``original`` are dropped first, so calling this on a
    value that an earlier layer already decorated (for instance a session's
    User-Agent handed down through another client's config) returns the same
    result as a single call, carrying the current OS and SDK version. Every
    other token of ``original`` is kept unchanged.

    Args:
        original: The pre-existing User-Agent value to preserve. When omitted,
            the returned string contains only the SDK version and OS metadata.

    Returns:
        A combined User-Agent string.
    """
    suffix = f"{get_os_metadata()} {SDK_PRODUCT}/{get_sdk_version()}"
    if not original:
        return suffix
    # ``str()`` keeps accepting any truthy object, as the previous f-string
    # based implementation did, in case a header lookup yields a non-str.
    preserved = _SDK_TOKEN_RE.sub("", str(original)).strip()
    if not preserved:
        return suffix
    return f"{preserved} {suffix}"
