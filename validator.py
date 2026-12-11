import sys
from stack import Stack

VOID_TAGS = ("br", "hr", "img", "meta", "link", "input")
ROOT_ORDER = ("head", "body")
OK_MESSAGE = "Valid HTML under the assignment rules"

class Token:
    def __init__(self, kind, name, line):
        self.kind = kind
        self.name = name
        self.line = line

def read_file(path):
    # read the html file and show a useful message if it cannot be opened.
    try:
        with open(path, encoding="utf-8-sig") as file:
            contents = file.read()
        return contents

    except FileNotFoundError:
        print(f"Error: file '{path}' was not found.")
    except IsADirectoryError:
        print(f"Error: '{path}' is a directory, not a file.")
    except PermissionError:
        print(f"Error: permission denied for '{path}'.")
    except UnicodeDecodeError:
        print(f"Error: '{path}' is not valid UTF-8.")
    except OSError as error:
        print(f"Error: could not read '{path}': {error}")

    return None

def find_tag_end(text, start):
    # find the > that closes a tag. ignore it when it is inside quotes.
    quote = None
    position = start

    while position < len(text):
        character = text[position]

        if quote is None:
            if character == '"' or character == "'":
                quote = character
            elif character == ">":
                return position
        else:
            if character == quote:
                quote = None

        position += 1

    return -1

def find_comment_end(text, start):
    # html comments finish with the three-character sequence -->.
    position = start + 4

    while position + 2 < len(text):
        if text[position:position + 3] == "-->":
            return position + 2
        position += 1

    return -1

def is_valid_doctype(inner):
    parts = inner.split()

    if len(parts) != 2:
        return False

    if parts[0].lower() != "!doctype":
        return False

    if parts[1].lower() != "html":
        return False

    return True

def attributes_ok(text):
    # check each attribute, including whether its value is quoted.
    position = 0
    text_length = len(text)

    while position < text_length:
        if text[position].isspace():
            position += 1
            continue

        name_start = position

        while position < text_length:
            character = text[position]
            if character.isspace() or character in "=\"'/<>":
                break
            position += 1

        if position == name_start:
            return False

        next_position = position

        while next_position < text_length and text[next_position].isspace():
            next_position += 1

        if next_position < text_length and text[next_position] == "=":
            next_position += 1

            while next_position < text_length and text[next_position].isspace():
                next_position += 1

            if next_position >= text_length:
                return False

            if text[next_position] not in "\"'":
                return False

            quote = text[next_position]
            value_end = next_position + 1

            while value_end < text_length and text[value_end] != quote:
                value_end += 1

            if value_end >= text_length:
                return False

            position = value_end + 1

            if position < text_length and not text[position].isspace():
                return False
        else:
            # an attribute is also allowed to appear without a value.
            position = next_position

    return True

def tokenize(text):
    # turn the source into tokens so the validator can check it more easily.
    tokens = []
    text_length = len(text)
    position = 0
    line = 1
    text_line = None

    while position < text_length:
        character = text[position]

        if character != "<":
            if character == "\n":
                line += 1
            elif not character.isspace() and text_line is None:
                text_line = line

            position += 1
            continue

        if text_line is not None:
            tokens.append(Token("text", "", text_line))
            text_line = None

        if position + 1 >= text_length:
            return tokens, f"Line {line}: Unfinished tag"

        next_character = text[position + 1]

        if text.startswith("<!--", position):
            end = find_comment_end(text, position)

            if end == -1:
                return tokens, f"Line {line}: Unfinished comment"

            tokens.append(Token("comment", "", line))

        elif next_character == "!":
            end = text.find(">", position)

            if end == -1:
                return tokens, f"Line {line}: Unfinished doctype"

            doctype_text = text[position + 1:end]

            if not is_valid_doctype(doctype_text):
                return tokens, f"Line {line}: Invalid doctype"

            tokens.append(Token("doctype", "", line))

        else:
            closing_tag = next_character == "/"

            if closing_tag:
                name_start = position + 2
            else:
                name_start = position + 1

            if name_start >= text_length:
                return tokens, f"Line {line}: Unfinished tag"

            if not text[name_start].isalpha():
                return tokens, f"Line {line}: Bad tag"

            end = find_tag_end(text, position)

            if end == -1:
                return tokens, f"Line {line}: Unfinished tag"

            name_end = name_start

            while name_end < end:
                if text[name_end].isspace() or text[name_end] == "/":
                    break
                name_end += 1

            name = text[name_start:name_end].lower()

            valid_name = all(
                character.isalnum() or character in "-_:"
                for character in name
            )

            if not valid_name:
                return tokens, f"Line {line}: Bad tag"

            remaining_text = text[name_end:end]

            if closing_tag:
                if remaining_text.strip() != "":
                    return tokens, f"Line {line}: Bad closing tag </{name}>"

                tokens.append(Token("close", name, line))

            else:
                self_closing = remaining_text.endswith("/")

                if self_closing:
                    remaining_text = remaining_text[:-1]

                if not attributes_ok(remaining_text):
                    return tokens, f"Line {line}: Bad attribute in <{name}>"

                if self_closing:
                    token_kind = "self_closing"
                else:
                    token_kind = "open"

                tokens.append(Token(token_kind, name, line))

        line += text.count("\n", position, end + 1)
        position = end + 1

    if text_line is not None:
        tokens.append(Token("text", "", text_line))

    return tokens, None

