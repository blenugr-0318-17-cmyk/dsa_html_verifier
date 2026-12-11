import os
import subprocess
import sys
import tempfile

from validator import check_html


# find validator.py in the same folder as this test file.
FOLDER = os.path.dirname(os.path.abspath(__file__))
VALIDATOR_FILE = os.path.join(FOLDER, "validator.py")

VALID_MESSAGE = "Valid HTML under the assignment rules"
VALID_RESULT = None

passed = 0
failed = 0


def report_result(name, passed_test, expected, actual):
    global passed, failed

    if passed_test:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name}")
        print(f"     expected: {expected}")
        print(f"     got:      {actual}")


def test_html(name, html, expected):
    actual = check_html(html)
    report_result(name, actual == expected, expected, actual)


DOCTYPE = "<!DOCTYPE html>\n"


def make_document(head="<head></head>", body="<body></body>", before=DOCTYPE):
    return f"{before}<html>\n{head}\n{body}\n</html>\n"


# valid html
test_html("minimal valid", make_document(), VALID_RESULT)

test_html(
    "full valid",
    DOCTYPE
    + '<html>\n<head><meta charset="utf-8"><title>Hi</title>'
    '<link rel="x" href="y"></head>\n<body>\nHello <b>world</b>\n<br/>\n'
    "<img src='a.png' alt=\"x\" />\n<input disabled>\n<hr>\n</body>\n</html>\n",
    VALID_RESULT,
)

test_html(
    "uppercase / mixed case",
    "<!doctype HTML>\n<HTML><HEAD></HEAD><BODY><P>x</p></BODY></HTML>",
    VALID_RESULT,
)
test_html(
    "comments around root and children",
    "<!-- a -->\n"
    + DOCTYPE
    + "<!-- b -->\n<html>\n<!-- c -->\n<head></head>\n<!-- d -->\n"
    "<body></body>\n<!-- e -->\n</html>\n<!-- f -->\n",
    VALID_RESULT,
)
test_html("> inside quotes", make_document(body='<body><p title="3 > 2">x</p></body>'), VALID_RESULT)
test_html("< inside quotes", make_document(body='<body><p title="a<b">x</p></body>'), VALID_RESULT)
test_html(
    "single-quoted value with double quote inside",
    make_document(body="<body><p title='say \"hi\"'>x</p></body>"),
    VALID_RESULT,
)
test_html("&lt; in text", make_document(body="<body>2 &lt; 3 &amp; 4</body>"), VALID_RESULT)
test_html(
    "multiline tag",
    make_document(body='<body><p title="a"\n  id="b">x</p></body>'),
    VALID_RESULT,
)
test_html("text directly in body", make_document(body="<body>hello</body>"), VALID_RESULT)
test_html("custom-style tag name", make_document(body="<body><my-tag>x</my-tag></body>"), VALID_RESULT)
test_html("closing tag with trailing space", make_document(body="<body><p>x</p ></body>"), VALID_RESULT)
test_html(
    "doctype with extra spaces",
    "<!DOCTYPE   html  >\n<html><head></head><body></body></html>",
    VALID_RESULT,
)
test_html(
    "windows newlines",
    "<!DOCTYPE html>\r\n<html>\r\n<head></head>\r\n<body></body>\r\n</html>\r\n",
    VALID_RESULT,
)
test_html(
    "nested elements",
    make_document(body="<body><div><ul><li>a</li><li>b</li></ul></div></body>"),
    VALID_RESULT,
)


