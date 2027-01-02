#!/usr/bin/env python3
"""Quick first pass for risky code in PHP, Python and JavaScript/TypeScript files and HTML templates.

Flags patterns that often lead to security holes and says what, where, why and how to fix.
This is a first pass, not a full scanner: it misses some problems and can flag safe code. For
a deeper scan, run semgrep if it is installed. Lines containing forge:allow are not checked,
nor are Blade comments ({{-- ... --}}). Skips node_modules, vendor, build and cache folders
and symlinks. Big or binary files are listed as skipped. Files or folders that cannot be read
are listed too, and make the scan INCOMPLETE: exit 2, never a pass.

Usage: python3 codecheck.py PATH [--json] [--fail-on critical|high|medium|low], for example
    python3 codecheck.py . --fail-on medium     (also fail on medium findings)
Exit codes: 0 nothing at or above --fail-on (default: high); 1 at least one finding at or
above it; 2 the path does not exist, is a file this script cannot check, or something under
it could not be read (an incomplete scan).
"""

import argparse
import re
import sys

import _walk
from _phpfixed import fixed_only
from _pyfixed import fixed_query
from _report import counted, grouped, places
from _walk import SEVERITIES

SKIP_DIRS = {".git", "node_modules", "vendor", "venv", ".venv", "__pycache__", "dist", "build",
             ".next", ".nuxt", "out", "coverage", "storage/framework", ".cache", ".idea", ".vscode",
             "forge-work"}
FOOTER = "This is a first pass, not a full scanner. For a deeper scan, run semgrep if it is installed."

# Building blocks and plain-language reasons that the rules below share.
STRING = r"(?:\"[^\"]*\"|'[^']*')"  # a "double" or 'single' quoted string
NOT_METHOD = r"(?<![\w.$])"  # a plain call like eval, not obj.eval
NOT_METHOD_PHP = r"(?<![\w$>:])"  # a plain call like exec, not $db->exec or Foo::exec
PHP_INPUT = r"(?:\$_(?:GET|POST|REQUEST|COOKIE)\b|\$request->(?:input|get|query|post|cookie)\s*\()"
PHP_GLUED = (r"(?:\.=?\s*|\{)" + PHP_INPUT + r"|\$_(?:GET|POST|REQUEST|COOKIE)\[\w+\]"  # "..." . $_GET['id'], "$_GET[id]"
             r"|\bv?sprintf\s*\([^;]{0,300}?" + PHP_INPUT)  # or sprintf("... %s", $_GET['id'])
PHP_SQL = (r"(?i:\bselect\s.{1,200}?\sfrom\s|\binsert\s+into\s|\bupdate\s+\S+\s+set\s|\bdelete\s+from\s)"
           r"|(?:mysqli?_query|pg_query|(?<!request)->query|->exec)\s*\(")  # SQL, or a query call
PHP_SHELL = NOT_METHOD_PHP + r"(?:exec|system|passthru|shell_exec|popen|proc_open)\s*\(|`[^`]*" + PHP_INPUT  # or `...`
PHP_ECHO = r"(?:(?<![$'\">])\b(?:echo|print)\b|<\?=)[^;]{0,300}?" + PHP_INPUT  # echo ... $_GET[..]
PHP_RAW_VAR = (r"(?:DB::raw|\b(?:select|from|where|orWhere|having|orHaving|orderBy|groupBy)Raw)"
               r"\s*\(\s*(?:\$|\"[^\"]*\$|" + STRING + r"\s*\.\s*\$)")  # 1st argument holds a $var
PHP_ESCAPED = r"htmlspecialchars|htmlentities|strip_tags|intval|\(int\)|\be\("  # escaped output
PASSWORD = r"(?i)passw(?:or)?d|(?<![a-z])pass(?![a-z])"  # password, passwd, $pass; not bypass
PY_SQL_CALL = (r"\.(?:execute(?:many|script)?|raw|extra)\s*\(\s*(?:\w+\s*=\s*)?\[?\s*(?:" + STRING +
               r"\s*)*(?:(?i:r?fr?)[\"']|(?:" + STRING + r"|[\w.]+)\s*(?:[%+]|\.format\s*\())")
# The 1st argument: maybe literals glued together, then an f"", or % + .format. Also SQL in an
# f-string, or in a literal with % + or .format after it, anywhere (sql = f"SELECT ..." then
# .raw(sql)). SQL in capitals or lower case only: "Select a seat from" is a sentence.
SQL_START = (r"\s*(?:(?:SELECT|select)\s[^;]{0,300}?\s(?:FROM|from)|(?:INSERT|insert)\s+(?:INTO|into)"
             r"|(?:UPDATE|update)\s+\w+\s+(?:SET|set)|(?:DELETE|delete)\s+(?:FROM|from))\s")
