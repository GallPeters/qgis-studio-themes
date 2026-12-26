"""Update the plugin's translation files (i18n/qgis_studio_themes_*.ts).

    python3 tools/update_translations.py            update every .ts file
    python3 tools/update_translations.py --compile  the same, then the .qm files
    python3 tools/update_translations.py --check    change nothing; fail if a
                                                    file is out of date, not
                                                    complete or not compiled
    python3 tools/update_translations.py --add de   start a language

Needs neither QGIS nor PyQt: the texts are read from the source code.
Existing translations are kept, new texts are added as unfinished and texts
no longer used are dropped. Translate the .ts files with Qt Linguist or a
text editor, then compile them (Qt's lrelease: in the PATH, or named in the
LRELEASE environment variable). QGIS only reads the .qm files, so both go
into git, and into the release zip with the rest of the plugin.

Why not Qt's own pylupdate6: most texts are in tables (studio_ribbon.TABS,
LABELS_BY_NAME...), translated by a tr(variable) it cannot follow. TABLES
below says where they are; a new table of texts must be added there.
"""
import argparse
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from xml.sax.saxutils import escape

PLUGIN_DIR = Path(__file__).resolve().parent.parent
I18N_DIR = PLUGIN_DIR / "i18n"
# Placeholders such as {size}, which a translation must keep.
PLACEHOLDER = re.compile(r"\{\w*\}")


def parse(name):
    return ast.parse((PLUGIN_DIR / name).read_text(encoding="utf-8"))


def assignments(body):
    """{name: value node} of the plain assignments in a module's or a
    class's body."""
    return {
        target.id: node.value
        for node in body if isinstance(node, ast.Assign)
        for target in node.targets if isinstance(target, ast.Name)
    }


# studio_i18n's constants: the context, the file names' prefix and the
# comments telling the uses of a text apart (TAB, GROUP...).
NAMES = {
    name: node.value for name, node in assignments(parse("studio_i18n.py").body).items()
    if isinstance(node, ast.Constant)
}


def tab_names(values):
    """TABS: (tab name, groups) pairs."""
    return [tab.elts[0].value for tab in values["TABS"].elts]


def group_names(values):
    """TABS: the first item of each group; a group used on several tabs is
    a constant of its own (SELECT_GROUP)."""
    groups = [group for tab in values["TABS"].elts for group in tab.elts[1].elts]
    groups = [values[group.id] if isinstance(group, ast.Name) else group for group in groups]
    return [group.elts[0].value for group in groups]


def dict_values(table):
    """The values of a {name: text} table."""
    return lambda values: list(ast.literal_eval(values[table]).values())


def file_kinds(values):
    """FILE_KINDS: {extension: (text, icon)}."""
    return [kind for kind, _icon in ast.literal_eval(values["FILE_KINDS"]).values()]


def choices(table):
    """The settings dialog's (value, text) pairs."""
    return lambda values: [text for _value, text in ast.literal_eval(values[table])]


def text(name):
    """A single text kept in a constant."""
    return lambda values: [ast.literal_eval(values[name])]


# The texts tr() is given in a variable: (file, class or None for the
# module, the function listing them, the comment they are translated with).
DIALOG = ("qgis_studio_themes.py", "SettingsDialog")
TABLES = (
    ("studio_ribbon.py", None, tab_names, "TAB"),
    ("studio_ribbon.py", None, group_names, "GROUP"),
    ("studio_ribbon.py", None, dict_values("LABELS_BY_NAME"), "BUTTON"),
    ("studio_toolbars.py", None, dict_values("SHORT_NAMES"), "SHORT_NAME"),
    ("studio_toolbars.py", None, dict_values("ABBREVIATIONS"), "ABBREVIATION"),
    ("studio_layers.py", None, file_kinds, None),
    *((*DIALOG, choices(table), None)
      for table in ("INTERFACES", "ICON_STYLES", "DENSITIES", "POSITIONS", "NAMES", "WEIGHTS")),
    (*DIALOG, text("RIBBON_BOTTOM"), None),
    (*DIALOG, text("SMALL_SCREEN_TIP"), None),
)


