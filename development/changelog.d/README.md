# Changelog fragments

Each change of a component adds one small file to this folder. Do not edit `CHANGELOG.md` for
the change. Two branches then do not change the same lines of `CHANGELOG.md`.

`release.py` joins the files into the open entries of `CHANGELOG.md`, and it deletes each file
that it joined. An entry is open if the last release does not have its heading.

```bash
python development/dev_tools/release.py changelog --check   # print the result, write nothing
python development/dev_tools/release.py changelog           # join, and delete the files
```

`release.py prepare` does the join first. A person writes the heading of an entry, its line
`Version part:` and its summary in `CHANGELOG.md`, as before.

## The name of a file

The name has the form `<component>-<slug>.md`. The slug holds lowercase letters, digits, `_` and
`-`, and it says what changed, for example `ontology-range_of_in_scope_of.md`. The files join in
the order of their names.

| First part of the name | Entry in `CHANGELOG.md` |
| :--- | :--- |
| `ontology` | The newest entry `## Ontology <version>` |
| `shapes` | The newest entry `## SHACL shapes <version>` |
| `augmentation` | The newest entry `## Augmentation <version>` |
| `alignment` | The newest entry `## Alignment <version>` |
| `design` | The newest entry `## Design record <version>` |
| `general` | The entry that the line `Entry:` of the file names |

If the shapes ship with a release of the ontology, use `ontology`, and name the heading of the
shapes in the line `Heading:`.

## The content of a file

The file has up to two lines at its top, then an empty line, then the text.

| Part | Required | Meaning |
| :--- | :--- | :--- |
| `Heading: <text>` | No | The text of a `###` heading of the entry. The text goes to the end of that part. If the entry does not have the heading, the join adds it at the end of the entry. With no such line, the text goes to the end of the part before the first `###` heading. |
| `Entry: <title>` | Only in a `general` file | The title of an entry of no component, without its date, for example `File names and folders`. |
| The text | Yes | Markdown, as it goes into `CHANGELOG.md`. Usually this is one list item that starts with `- `, with each next line indented by two spaces. No line starts with `#`. |

A list item joins the list above it. Each other text starts a new paragraph.

An example is the file `ontology-context_scope.md`:

```markdown
Heading: A goal is in the scope of a context above it

- `gsn:inScopeOf` is new. It relates an element to each context that is in scope for it.
```
