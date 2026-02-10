#!/usr/bin/env python3
import re
import shutil
from pathlib import Path


def parse_grammar(ebnf_path: Path):
    content = ebnf_path.read_text()

    # ---------------- Keywords ----------------
    keywords = []
    for m in re.finditer(r"KEYWORD_\w+\s*=\s*'([^']+)'\s*;", content):
        keywords.append(m.group(1))

    # ---------------- Builtins ----------------
    builtins = set()
    for m in re.finditer(r"builtin_\w+\s*=\s*KEYWORD_(\w+)\b", content):
        name = m.group(1)
        for km in re.finditer(rf"KEYWORD_{name}\s*=\s*'([^']+)'\s*;", content):
            builtins.add(km.group(1))

    keywords = [kw for kw in keywords if kw not in builtins]

    # ---------------- Types ----------------
    types = []
    for m in re.finditer(r"SIMPLE_TYPE\s*=\s*'([^']+)'", content):
        types.append(m.group(1))

    return sorted(keywords), sorted(builtins), sorted(set(types))


def generate_xml(keywords, builtins, types):
    xml = []

    xml.append('''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE language SYSTEM "language.dtd">
<language name="Amber"
          version="1"
          kateversion="5.1"
          section="Scripts"
          extensions="*.ab"
          mimetype="text/x-amber-source"
          casesensitive="1"
          author="Amber Language Team"
          license="LGPL">

  <highlighting>

    <list name="keywords">
''')
    for kw in keywords:
        xml.append(f'      <item>{kw}</item>\n')
    xml.append('''    </list>

    <list name="builtins">
''')
    for bi in builtins:
        xml.append(f'      <item>{bi}</item>\n')
    xml.append('''    </list>

    <list name="types">
''')
    for tp in types:
        xml.append(f'      <item>{tp}</item>\n')
    xml.append('''    </list>

    <contexts>

      <!-- Shebang -->
      <context name="Shebang" attribute="Normal Text" lineEndContext="Normal" lineEmptyContext="Normal" fallthrough="true" fallthroughContext="Normal">
        <Detect2Chars column="0" char="#" char1="!" context="ShebangLine" attribute="Comment" />
      </context>
      <context name="ShebangLine" attribute="Comment" lineEndContext="#pop"/>

      <!-- String -->
      <context name="String" attribute="String" lineEndContext="#pop">
        <RegExpr attribute="String" String="\\\\[\\\\&quot;nrt]"/>
        <DetectChar attribute="String" char="&quot;" context="#pop"/>
      </context>

      <!-- Normal -->
      <context name="Normal" attribute="Normal Text" lineEndContext="#stay">
        <DetectSpaces/>
        <Detect2Chars column="0" char="#" char1="!" attribute="Comment" context="Shebang"/>
        <RegExpr attribute="Comment" String="//.*$"/>
        <keyword attribute="Keyword" String="keywords"/>
        <keyword attribute="Built-in Objects" String="builtins"/>
        <keyword attribute="Data Type" String="types"/>
        <DetectChar attribute="String" context="String" char="&quot;"/>
        <Int attribute="Number"/>
        <RegExpr attribute="Variable" String="[A-Za-z_][A-Za-z0-9_]*"/>
        <RegExpr attribute="Operator" String="(==|!=|&lt;=|&gt;=|[+*/%&lt;&gt;?=])"/>
        <DetectChar attribute="Symbol" char="("/>
        <DetectChar attribute="Symbol" char=")"/>
        <DetectChar attribute="Symbol" char="{"/>
        <DetectChar attribute="Symbol" char="}"/>
        <DetectChar attribute="Symbol" char="["/>
        <DetectChar attribute="Symbol" char="]"/>
      </context>

    </contexts>

    <itemDatas>
      <itemData name="Normal Text" defStyleNum="dsNormal" spellChecking="false" />
      <itemData name="Keyword" defStyleNum="dsKeyword" spellChecking="false" />
      <itemData name="Built-in Objects" defStyleNum="dsBuiltIn" spellChecking="false" />
      <itemData name="Data Type" defStyleNum="dsDataType" spellChecking="false" />
      <itemData name="String" defStyleNum="dsString" />
      <itemData name="Comment" defStyleNum="dsComment" />
      <itemData name="Number" defStyleNum="dsDecVal" spellChecking="false" />
      <itemData name="Variable" defStyleNum="dsVariable" spellChecking="false" />
      <itemData name="Operator" defStyleNum="dsOperator" spellChecking="false" />
      <itemData name="Symbol" defStyleNum="dsChar" spellChecking="false" />
    </itemDatas>

  </highlighting>

  <general>
    <comments>
      <comment name="singleLine" start="//" position="afterwhitespace"/>
      <comment name="multiLine" start="/*" end="*/" region="Comment" />
    </comments>
    <keywords casesensitive="1" />
  </general>

</language>
''')

    return "".join(xml)

def main():
    base_path = Path(__file__).parent.parent
    grammar_path = base_path / "grammar.ebnf"
    output_path = base_path / "data" / "syntax" / "amber.xml"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    keywords, builtins, types = parse_grammar(grammar_path)
    xml_content = generate_xml(keywords, builtins, types)
    output_path.write_text(xml_content)

    kde_syntax_dir = (
        Path.home()
        / ".local"
        / "share"
        / "org.kde.syntax-highlighting"
        / "syntax"
    )
    kde_syntax_dir.mkdir(parents=True, exist_ok=True)

    kde_output_path = kde_syntax_dir / "amber.xml"
    shutil.copy2(output_path, kde_output_path)

    print(f"Keywords: {len(keywords)}")
    print(f"Builtins: {len(builtins)}")
    print(f"Types: {len(types)}")
    print(f"Generated: {output_path}")
    print(f"Installed: {kde_output_path}")


if __name__ == "__main__":
    main()