def collect():
    """{(source text, comment or ""): file it is first used in}, in the
    order of the code."""
    found = {}
    for path in sorted(PLUGIN_DIR.glob("*.py")):
        tree = parse(path.name)
        classes = {node.name: node.body for node in tree.body if isinstance(node, ast.ClassDef)}
        for file, owner, read, comment in TABLES:
            if file == path.name:
                values = assignments(classes[owner] if owner else tree.body)
                for source in read(values):
                    found.setdefault((source, NAMES[comment] if comment else ""), file)
        # tr("text") and tr("text", COMMENT), in the order of the lines.
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "tr"]
        for call in sorted(calls, key=lambda node: (node.lineno, node.col_offset)):
            source = call.args[0]
            # Anything but a literal comes from one of TABLES.
            if isinstance(source, ast.Constant):
                comment = NAMES[call.args[1].id] if len(call.args) > 1 else ""
                found.setdefault((source.value, comment), path.name)
    return found


def read_ts(path):
    """{(source text, comment): translation} of a .ts file, "" for the
    unfinished ones."""
    if not path.exists():
        return {}
    done = {}
    for message in ElementTree.parse(path).getroot().iter("message"):
        translation = message.find("translation")
        finished = translation is not None and translation.get("type") is None
        done[message.findtext("source"), message.findtext("comment") or ""] = (
            translation.text or "" if finished else "")
    return done


def ts_text(language, texts, done):
    """The content of a .ts file. Without line numbers: they would change
    the file on every edit of the code."""
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>', "<!DOCTYPE TS>",
        f'<TS version="2.1" language="{language}" sourcelanguage="en">',
        "<context>", f"    <name>{NAMES['CONTEXT']}</name>",
    ]
    for (source, comment), file in texts.items():
        translation = done.get((source, comment), "")
        lines += ["    <message>", f'        <location filename="../{file}"/>',
                  f"        <source>{escape(source)}</source>"]
        if comment:
            lines.append(f"        <comment>{escape(comment)}</comment>")
        lines.append(f"        <translation>{escape(translation)}</translation>" if translation
                     else '        <translation type="unfinished"></translation>')
        lines.append("    </message>")
    return "\n".join([*lines, "</context>", "</TS>", ""])


def problems(texts, done):
    """What keeps a translation from being complete."""
    found = []
    for source, comment in texts:
        translation = done.get((source, comment), "")
        if not translation:
            found.append(f"not translated: {source!r} ({comment or 'no comment'})")
        elif sorted(PLACEHOLDER.findall(source)) != sorted(PLACEHOLDER.findall(translation)):
            found.append(f"placeholders differ: {source!r} -> {translation!r}")
        elif comment in (NAMES["SHORT_NAME"], NAMES["ABBREVIATION"]):
            limit = 4 if comment == NAMES["SHORT_NAME"] else 3
            if len(translation) > limit:
                found.append(f"longer than {limit} letters: {translation!r}")
    return found


def compile_ts(path, target):
    """Compile a .ts file into the .qm file `target`."""
    lrelease = os.environ.get("LRELEASE") or shutil.which("lrelease6") or shutil.which("lrelease")
    if lrelease is None:
        sys.exit("lrelease not found: install Qt's Linguist tools or set LRELEASE")
    subprocess.run([lrelease, "-silent", str(path), "-qm", str(target)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("--add", metavar="LANGUAGE", help="start a translation (de, pt_BR...)")
    parser.add_argument("--compile", action="store_true", help="write the .qm files too")
    parser.add_argument("--check", action="store_true", help="change nothing, fail if anything is out of date")
    options = parser.parse_args()
    if options.check and (options.add or options.compile):
        parser.error("--check changes nothing: use it alone")
    texts = collect()
    prefix = NAMES["FILE_PREFIX"] + "_"
    paths = set(I18N_DIR.glob(f"{prefix}*.ts"))
    if options.add:
        paths.add(I18N_DIR / f"{prefix}{options.add}.ts")
    failed = False
    for path in sorted(paths):
        done = read_ts(path)
        content = ts_text(path.stem.removeprefix(prefix), texts, done)
        found = problems(texts, done)
        compiled = path.with_suffix(".qm")
        if options.check:
            if path.read_text(encoding="utf-8") != content:
                found.append("out of date: run tools/update_translations.py --compile")
            with tempfile.TemporaryDirectory() as folder:
                fresh = Path(folder) / compiled.name
                compile_ts(path, fresh)
                if not compiled.exists() or compiled.read_bytes() != fresh.read_bytes():
                    found.append("the .qm file is not compiled from this .ts file")
            failed = failed or bool(found)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
            if options.compile:
                compile_ts(path, compiled)
        print(f"{path.name}: {len(texts)} texts, {len(found)} to look at")
        for line in found:
            print(f"  {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
