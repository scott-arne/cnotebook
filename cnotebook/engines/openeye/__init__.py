"""The OpenEye Toolkits engine. Importing this package imports OpenEye."""

from __future__ import annotations

from openeye import oechem, oedepict

from cnotebook.core.errors import EngineUnavailableError
from cnotebook.engines.base import Capability
from cnotebook.engines.openeye.depict import DepictMixin
from cnotebook.engines.openeye.fingerprints import FingerprintMixin
from cnotebook.engines.openeye.match import MatchMixin
from cnotebook.engines.openeye.molecules import MoleculeMixin

__all__ = ["ENGINE", "OpenEyeEngine", "create_engine"]


class OpenEyeEngine(MoleculeMixin, DepictMixin, MatchMixin, FingerprintMixin):
    """cnotebook's engine protocol implemented with the OpenEye Toolkits."""

    name = "openeye"
    capabilities: frozenset[Capability] = frozenset(Capability)


def create_engine() -> OpenEyeEngine:
    """Create the engine after checking the licences it needs.

    :raises EngineUnavailableError: When OEChem or OEDepict is not licensed.
    """
    if not oechem.OEChemIsLicensed():
        raise EngineUnavailableError("openeye", "OEChem is not licensed")
    if not oedepict.OEDepictIsLicensed():
        raise EngineUnavailableError("openeye", "OEDepict is not licensed")
    return OpenEyeEngine()


ENGINE: OpenEyeEngine = create_engine()