PY_SQL = (PY_SQL_CALL + r"|(?<!\w)(?i:r?fr?)(?:\"{3}|'{3}|\"|')" + SQL_START + r"|(?<![\w\"'])(?P<q>[\"'])"
          + SQL_START + r"(?:(?!(?P=q)).)*(?P=q)\s*(?:%\s*[\w(]|\+\s*[A-Za-z_]|\.format\s*\()")
CSRF_OFF = r"(?:@|[(\[,]\s*)csrf_exempt\b|\bcsrf_exempt\s*\("  # @decorator, list, call, wrapper
JS_BUILT = r"(?:`[^`]*\$\{|" + STRING + r"\s*\+|[\w.$]+\s*\+)"  # `...${x}...`, "..." + x, cmd + x
JS_EXEC = r"(?:(?<![\w.$])exec|\b(?:child_process|childProcess|cp|shell)\.exec|\bexecSync)\s*\(\s*"
JS_SQL = (r"\b(?:query|execute|raw|queryRawUnsafe|executeRawUnsafe)\s*\(\s*"  # a query call whose
          r"(?=[`\"']\s*(?i:select|insert|update|delete)\b)")  # 1st argument starts with SQL
# Text written out in the code holds no input: = "<p>Nothing yet</p>" (a `template` only without ${...}).
JS_FIXED = r"(?:\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`(?:[^`\\$]|\\.|\$(?!\{))*`)"
JS_SET_HTML = r"\.(?:inner|outer)HTML\s*\+?=(?!=)(?!\s*" + JS_FIXED + r"\s*;?\s*(?://.*)?$)"
# JSON inside a <script> tag with < written as \u003c cannot end the tag: the safe way to add JSON-LD.
JS_ESCAPED_HTML = r"(?i:sanitize)|JSON\.stringify\(.*\.replace\(\s*/<"
JS_TLS_OFF = (r"\brejectUnauthorized[\"']?\s*[:=]\s*false\b"  # in options, or for the whole app:
              r"|NODE_TLS_REJECT_UNAUTHORIZED[\"'\]]*\s*=\s*[\"']?0")
JS_CORS = (r"(?i)access-control-allow-origin[\"']?\s*[,:]\s*[\"']?\*|\borigin\s*:\s*[\"']\*[\"']"
           r"|\bcors\(\s*\)")  # cors() with no options also lets every origin in
RCE = "if outside input reaches it, an attacker can run their own code"
SHELL = "if any part comes from outside, an attacker can add commands and take over the server"
SQLI = "anyone who controls a value can rewrite the query and read, change or delete your data"
XSS = "input in it can add scripts to the page that steal visitors' logins (cross-site scripting)"
MITM = "anyone on the network path (public Wi-Fi, a hacked router) can read or change the traffic"
FORGED = "other sites can make a logged-in visitor's browser send this request"
NAMES = "; a column or table name cannot be passed that way: take it from a fixed list in your code"
PUBLIC = "NEXT_PUBLIC_ values are built into the JavaScript that every visitor downloads"


def rule(rule_id, severity, pattern, title, why, fix, also=None, unless=None, multiline=False,
         file_has=None):
    """A check: `pattern` matches, `also` (if given) matches too, `unless` (if given) does not,
    and `file_has` (if given) is somewhere in the file."""
    return {"info": {"rule": rule_id, "severity": severity, "title": title, "why": why, "fix": fix},
            "pattern": re.compile(pattern), "also": re.compile(also) if also else None,
            "unless": re.compile(unless) if unless else None, "multiline": multiline,
            "file_has": re.compile(file_has) if file_has else None}


