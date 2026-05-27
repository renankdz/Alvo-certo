"""Central application errors."""

from __future__ import annotations


class AlvoCertoError(Exception):
    """Base application error."""


class ProviderUnavailableError(AlvoCertoError):
    """Raised when an external company provider cannot be used."""


class RepositoryError(AlvoCertoError):
    """Raised when persistence fails."""


class ProspectingError(AlvoCertoError):
    """Raised when the prospecting pipeline cannot complete."""
