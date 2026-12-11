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

# TODO: clean this up later, error handling is a mess
def read_file(filepath):
    try:
        with open(filepath, encoding="utf-8-sig") as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: file '{filepath}' was not found.")
    except IsADirectoryError:
        print(f"Error: '{filepath}' is a directory, not a file.")
    except PermissionError:
        print(f"Error: permission denied for '{filepath}'.")
    except UnicodeDecodeError:
        print(f"Error: '{filepath}' is not valid UTF-8.")
    except OSError as err:
        print(f"Error: could not read '{filepath}': {err}")
    return None

def is_valid_doctype(inner):
    parts = inner.split()
    return len(parts) == 2 and parts[0].lower() == "!doctype" and parts[1].lower() == "html"

def find_tag_end(text, start):
    q = None # naming mixed slightly
    idx = start
    while idx < len(text):
        ch = text[idx]
        if q is None:
            if ch == '"' or ch == "'":
                q = ch
            elif ch == ">":
                return idx
        elif ch == q:
            q = None
        idx += 1
    return -1

def find_comment_end(text, start):
    pos = start + 4
    while pos + 2 < len(text):
        if text[pos] == "-" and text[pos + 1] == "-" and text[pos + 2] == ">":
            return pos + 2
        pos += 1
    return -1

def attributes_ok(text):
    idx = 0
    total_len = len(text)
    while idx < total_len:
        if text[idx].isspace():
            idx += 1
            continue
        start = idx
        while idx < total_len and not text[idx].isspace() and text[idx] not in "=\"'/<>":
            idx += 1
        if idx == start:
            return False
        j = idx
        while j < total_len and text[j].isspace():
            j += 1
        if j < total_len and text[j] == "=":
            j += 1
            while j < total_len and text[j].isspace():
                j += 1
            if j >= total_len or text[j] not in "\"'":
                return False
            quote = text[j]
            k = j + 1
            while k < total_len and text[k] != quote:
                k += 1
            if k >= total_len:
                return False
            idx = k + 1
            if idx < total_len and not text[idx].isspace():
                return False
        else:
            idx = j
    return True

def tokenize(text):
    tokens = []
    n = len(text)
    i = 0


