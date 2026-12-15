# Amber Syntax file for Kate

<img width="1067" height="710" alt="Image" src="https://github.com/user-attachments/assets/5d693387-956f-456c-8f9e-06f3d662dd16" />

Put the `amber.xml` in the folder based on the [KDE documentation](https://invent.kde.org/frameworks/syntax-highlighting#syntax-definition-files).

## Update syntax

The `generate_syntax.py` script reads Amber's `grammar.ebnf` to update the lists of keywords, builtins, command modifiers, failure handlers, types and constants, then writes `data/syntax/amber.xml` and installs it in the local user folder on Linux.

```sh
# Script placed in Amber's scripts folder: finds grammar.ebnf in the repository root
python3 generate_syntax.py
# Or pass the grammar explicitly (relative to the working directory) and skip the installation step
python3 generate_syntax.py ../amber/grammar.ebnf --no-install
```

Copy `data/syntax/amber.xml` to `amber.xml` in the repository root to keep both in sync.

Besides keywords, the definition highlights strings and commands (also across multiple lines) with escapes and `{...}` interpolation, command options, integer and float literals, doc comments, compiler flags, function names and supports folding of `{ }` blocks.