# HTML File Validator

A command-line program that reads an HTML file and checks that its tags are
correctly structured and properly closed. It reports either that the file is
valid or the first problem found, along with the line number.

## Contents

| File | Description |
|---|---|
| `validator.py` | Main program. Reads the file, tokenizes the markup, validates it, and reports the result. |
| `stack.py` | Stack implementation (linked list) providing `push`, `pop`, `peek` and `is_empty`. |
| `node.py` | Node class used by the stack. Stores a tag's name and line number. |
| `test_validator.py` | Automated test suite (71 tests). |

All files must be kept in the same folder.

## Requirements

Python 3.7 or later. No external libraries are needed.

## Usage

    python validator.py <file.html>

### Output

- Valid file:

      Valid HTML under the assignment rules

- Invalid file: the first problem and its line number, for example:

      Line 6: Expected </em>, found </p>

- Unreadable file: a short error message (file not found, not a file,
  permission denied, or not valid UTF-8).

Exit codes: `0` valid, `1` invalid, `2` file or usage error.

## How It Works

1. **Tokenizing:** The source is scanned once and split into text, opening tags,
   closing tags, comments and the doctype. Line numbers are tracked from 1, and
   a `>` inside a quoted attribute value is treated as part of the value.
   Malformed or unfinished markup is detected at this stage.
2. **Validating:** The tokens are processed in order using the custom stack.
   Each opening tag is pushed with its name and line number, and each closing
   tag is compared against the top of the stack. Void elements (`br`, `hr`,
   `img`, `meta`, `link`, `input`) are never pushed. Tag names are compared
   case-insensitively.
3. **Document structure:** The validator also checks the doctype, the single
   `<html>` root, and that it contains exactly one `<head>` followed by one
   `<body>`.

## Running the Tests

    python test_validator.py

The tests cover valid documents, tag mismatches, unclosed tags, document
structure, malformed markup, and command-line behaviour. The summary line shows
the number of tests passed and failed.
