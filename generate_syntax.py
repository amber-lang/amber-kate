#!/usr/bin/env python3
"""Generate the Kate syntax definition for Amber from Amber's `grammar.ebnf`."""
import argparse
import re
import shutil
from pathlib import Path

# Keywords that get a dedicated style. Every other keyword from the grammar
# falls back to the generic "Keyword" style, so new keywords are never lost.
CONTROL_FLOW = {"if", "else", "then", "for", "in", "while", "loop", "break", "continue", "return", "fail"}
IMPORTS = {"import", "from"}
OPERATOR_WORDS = {"and", "or", "not", "is", "as"}
# `unsafe` is a deprecated alias of `trust` and is not part of `command_modifier`
DEPRECATED_MODIFIERS = {"unsafe"}
# `status` is a builtin-like expression, but the grammar does not name it `builtin_*`
EXTRA_BUILTINS = {"status"}


def keyword_refs(content: str, rule: str):
    """Return the keyword values referenced by `KEYWORD_*` in the given EBNF rule."""
    match = re.search(rf"^{rule}\s*=(.*?);", content, re.MULTILINE | re.DOTALL)
    if not match:
        return set()
    names = re.findall(r"KEYWORD_(\w+)", match.group(1))
    values = set()
    for name in names:
        value = re.search(rf"KEYWORD_{name}\s*=\s*'([^']+)'\s*;", content)
        if value:
            values.add(value.group(1))
    return values


def quoted_values(content: str, rule: str):
    """Return all quoted literals of the given EBNF rule."""
    match = re.search(rf"^{rule}\s*=(.*?);", content, re.MULTILINE | re.DOTALL)
    return set(re.findall(r"'([^']+)'", match.group(1))) if match else set()


def parse_grammar(ebnf_path: Path):
    content = ebnf_path.read_text()

    keywords = set(re.findall(r"KEYWORD_\w+\s*=\s*'([^']+)'\s*;", content))

    builtins = set(EXTRA_BUILTINS)
    for m in re.finditer(r"builtin_\w+\s*=\s*KEYWORD_(\w+)\b", content):
        for km in re.finditer(rf"KEYWORD_{m.group(1)}\s*=\s*'([^']+)'\s*;", content):
            builtins.add(km.group(1))

    modifiers = keyword_refs(content, "command_modifier") | (DEPRECATED_MODIFIERS & keywords)
    handlers = (
        keyword_refs(content, "failure_block")
        | keyword_refs(content, "success_block")
        | keyword_refs(content, "exited_block")
    )
    types = {t for t in quoted_values(content, "SIMPLE_TYPE") if t[0].isupper()}
    constants = quoted_values(content, "boolean") | quoted_values(content, "null")

    categories = {
        "builtins": builtins,
        "modifiers": modifiers,
        "handlers": handlers,
        "control": CONTROL_FLOW & keywords,
        "imports": IMPORTS & keywords,
        "operators": OPERATOR_WORDS & keywords,
    }
    categorized = set().union(*categories.values())
    categories["keywords"] = keywords - categorized
    categories["types"] = types
    categories["constants"] = constants
    return {name: sorted(values) for name, values in categories.items()}


def xml_list(name, items):
    body = "".join(f"      <item>{item}</item>\n" for item in items)
    return f'    <list name="{name}">\n{body}    </list>\n'


def generate_xml(lists):
    xml_lists = "\n".join(xml_list(name, items) for name, items in lists.items())
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE language>
<language name="Amber"
          version="2"
          kateversion="5.62"
          section="Scripts"
          extensions="*.ab"
          mimetype="text/x-amber-source"
          casesensitive="1"
          author="Amber Language Team"
          license="LGPL">

  <highlighting>

