"""RDKit engine. Importing this package imports RDKit; the registry imports it only for RDKit objects."""

from cnotebook.engines.rdkit.engine import RDKitEngine

ENGINE = RDKitEngine()

__all__ = ["ENGINE", "RDKitEngine"]