PHP_RULES = [
    rule("php-eval", "critical", NOT_METHOD_PHP + r"eval\s*\(", "Text run as PHP code (eval)", RCE,
         "call the code directly; if your team did not write this line, look for a break-in"),
    rule("php-unserialize", "critical", r"\bunserialize\s*\(", "Visitor data read with unserialize",
         RCE, "use json_decode() for anything that comes from a visitor", also=PHP_INPUT),
    rule("php-sql", "critical", PHP_SQL, "Database query built from visitor input", SQLI,
         "use prepared statements with ? placeholders (PDO, mysqli, Laravel)" + NAMES, also=PHP_GLUED),
    rule("php-shell", "critical", PHP_SHELL, "Shell command built from visitor input", SHELL,
         "use escapeshellarg() on each input", also=r"(?<!escapeshellarg\()" + PHP_INPUT),
    rule("php-echo-input", "high", PHP_ECHO, "Visitor input printed into the page unescaped", XSS,
         "escape it with htmlspecialchars(), or use {{ }} in Blade", unless=PHP_ESCAPED),
    rule("php-blade-raw", "medium", r"\{!!", "HTML printed without escaping ({!! !!})", XSS,
         "use {{ }}, which escapes; keep {!! !!} only for HTML you built yourself; for a plain-text"
         " email, use a Markdown mailable"),
    rule("php-raw-sql", "high", PHP_RAW_VAR, "Raw database query with a PHP variable inside", SQLI,
         "pass values as bindings, such as whereRaw('price > ?', [$price])" + NAMES),
    rule("php-weak-hash", "medium", r"(?i)\b(?:md5|sha1)\s*\(", "Password hashed with md5 or sha1",
         "these hashes are quick to crack", "use password_hash() instead", also=PASSWORD),
]
PY_RULES = [
    rule("py-eval", "high", NOT_METHOD + r"(?:eval|exec)\s*\(", "Text run as Python code", RCE,
         "remove it; read data with json.loads or ast.literal_eval instead"),
    rule("py-pickle", "high", r"\bc?[pP]ickle\.loads?\s*\(", "Data loading that can run code", RCE,
         "use json for data from outside; unpickle only files you made yourself"),
    rule("py-yaml-load", "medium", r"\byaml\.(?:unsafe_)?load(?:_all)?\s*\(", "Unsafe YAML loading",
         RCE, "use yaml.safe_load() or Loader=yaml.SafeLoader", unless="SafeLoader"),
    rule("py-shell-true", "high", r"\bshell\s*=\s*True\b", "Command run through the shell", SHELL,
         "drop the shell option and pass a list, such as subprocess.run(['convert', path])"),
    rule("py-os-system", "medium", r"\bos\.system\s*\(", "Shell command run with os.system", SHELL,
         "use subprocess.run() with a list of arguments"),
    rule("py-sql", "critical", PY_SQL, "Database query built with string formatting", SQLI,
         "pass values separately: cursor.execute('... WHERE id = %s', [user_id])" + NAMES,
         multiline=True),
    rule("py-verify-false", "high", r"\bverify\s*=\s*False\b", "Certificate check turned off", MITM,
         "remove that option; for your own certificate authority pass verify='/path/to/ca.pem'"),
    rule("py-debug", "medium", r"^\s*DEBUG\s*=\s*True\b", "Debug mode on",
         "error pages show your settings and code to anyone",
         "read it from the environment and keep it off in production"),
    rule("py-flask-debug", "medium", r"(?:\.run\s*\([\s\S]{0,200}?\bdebug|\bapp\.debug)\s*=\s*True\b", "Debug mode on",
         "the Flask debugger shows your code and lets a visitor run their own on the server",
         "read it from the environment and keep it off by default", file_has=r"\bflask\b", multiline=True),
    rule("py-allowed-hosts", "medium", r"\bALLOWED_HOSTS\s*\+?=.{0,200}?[\"']\*[\"']",
         "Any host name accepted", "attackers can make password-reset emails link to their site",
         "list your own domain names, such as ['example.com']"),
    rule("py-mark-safe", "medium", r"\bmark_safe\s*\(", "HTML escaping turned off (mark_safe)", XSS,
         "use format_html(), which escapes each value, or escape() the input first"),
    rule("py-csrf-exempt", "medium", CSRF_OFF, "Forged-request protection turned off", FORGED,
         "remove the exemption; for a webhook, check its signature instead", unless=r"\bimport\b"),
    rule("py-naive-now", "low", r"\bdatetime\.(?:now|utcnow)\(\s*\)", "Time without a time zone",
         "Django compares times with a time zone (USE_TZ), so lists and checks shift by hours",
         "use django.utils.timezone.now()", file_has=r"\bdjango\b"),  # only in Django code
]
JS_RULES = [
    rule("js-eval", "high", NOT_METHOD + r"eval\s*\(|\bnew\s+Function\s*\(",
         "Text run as JavaScript code", RCE, "use JSON.parse() for data and functions for logic"),
    rule("js-raw-html", "medium", r"dangerouslySetInnerHTML|\bv-html\s*=|\{@html|" + JS_SET_HTML,
         "Raw HTML put into the page", XSS,
         "use textContent for plain text; where it must be HTML, escape each value or use DOMPurify.sanitize()",
         unless=JS_ESCAPED_HTML),
    rule("js-shell", "high", JS_EXEC + JS_BUILT, "Shell command built from a string", SHELL,
         "use execFile() or spawn() with a list of arguments, not exec", multiline=True),
    rule("js-sql", "critical", JS_SQL + JS_BUILT, "Database query built by pasting in values", SQLI,
         "use placeholders, such as db.query('... WHERE id = $1', [id])" + NAMES,
         multiline=True),
    rule("js-tls-off", "high", JS_TLS_OFF, "Certificate check turned off", MITM,
         "remove it; to trust your own certificates use the ca option or NODE_EXTRA_CA_CERTS"),
    rule("js-cors-any", "medium", JS_CORS, "Any website may call this API",
         "other sites can use it from your visitors' browsers", "list the sites that may call it"),
    rule("js-next-public", "high", r"\bNEXT_PUBLIC_\w*(?:SECRET|PRIVATE|PASSWORD|TOKEN)",
         "Secret sent to every browser", PUBLIC, "drop the prefix and use it in server code only"),
]
FIXED_SQL = {"rule": "php-raw-sql-fixed", "severity": "low", "title": "Raw database query put together from fixed parts",
             "why": "safe as long as those parts stay fixed: a value from outside in that place can rewrite the query",
             "fix": "check that each column or table name comes from a fixed list, and pass values with ?"}