# stack behavior and tag order
test_html(
    "multiline comment keeps line count",
    DOCTYPE + "<html>\n<head></head>\n<!-- x\ny\nz -->\n<body><p></body>\n</html>",
    "Line 7: Expected </p>, found </body>",
)
test_html(
    "expected </em> found </p>",
    DOCTYPE + "<html>\n<head></head>\n<body>\n<p>\n<em>hi</p>\n</body></html>",
    "Line 6: Expected </em>, found </p>",
)
test_html(
    "</div> expected at </body>",
    DOCTYPE + "<html>\n<head></head>\n<body>\n<div>\n<p>a</p>\n</body></html>",
    "Line 7: Expected </div>, found </body>",
)
test_html(
    "unclosed tag at EOF reports opening line",
    DOCTYPE + "<html>\n<head></head>\n<body>\n<div>\n",
    "Line 5: Unclosed <div>",
)
test_html(
    "unclosed html at EOF",
    DOCTYPE + "<html><head></head><body></body>\n",
    "Line 2: Unclosed <html>",
)
test_html("stray close", DOCTYPE + "<html></p>", "Line 2: Expected </html>, found </p>")
test_html("close with empty stack", "</p>", "Line 1: Unexpected </p> with no matching open tag")
test_html(
    "close void",
    make_document(body="<body><br></br></body>"),
    "Line 4: <br> is a void element and has no closing tag",
)
test_html(
    "self-closing non-void",
    make_document(body="<body><div/></body>"),
    "Line 4: <div/> needs a matching </div>",
)


# document structure
test_html(
    "missing doctype",
    "<html><head></head><body></body></html>",
    "Line 1: Missing <!DOCTYPE html> before <html>",
)
test_html("empty file", "", "Line 1: Missing <!DOCTYPE html>")
test_html("only a comment", "<!-- hi -->", "Line 1: Missing <!DOCTYPE html>")
test_html("only doctype", DOCTYPE, "Line 1: Missing <html> root")
test_html("bad doctype", "<!DOCTYPE xhtml>\n<html></html>", "Line 1: Invalid doctype")
test_html("doctype with no type", "<!DOCTYPE>\n<html></html>", "Line 1: Invalid doctype")
test_html("duplicate doctype", DOCTYPE + DOCTYPE + "<html></html>", "Line 2: Duplicate doctype")
test_html(
    "doctype after html",
    "<!DOCTYPE html>\n<html>\n<!DOCTYPE html>",
    "Line 3: Duplicate doctype",
)
test_html("text before doctype", "hello\n" + DOCTYPE, "Line 1: Text outside the <html> root")
test_html("text after root", make_document() + "oops", "Line 6: Text outside the <html> root")
test_html(
    "second root",
    make_document() + "<html></html>",
    "Line 6: Unexpected <html> after the root element closed",
)
test_html("element before html", DOCTYPE + "<p>x</p>", "Line 2: Expected <html>, found <p>")
test_html("void at html level", DOCTYPE + "<html><br></html>", "Line 2: Expected <head>, found <br>")
test_html(
    "body before head",
    DOCTYPE + "<html>\n<body></body>\n<head></head>\n</html>",
    "Line 3: Expected <head>, found <body>",
)
test_html(
    "missing body",
    DOCTYPE + "<html>\n<head></head>\n</html>",
    "Line 4: <html> is missing <body>",
)
test_html("missing head and body", DOCTYPE + "<html></html>", "Line 2: <html> is missing <head>")
test_html(
    "third child",
    DOCTYPE + "<html><head></head><body></body><div></div></html>",
    "Line 2: <html> may only contain one <head> and one <body>, found <div>",
)
test_html(
    "duplicate head",
    DOCTYPE + "<html><head></head><head></head></html>",
    "Line 2: Expected <body>, found <head>",
)
test_html(
    "nested body",
    make_document(body="<body><body></body></body>"),
    "Line 4: <body> is not allowed here",
)
test_html(
    "html inside body",
    make_document(body="<body><html></html></body>"),
    "Line 4: <html> is not allowed here",
)
test_html(
    "head inside body",
    make_document(body="<body><head></head></body>"),
    "Line 4: <head> is not allowed here",
)
test_html(
    "text directly in html",
    DOCTYPE + "<html>\nhello\n<head></head><body></body></html>",
    "Line 3: Text is not allowed directly inside <html>",
)
test_html(
    "text directly in head",
    DOCTYPE + "<html>\n<head>\nhi\n</head><body></body></html>",
    "Line 4: Text is not allowed directly inside <head>",
)
test_html(
    "text between body and </html>",
    DOCTYPE + "<html><head></head><body></body>\nhi\n</html>",
    "Line 3: Text is not allowed directly inside <html>",
)
test_html("self-closing <html/>", DOCTYPE + "<html/>", "Line 2: <html/> needs a matching </html>")