{xml_lists}
    <contexts>

      <!-- Normal -->
      <context name="Normal" attribute="Normal Text" lineEndContext="#stay">
        <DetectSpaces/>
        <RegExpr attribute="Shebang" String="^#!.*$" column="0"/>
        <StringDetect attribute="Doc Comment" String="///" context="DocComment"/>
        <Detect2Chars attribute="Comment" char="/" char1="/" context="Comment"/>
        <RegExpr attribute="Attribute" String="#\\[[A-Za-z_][A-Za-z0-9_]*\\]"/>
        <DetectChar attribute="String" char="&quot;" context="String"/>
        <DetectChar attribute="Command" char="$" context="Command"/>
        <WordDetect attribute="Keyword" String="fun" context="FunctionName"/>
        <keyword attribute="Control Flow" String="control"/>
        <keyword attribute="Import" String="imports"/>
        <keyword attribute="Handler" String="handlers"/>
        <keyword attribute="Modifier" String="modifiers"/>
        <keyword attribute="Operator" String="operators"/>
        <keyword attribute="Keyword" String="keywords"/>
        <keyword attribute="Built-in Objects" String="builtins"/>
        <keyword attribute="Data Type" String="types"/>
        <keyword attribute="Constant" String="constants"/>
        <RegExpr attribute="Float" String="\\b[0-9]+\\.[0-9]+\\b|(?&lt;![\\w.])\\.[0-9]+\\b"/>
        <Int attribute="Number"/>
        <RegExpr attribute="Function" String="\\b[A-Za-z_][A-Za-z0-9_]*(?=\\()"/>
        <RegExpr attribute="Variable" String="\\b[A-Za-z_][A-Za-z0-9_]*\\b"/>
        <RegExpr attribute="Operator" String="\\.\\.=?|[-+*/%]=?|[=!&lt;&gt;]=|[&lt;&gt;=|?]"/>
        <DetectChar attribute="Symbol" char="{{" beginRegion="Brace"/>
        <DetectChar attribute="Symbol" char="}}" endRegion="Brace"/>
        <AnyChar attribute="Symbol" String="()[],:;"/>
      </context>

      <!-- Function name after `fun` -->
      <context name="FunctionName" attribute="Normal Text" lineEndContext="#pop" fallthroughContext="#pop">
        <DetectSpaces/>
        <RegExpr attribute="Function" String="[A-Za-z_][A-Za-z0-9_]*" context="#pop"/>
      </context>

      <!-- Comments -->
      <context name="Comment" attribute="Comment" lineEndContext="#pop">
        <DetectSpaces/>
        <IncludeRules context="##Comments"/>
      </context>
      <context name="DocComment" attribute="Doc Comment" lineEndContext="#pop">
        <DetectSpaces/>
        <IncludeRules context="##Comments"/>
      </context>

      <!-- String (may span lines) -->
      <context name="String" attribute="String" lineEndContext="#stay">
        <RegExpr attribute="Escape" String="\\\\."/>
        <DetectChar attribute="Interpolation" char="{{" context="Interpolation"/>
        <DetectChar attribute="String" char="&quot;" context="#pop"/>
      </context>

      <!-- Command (may span lines) -->
      <context name="Command" attribute="Command" lineEndContext="#stay">
        <RegExpr attribute="Escape" String="\\\\."/>
        <DetectChar attribute="Interpolation" char="{{" context="Interpolation"/>
        <RegExpr attribute="Command Option" String="(?:^|(?&lt;=[\\s$]))--?[A-Za-z0-9][A-Za-z0-9_-]*"/>
        <DetectChar attribute="Command" char="$" context="#pop"/>
      </context>

      <!-- Interpolated expression inside a string or command -->
      <context name="Interpolation" attribute="Normal Text" lineEndContext="#stay">
        <DetectChar attribute="Interpolation" char="}}" context="#pop"/>
        <DetectChar attribute="Symbol" char="{{" context="InterpolationBlock" beginRegion="Brace"/>
        <IncludeRules context="Normal"/>
      </context>

      <!-- Block nested in an interpolation, e.g. a `failed {{ ... }}` handler -->
      <context name="InterpolationBlock" attribute="Normal Text" lineEndContext="#stay">
        <DetectChar attribute="Symbol" char="}}" context="#pop" endRegion="Brace"/>
        <DetectChar attribute="Symbol" char="{{" context="InterpolationBlock" beginRegion="Brace"/>
        <IncludeRules context="Normal"/>
      </context>

    </contexts>

    <itemDatas>
      <itemData name="Normal Text" defStyleNum="dsNormal" spellChecking="false" />
      <itemData name="Keyword" defStyleNum="dsKeyword" spellChecking="false" />
      <itemData name="Control Flow" defStyleNum="dsControlFlow" spellChecking="false" />
      <itemData name="Import" defStyleNum="dsImport" spellChecking="false" />
      <itemData name="Handler" defStyleNum="dsControlFlow" spellChecking="false" />
      <itemData name="Modifier" defStyleNum="dsExtension" spellChecking="false" />
      <itemData name="Built-in Objects" defStyleNum="dsBuiltIn" spellChecking="false" />
      <itemData name="Function" defStyleNum="dsFunction" spellChecking="false" />
      <itemData name="Data Type" defStyleNum="dsDataType" spellChecking="false" />
      <itemData name="Constant" defStyleNum="dsConstant" spellChecking="false" />
      <itemData name="Number" defStyleNum="dsDecVal" spellChecking="false" />
      <itemData name="Float" defStyleNum="dsFloat" spellChecking="false" />
      <itemData name="String" defStyleNum="dsString" />
      <itemData name="Escape" defStyleNum="dsSpecialChar" spellChecking="false" />
      <itemData name="Interpolation" defStyleNum="dsSpecialChar" spellChecking="false" />
      <itemData name="Command" defStyleNum="dsSpecialString" spellChecking="false" />
      <itemData name="Command Option" defStyleNum="dsAttribute" spellChecking="false" />
      <itemData name="Comment" defStyleNum="dsComment" />
      <itemData name="Doc Comment" defStyleNum="dsDocumentation" />
      <itemData name="Shebang" defStyleNum="dsPreprocessor" spellChecking="false" />
      <itemData name="Attribute" defStyleNum="dsPreprocessor" spellChecking="false" />
      <itemData name="Variable" defStyleNum="dsVariable" spellChecking="false" />
      <itemData name="Operator" defStyleNum="dsOperator" spellChecking="false" />
      <itemData name="Symbol" defStyleNum="dsNormal" spellChecking="false" />
    </itemDatas>

  </highlighting>

  <general>
    <comments>
      <comment name="singleLine" start="//" position="afterwhitespace"/>
    </comments>
    <keywords casesensitive="1" />
  </general>

