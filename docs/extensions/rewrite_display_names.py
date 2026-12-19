from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx

to_rewrite = ("discord.enums.",)


def rewrite_enums_display_name(app: Sphinx, domain: str, objtype: str, contentnode):
    if domain != "py" or objtype not in ("class", "exception"):
        return
    desc = contentnode.parent
    if not isinstance(desc, addnodes.desc):
        return
    for sig in desc.findall(addnodes.desc_signature):
        for addname in sig.findall(addnodes.desc_addname):
            text = addname.astext()
            if text.startswith(to_rewrite):
                addname.replace_self(
                    addnodes.desc_addname("", "", nodes.Text("discord."))
                )


def setup(app: Sphinx):
    app.connect("object-description-transform", rewrite_enums_display_name)
