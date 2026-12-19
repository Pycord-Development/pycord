from sphinx.application import Sphinx
from sphinx.domains.python import PythonDomain

# A majority of the library references enums by just class name.
# Since they have been moved to technically be under `discord.enums.`
# in the documentation (due to the use of automodule), to avoid
# touching every file to update enum types,
# we just point failed lookups to `discord.enums.`


def _alias_targets(target: str) -> list[str]:
    if target == "discord.enums" or target.startswith("discord.enums."):
        rest = target.removeprefix("discord.enums")
        return [f"discord{rest}"]
    if target == "discord" or target.startswith("discord."):
        rest = target.removeprefix("discord")
        return [f"discord.enums{rest}"]
    if target == "enums" or target.startswith("enums."):
        rest = target.removeprefix("enums")
        return [f"discord{rest}", f"discord.enums{rest}"]
    return [f"discord.{target}", f"discord.enums.{target}"]


def _resolve_with_fallback(
    py_domain: PythonDomain,
    env,
    app: Sphinx,
    refdoc: str,
    reftype: str,
    target: str,
    node,
    contnode,
):
    alt_node = node.copy()
    alt_node["reftarget"] = target
    resolved = py_domain.resolve_xref(
        env, refdoc, app.builder, reftype, target, alt_node, contnode
    )
    if resolved is not None:
        return resolved

    entry = py_domain.objects.get(target)
    if entry is not None and entry[2] != reftype:
        return py_domain.resolve_xref(
            env, refdoc, app.builder, entry[2], target, alt_node, contnode
        )
    return None


def resolve_enum_alias(app: Sphinx, env, node, contnode):
    if node.get("refdomain") != "py":
        return None

    target = node.get("reftarget", "")
    py_domain: PythonDomain = env.get_domain("py")
    reftype = node.get("reftype", "")
    refdoc = node.get("refdoc", "")

    matches = py_domain.find_obj(
        env,
        node.get("py:module"),
        node.get("py:class"),
        target,
        reftype,
        searchmode=1,
    )
    for name, _ in matches:
        resolved = _resolve_with_fallback(
            py_domain, env, app, refdoc, reftype, name, node, contnode
        )
        if resolved is not None:
            return resolved

    for alt_target in _alias_targets(target):
        if alt_target not in py_domain.objects:
            continue
        resolved = _resolve_with_fallback(
            py_domain, env, app, refdoc, reftype, alt_target, node, contnode
        )
        if resolved is not None:
            return resolved

    return None


def setup(app: Sphinx):
    app.connect("missing-reference", resolve_enum_alias, priority=900)
