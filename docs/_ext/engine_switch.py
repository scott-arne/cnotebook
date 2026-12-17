"""Sphinx extension that provides the ``engine`` directive for the docs.

The directive marks a passage as specific to one chemistry toolkit. The
client-side script (``js/engine-switch.js``) shows one engine at a time; every
other builder keeps both blocks, each introduced by its label.
"""

from typing import ClassVar

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective

ENGINES = {"openeye": "OpenEye Toolkits", "rdkit": "RDKit"}


class EngineDirective(SphinxDirective):
    """Wrap the body in a container tagged with the engine it belongs to."""

    required_arguments = 1
    has_content = True
    option_spec: ClassVar = {"unpaired": directives.flag}

    def run(self) -> list[nodes.Node]:
        name = self.arguments[0]
        if name not in ENGINES:
            raise self.error(
                f'Unknown engine "{name}"; expected one of: {", ".join(ENGINES)}.'
            )
        container = nodes.container(classes=["engine-block", f"engine-{name}"])
        container += nodes.paragraph(text=ENGINES[name], classes=["engine-label"])
        # nested_parse rather than parse_content_to_nodes() (Sphinx 7.4+), written
        # when the docs requirements still allowed 7.0; both work on the 9.0.2 floor.
        self.state.nested_parse(self.content, self.content_offset, container)
        return [container]


def setup(app: Sphinx) -> dict:
    """Register the directive and the assets of the engine switch.

    :param app: The Sphinx application.
    :returns: Extension metadata.
    """
    app.add_directive("engine", EngineDirective)
    app.add_css_file("css/engine-switch.css")
    # No defer/async: the script must set the engine class before first paint.
    app.add_js_file("js/engine-switch.js")
    return {"parallel_read_safe": True, "parallel_write_safe": True}