# broken or unfinished markup
test_html("unfinished tag", make_document(body='<body><p title="x>'), "Line 4: Unfinished tag")
test_html(
    "unclosed quote swallows rest",
    make_document(body="<body><p a='1></p></body>"),
    "Line 4: Unfinished tag",
)
test_html("lone < at EOF", make_document() + "<", "Line 6: Unfinished tag")
test_html("</ at EOF", make_document() + "</", "Line 6: Unfinished tag")
test_html(
    "unfinished comment",
    make_document(body="<body><!-- oops</body>"),
    "Line 4: Unfinished comment",
)
test_html("unfinished doctype", "<!DOCTYPE html", "Line 1: Unfinished doctype")
test_html("raw < in text", make_document(body="<body>2 < 3</body>"), "Line 4: Bad tag")
test_html("< then space", make_document(body="<body>< p></body>"), "Line 4: Bad tag")
test_html("empty tag <>", make_document(body="<body><></body>"), "Line 4: Bad tag")
test_html("</ then space", make_document(body="<body></ p></body>"), "Line 4: Bad tag")
test_html(
    "closing tag with attributes",
    make_document(body="<body><p></p x></body>"),
    "Line 4: Bad closing tag </p>",
)
test_html(
    "unquoted attribute value",
    make_document(body="<body><p id=x></p></body>"),
    "Line 4: Bad attribute in <p>",
)
test_html(
    "attributes glued together",
    make_document(body='<body><p a="1"b="2"></p></body>'),
    "Line 4: Bad attribute in <p>",
)
test_html(
    "slash in the middle of a tag",
    make_document(body="<body><br / ></body>"),
    "Line 4: Bad attribute in <br>",
)
test_html(
    "structural error beats later lexical error",
    DOCTYPE + "<html><body></body>\n<",
    "Line 2: Expected <head>, found <body>",
)
test_html(
    "lexical error line after multiline comment",
    DOCTYPE + "<html>\n<!--\n\n-->\n<",
    "Line 6: Unfinished tag",
)


# command-line tests
def run_validator(*args):
    result = subprocess.run(
        [sys.executable, VALIDATOR_FILE, *args],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout.strip()


with tempfile.TemporaryDirectory() as temp_folder:
    good_file = os.path.join(temp_folder, "good.html")
    with open(good_file, "w", encoding="utf-8") as file:
        file.write(make_document(body="<body>café ☃</body>"))

    bad_file = os.path.join(temp_folder, "bad.html")
    with open(bad_file, "w", encoding="utf-8") as file:
        file.write(
            DOCTYPE
            + "<html>\n<head></head>\n<body>\n<p>\n<em>hi</p>\n</body></html>"
        )

    non_utf8_file = os.path.join(temp_folder, "notutf.html")
    with open(non_utf8_file, "wb") as file:
        file.write(b"<p>\xff\xfe</p>")

    code, output = run_validator(good_file)
    report_result(
        "CLI valid file (UTF-8 text)",
        (code, output) == (0, VALID_MESSAGE),
        (0, VALID_MESSAGE),
        (code, output),
    )

    code, output = run_validator(bad_file)
    report_result(
        "CLI invalid file",
        (code, output) == (1, "Line 6: Expected </em>, found </p>"),
        "Line 6: Expected </em>, found </p>",
        output,
    )

    code, output = run_validator(os.path.join(temp_folder, "nope.html"))
    report_result(
        "CLI missing file",
        code == 2 and output.startswith("Error:") and "not found" in output,
        "Error: ... not found",
        output,
    )

    code, output = run_validator(non_utf8_file)
    report_result(
        "CLI non-UTF-8 file",
        code == 2 and "not valid UTF-8" in output,
        "Error: ... not valid UTF-8",
        output,
    )

    code, output = run_validator(temp_folder)
    report_result(
        "CLI directory",
        code == 2 and output.startswith("Error:"),
        "Error: ...",
        output,
    )

    code, output = run_validator()
    report_result(
        "CLI no arguments",
        code == 2 and output.startswith("Usage:"),
        "Usage: ...",
        output,
    )


print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