</language>
'''


def default_grammar(base_path: Path) -> Path:
    """`grammar.ebnf` next to the script, or in the parent folder (Amber's `scripts/` layout)."""
    for candidate in (base_path / "grammar.ebnf", base_path.parent / "grammar.ebnf"):
        if candidate.exists():
            return candidate
    return base_path / "grammar.ebnf"


def main():
    base_path = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grammar", nargs="?", type=Path, default=default_grammar(base_path),
                        help="path to Amber's grammar.ebnf (default: next to this script or in its parent folder)")
    parser.add_argument("--no-install", action="store_true",
                        help="only write data/syntax/amber.xml, do not install it for the current user")
    args = parser.parse_args()

    output_path = base_path / "data" / "syntax" / "amber.xml"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lists = parse_grammar(args.grammar)
    output_path.write_text(generate_xml(lists))

    for name, items in lists.items():
        print(f"{name.capitalize()}: {len(items)}")
    print(f"Generated: {output_path}")

    if not args.no_install:
        kde_syntax_dir = Path.home() / ".local" / "share" / "org.kde.syntax-highlighting" / "syntax"
        kde_syntax_dir.mkdir(parents=True, exist_ok=True)
        kde_output_path = kde_syntax_dir / "amber.xml"
        shutil.copy2(output_path, kde_output_path)
        print(f"Installed: {kde_output_path}")


if __name__ == "__main__":
    main()
