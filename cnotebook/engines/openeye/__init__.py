"""The OpenEye Toolkits engine. Importing this package imports OpenEye."""

from __future__ import annotations

from openeye import oechem, oedepict

from cnotebook.core.errors import EngineUnavailableError
from cnotebook.engines.base import Capability
from cnotebook.engines.openeye import io as _io
from cnotebook.engines.openeye import threed as _threed
from cnotebook.engines.openeye.depict import DepictMixin
from cnotebook.engines.openeye.fingerprints import FingerprintMixin
from cnotebook.engines.openeye.match import MatchMixin
from cnotebook.engines.openeye.molecules import MoleculeMixin

__all__ = ["ENGINE", "OpenEyeEngine", "create_engine"]


class OpenEyeEngine(MoleculeMixin, DepictMixin, MatchMixin, FingerprintMixin):
    """cnotebook's engine protocol implemented with the OpenEye Toolkits."""

    name = "openeye"
    capabilities: frozenset[Capability] = frozenset(Capability)

    def ensure_3d(self, mol, *, generate):
        return _threed.ensure_3d(mol, generate=generate)

    def conformers(self, mol):
        return _threed.conformers(mol)

    def to_sdf(self, mol):
        return _threed.to_sdf(mol)

    def to_pdb(self, mol):
        return _threed.to_pdb(mol)

    def has_residue_info(self, mol):
        return _threed.has_residue_info(mol)

    def design_unit_to_pdb(self, du):
        return _threed.design_unit_to_pdb(du)

    def scalar_grid_to_ccp4(self, grid):
        return _threed.scalar_grid_to_ccp4(grid)

    def read(self, data, fmt, *, skip_invalid=True):
        # oemolistream skips unreadable records without reporting them, so skip_invalid
        # cannot be honoured here; it is accepted to satisfy the protocol
        return _io.read(data, fmt)

    def read_design_unit(self, data):
        return _io.read_design_unit(data)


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
