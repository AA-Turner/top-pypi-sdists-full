"""Secret models."""

from __future__ import annotations

from dataclasses import dataclass, field

from azure.containerapps.sandbox.models import SecretKeyVaultReference


@dataclass(frozen=True, repr=False)
class SecretValuePeek:
    """Secret result with inline values and optional Key Vault reference metadata."""

    id: str = ""
    values: dict[str, str] = field(default_factory=dict)
    key_vault_references: dict[str, SecretKeyVaultReference] | None = None

    def __repr__(self) -> str:
        masked = {k: "***" for k in self.values} if self.values else {}
        return f"SecretValuePeek(id={self.id!r}, values={masked})"

    @classmethod
    def _from_dict(cls, d: dict | None) -> SecretValuePeek | None:
        if not d:
            return None
        references = d.get("keyVaultReferences")
        return cls(
            id=d.get("id", ""),
            values=d.get("values", {}),
            key_vault_references=(
                {key: SecretKeyVaultReference(reference) for key, reference in references.items()}
                if references is not None and references != {} else None
            ),
        )
