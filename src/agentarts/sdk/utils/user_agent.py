"""User-Agent construction utilities.

Builds a User-Agent suffix of the form
``os/<system>/<release> agentarts-sdk-python/<version>`` and appends it to an
existing value rather than replacing it. A complete suffix identical to the
current one already at the end of the existing value is removed first, so
wrapping a User-Agent that an earlier layer already decorated does not stack
the same suffix again.
"""

import platform
from importlib.metadata import PackageNotFoundError, version

SDK_DISTRIBUTION = "agentarts-sdk"
SDK_PRODUCT = "agentarts-sdk-python"
_FALLBACK_VERSION = "0.1.0"


def get_sdk_version() -> str:
    """Return the installed SDK version from package metadata."""
    try:
        return version(SDK_DISTRIBUTION)
    except PackageNotFoundError:
        return _FALLBACK_VERSION


def get_os_metadata() -> str:
    """Return the operating system metadata in ``os/<system>/<release>`` form."""
    return f"os/{platform.system()}/{platform.release()}"


def _without_trailing_suffix(value: str, suffix: str) -> str:
    """Drop every copy of ``suffix`` that ends ``value`` as a whole trailing part.

    Only an exact match that is either the whole value or preceded by
    whitespace counts; a copy glued to the preceding token (``my-os/...``) is
    left alone. Anything before that trailing run is returned untouched.
    """
    while True:
        candidate = value.rstrip()
        if not candidate.endswith(suffix):
            return value
        head = candidate[: -len(suffix)]
        if head and not head[-1].isspace():
            return value
        value = head


def build_user_agent(original: str | None = None) -> str:
    """Append the SDK version and OS metadata to an existing User-Agent.

    A complete suffix identical to the current one (``os/<system>/<release>
    agentarts-sdk-python/<version>``) found at the end of ``original`` is
    removed first, together with any further copies directly before it, so
    calling this on a value that an earlier layer already decorated (for
    instance a session's User-Agent handed down through another client's
    config) returns the same result as a single call. Everything else in
    ``original`` belongs to the caller and is kept unchanged: a suffix with a
    different system or version, an isolated ``os/...`` or
    ``agentarts-sdk-python/...`` token, and look-alikes such as
    ``my-os/Linux/6``.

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
    preserved = _without_trailing_suffix(str(original), suffix).strip()
    if not preserved:
        return suffix
    return f"{preserved} {suffix}"
