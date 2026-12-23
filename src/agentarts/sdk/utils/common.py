"""
Common utility functions
"""

import random
import string


def generate_random_string(length: int = 4) -> str:
    """Generate a random string of specified length

    Args:
        length: Length of the random string, default is 4, must be an integer between 4 and 64
            (booleans are not accepted)

    Returns:
        str: Random string containing letters and digits

    Raises:
        TypeError: If length is not an integer (booleans are rejected too)
        ValueError: If length is less than 4 or greater than 64
    """
    # bool is a subclass of int, so reject it explicitly before the int check.
    if isinstance(length, bool) or not isinstance(length, int):
        msg = f"Length must be an integer, got {type(length).__name__}"
        raise TypeError(msg)
    if length < 4 or length > 64:
        msg = f"Length must be between 4 and 64, got {length}"
        raise ValueError(msg)
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))
