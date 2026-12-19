from sphinx.application import Sphinx


# remove the MIT license text when using automodule
def skip_license_module_docstring(app, what, name, obj, options, lines):
    if what != "module":
        return
    for i, line in enumerate(lines):
        if "The MIT License" in line:
            del lines[i:]
            break


def setup(app: Sphinx):
    app.connect("autodoc-process-docstring", skip_license_module_docstring)
