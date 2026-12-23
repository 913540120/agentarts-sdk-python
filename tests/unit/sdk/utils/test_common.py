"""
Unit tests for common utility functions
"""

import pytest

from agentarts.sdk.utils.common import generate_random_string


class TestCommonUtils:
    """Test common utility functions"""

    def test_generate_random_string_default_length(self):
        """Test generate_random_string with default length"""
        result = generate_random_string()
        assert isinstance(result, str)
        assert len(result) == 4

    def test_generate_random_string_custom_length(self):
        """Test generate_random_string with custom length"""
        length = 8
        result = generate_random_string(length=length)
        assert isinstance(result, str)
        assert len(result) == length

    def test_generate_random_string_min_length(self):
        """Test generate_random_string with minimum length"""
        result = generate_random_string(length=4)
        assert isinstance(result, str)
        assert len(result) == 4

    def test_generate_random_string_max_length(self):
        """Test generate_random_string with maximum length"""
        result = generate_random_string(length=64)
        assert isinstance(result, str)
        assert len(result) == 64

    def test_generate_random_string_charset(self):
        """Test generate_random_string only uses lowercase letters and digits"""
        result = generate_random_string(length=64)
        assert result.isalnum()
        assert result == result.lower()

    def test_generate_random_string_invalid_length(self):
        """Test generate_random_string with invalid length"""
        with pytest.raises(ValueError):
            generate_random_string(length=3)

        with pytest.raises(ValueError):
            generate_random_string(length=65)

    @pytest.mark.parametrize(
        "length",
        [
            "8",  # str: previously a TypeError leaked from the range comparison
            4.5,  # float within range: previously a TypeError leaked from random.choices
            3.5,  # float out of range: previously a ValueError, must be a TypeError
            None,
            [4],
        ],
    )
    def test_generate_random_string_non_integer_length(self, length):
        """Test generate_random_string rejects non-integer lengths with TypeError"""
        with pytest.raises(TypeError, match="Length must be an integer"):
            generate_random_string(length=length)

    @pytest.mark.parametrize("length", [True, False])
    def test_generate_random_string_boolean_length(self, length):
        """Test generate_random_string rejects bool lengths with TypeError, not ValueError"""
        # bool is a subclass of int; without an explicit guard it would fall through
        # to the range check and raise ValueError instead.
        with pytest.raises(TypeError, match="Length must be an integer"):
            generate_random_string(length=length)
