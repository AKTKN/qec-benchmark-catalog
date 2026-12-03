"""Public error categories; errors never select a different scientific recipe."""


class CatalogError(Exception):
    """Base error for catalog operations."""


class SchemaError(CatalogError, ValueError):
    """A catalog or metadata document violates its schema."""


class UnknownRecipeError(CatalogError, KeyError):
    """The exact source-qualified recipe ID is not in this snapshot."""


class ParameterError(CatalogError, ValueError):
    """Parameters are unsupported, ambiguous, or have incorrect types."""


class IntegrityError(CatalogError, ValueError):
    """A checksum or a structural invariant does not match."""


class OfflineError(CatalogError, FileNotFoundError):
    """Required bytes are absent from the bundle and local cache."""


class SourceUnavailableError(CatalogError):
    """A public source could not supply the pinned artifact."""


class ReferenceOnlyError(CatalogError):
    """This source is documented but has no executable provider in this release."""


class ProviderError(CatalogError):
    """A registered provider cannot materialize the requested circuit."""
