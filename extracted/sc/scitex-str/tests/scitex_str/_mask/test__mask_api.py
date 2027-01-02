"""Unit tests for `scitex_str._mask._mask_api`."""

import string

import pytest

from scitex_str import mask_api

LETTERS = string.ascii_letters + string.digits


@pytest.mark.parametrize(
    "length, n, expected",
    [
        (0, 4, "****"),
        (15, 4, "****"),
        (16, 4, "ab****op"),
        (24, 4, "abc****vwx"),
        (32, 4, "abcd****CDEF"),
        (62, 4, "abcd****6789"),
        (62, 6, "abcdef****456789"),
        (62, 2, "ab****89"),
        (62, 0, "****"),
        (62, -1, "****"),
    ],
)
def test_mask_api_format(length, n, expected):
    # Arrange
    key = LETTERS[:length]
    # Act
    result = mask_api(key, n=n)
    # Assert
    assert result == expected


@pytest.mark.parametrize("n", [1, 4, 100])
def test_mask_api_shows_at_most_a_quarter(n):
    # Arrange
    keys = [LETTERS[:length] for length in range(len(LETTERS) + 1)]
    # Act
    shown = [len(mask_api(key, n=n).replace("****", "")) for key in keys]
    # Assert
    assert all(4 * count <= len(key) for count, key in zip(shown, keys))