TEMPLATE_RULES = [  # Django, Jinja and Twig pages: Blade files are PHP
    rule("template-raw", "medium", r"\{\{[^{}]*\|\s*(?:safe|raw)\b|\{%-?\s*autoescape\s+(?:false|off)\b",
         "Template prints text without escaping", XSS,
         "drop |safe, |raw or autoescape off; keep it only for HTML your own code built"),
]
RULES = {"php": PHP_RULES, "python": PY_RULES, "js": JS_RULES, "template": TEMPLATE_RULES}
BLADE_COMMENT = re.compile(r"\{\{--.*?--\}\}", re.S)  # {{-- never shown --}}


def fires(rule, lines, index):
    """When the rule matches line `index`: the index of the last line the match reaches, else
    None. Multiline rules read on while (, ` or a triple-quoted string is open."""
    line = text = lines[index]
    is_open = line.count("(") > line.count(")") or line.count("`") % 2
    if rule["multiline"] and (is_open or line.count('"' * 3) % 2 or line.count("'" * 3) % 2):
        text = "\n".join(lines[index:index + 20])  # read on for at most 20 lines
    match = rule["pattern"].search(text)
    if not match or match.start() >= len(line):  # a match that starts on a later line is not ours
        return None
    if (rule["also"] and not rule["also"].search(text)) or (rule["unless"] and rule["unless"].search(text)):
        return None
    return index + text.count("\n", 0, match.end())


def scan_text(text, language, where):
    """Check the text of one file. `where` is the path shown in the report. No file access."""
    if language == "php":  # blank out Blade comments, keep their line breaks for the line numbers
        end = text.rfind("--}}") + 4  # only up to the last end mark, so odd input stays fast
        text = BLADE_COMMENT.sub(lambda c: re.sub(r"[^\r\n]", "", c.group(0)), text[:end]) + text[end:]
    rules = [rule for rule in RULES[language] if not rule["file_has"] or rule["file_has"].search(text)]
    lines, findings, reached = re.split(r"\r\n?|\n", text), [], {}
    for index, line in enumerate(lines):
        for rule in rules:  # reached: a match over several lines is reported once, where it starts
            last = None if "forge:allow" in line else fires(rule, lines, index)
            if last is not None and reached.get(rule["info"]["rule"], -1) < index:
                reached[rule["info"]["rule"]] = last
                place = {"where": "%s:%d" % (where, index + 1), "file": where, "line": index + 1}
                if rule["info"]["rule"] == "py-sql" and fixed_query(text, index + 1):
                    continue
                lower = rule["info"]["rule"] == "php-raw-sql" and fixed_only(lines, index)
                findings.append(dict(FIXED_SQL if lower else rule["info"], **place))
    return findings


def scan_path(path):
    """Return (findings, stats) for a file or folder. stats: files_checked, files_skipped
    (binary or over 1 MB) and unreadable, each a list of (path, reason). Raises ValueError."""
    return _walk.scan_path(path, scan_text, SKIP_DIRS, open, templates=True)  # open as this script sees it


def format_human(findings, summary):
    """One block per problem with every place it is in, then a one-line summary and the footer."""
    lines = []
    for finding, items in grouped(findings):
        label = finding["severity"].upper()
        pad = " " * (len(label) + 2)
        lines += [label + "  " + finding["title"] + counted(items),
                  pad + "where: " + places(item["where"] for item in items),
                  pad + "why:   " + finding["why"], pad + "fix:   " + finding["fix"], ""]
    lines += _walk.result_lines(summary)
    return "\n".join(lines + [FOOTER])


def main(argv=None):
    """Check the path from the command line, print the report and return the exit code."""
    getattr(sys.stdout, "reconfigure", lambda **_: None)(errors="backslashreplace")  # cp1252 pipes: escapes, no crash
    parser = argparse.ArgumentParser(description="Quick first-pass check for risky code.")
    parser.add_argument("path", help="file or folder to check")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--fail-on", choices=SEVERITIES, default="high",
                        help="exit 1 when a finding is this bad or worse (default: high)")
    args = parser.parse_args(argv)
    return _walk.run(scan_path, args, FOOTER, format_human)

if __name__ == "__main__":
    sys.exit(main())
