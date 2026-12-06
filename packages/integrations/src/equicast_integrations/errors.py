"""Errors raised while reading a file."""


class ImportParseError(ValueError):
    """The file cannot be read as this kind of import, for example a required column is missing."""