def validate(tokens, tokenizer_error):
    # the stack holds tags that have opened but have not closed yet.
    stack = Stack()
    doctype_line = None
    root_seen = False
    expected_root_child = 0

    for token in tokens:
        kind = token.kind
        name = token.name
        line = token.line

        if kind == "comment":
            continue

        if kind == "doctype":
            if doctype_line is not None:
                return f"Line {line}: Duplicate doctype"

            doctype_line = line
            continue

        top = stack.peek()

        if kind == "text":
            if top is None:
                return f"Line {line}: Text outside the <html> root"

            if top.name == "html" or top.name == "head":
                return f"Line {line}: Text is not allowed directly inside <{top.name}>"

            continue

        if kind == "open" or kind == "self_closing":
            if kind == "self_closing" and name not in VOID_TAGS:
                return f"Line {line}: <{name}/> needs a matching </{name}>"

            if top is None:
                if root_seen:
                    return f"Line {line}: Unexpected <{name}> after the root element closed"

                if doctype_line is None:
                    return f"Line {line}: Missing <!DOCTYPE html> before <{name}>"

                if name != "html":
                    return f"Line {line}: Expected <html>, found <{name}>"

                root_seen = True

            elif top.name == "html":
                if expected_root_child >= 2:
                    return (
                        f"Line {line}: <html> may only contain one <head> "
                        f"and one <body>, found <{name}>"
                    )

                expected_name = ROOT_ORDER[expected_root_child]

                if name != expected_name:
                    return f"Line {line}: Expected <{expected_name}>, found <{name}>"

            elif name == "html" or name == "head" or name == "body":
                return f"Line {line}: <{name}> is not allowed here"

            if name not in VOID_TAGS:
                stack.push(name, line)

            continue

        # this part handles closing tags.
        if name in VOID_TAGS:
            return f"Line {line}: <{name}> is a void element and has no closing tag"

        if top is None:
            return f"Line {line}: Unexpected </{name}> with no matching open tag"

        if top.name != name:
            return f"Line {line}: Expected </{top.name}>, found </{name}>"

        if name == "html" and expected_root_child < 2:
            expected_name = ROOT_ORDER[expected_root_child]
            return f"Line {line}: <html> is missing <{expected_name}>"

        stack.pop()

        if name in ROOT_ORDER:
            parent = stack.peek()

            if parent is not None and parent.name == "html":
                expected_root_child += 1

    if tokenizer_error is not None:
        return tokenizer_error

    if not stack.is_empty():
        top = stack.peek()
        return f"Line {top.line}: Unclosed <{top.name}>"

    if doctype_line is None:
        return "Line 1: Missing <!DOCTYPE html>"

    if not root_seen:
        return f"Line {doctype_line}: Missing <html> root"

    return None

def check_html(text):
    tokens, error = tokenize(text)
    return validate(tokens, error)

def main():
    if len(sys.argv) != 2:
        print("Usage: python validator.py <file.html>")
        return 2

    file_text = read_file(sys.argv[1])

    if file_text is None:
        return 2

    error = check_html(file_text)

    if error is None:
        print(OK_MESSAGE)
        return 0

    print(error)
    return 1

if __name__ == "__main__":
    sys.exit(main())
