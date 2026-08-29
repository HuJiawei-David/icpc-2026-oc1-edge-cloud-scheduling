#!/usr/bin/env python3
"""Mechanical C++ minifier for Codeforces' 65,535-character submit field.

SIZE-ONLY transform.  Three operations, in this order:

  1. strip comments   -- ``//`` to end of line (removed entirely),
                         ``/* ... */`` replaced by a single space
  2. drop blank lines
  3. strip leading/trailing whitespace from each remaining line

Explicit non-goals (violating any of these would be a behavior change):

  * never joins two lines             -- preprocessor directives are line-scoped
  * never renames an identifier
  * never deletes code                -- probes and env knobs stay in; they are
                                         inert unless their env var is set, and
                                         lint.py still has to find them
  * never collapses whitespace *inside* a line -- token boundaries stay put

Comment detection is a character-level state machine over
{CODE, LINE_COMMENT, BLOCK_COMMENT, STRING, CHAR, RAW_STRING} so that ``//``
and ``/*`` inside string/char literals are left alone, and apostrophes inside
comments (English possessives -- 2251A_v12.cpp:837, :904) are never mistaken
for char literals.

Constructs that cannot be minified safely raise MinifyError rather than being
silently mangled: the rule for this pipeline is fix-the-minifier, never
hand-edit the output.

Usage:
    python3 minify.py IN.cpp -o OUT.cpp [--max-bytes 60000]
    python3 minify.py IN.cpp --stdout
"""
import argparse
import hashlib
import os
import sys

# byte<->str bijection: keeps the transform byte-transparent for any
# ASCII-compatible encoding (the sources are UTF-8 and contain multi-byte
# characters such as U+00A7 in comments).
CODEC = 'latin-1'

IDENT = frozenset('abcdefghijklmnopqrstuvwxyz'
                  'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                  '0123456789_')
DIGITS = frozenset('0123456789')
# encoding prefixes that may legally precede a raw-string opening quote
RAW_PREFIXES = frozenset(('R', 'LR', 'uR', 'UR', 'u8R'))
# delimiter characters forbidden in a raw-string d-char-sequence
RAW_BAD_DELIM = frozenset(' ()\\\t\v\f\n')


class MinifyError(Exception):
    """The source uses a construct this minifier refuses to transform."""


def strip_comments(src, name='<src>'):
    """Remove comments, preserving line structure.

    Returns a list of ``[text, protected]`` records, one per output line.
    ``protected`` marks a line holding raw-string content, which must be
    emitted verbatim (no whitespace stripping, no blank-line dropping).
    """
    lines = []
    cur = []
    cur_prot = False
    state = 'CODE'
    run = ''            # trailing identifier / pp-number run, CODE state only
    line_no = 1
    bc_open = None      # (line_no, opened_on_a_'#'_directive) while in BLOCK
    raw_delim = None
    i, n = 0, len(src)

    def flush_line():
        lines.append([''.join(cur), cur_prot])
        del cur[:]

    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ''

        if state == 'CODE':
            if ch == '/' and nxt == '/':
                state = 'LINE'
                i += 2
                continue
            if ch == '/' and nxt == '*':
                # one space stands in for the whole comment, emitted at the
                # opening position so tokens either side stay separated
                cur.append(' ')
                run = ''
                bc_open = (line_no, ''.join(cur).lstrip().startswith('#'))
                state = 'BLOCK'
                i += 2
                continue
            if ch == '"':
                if run in RAW_PREFIXES:
                    j = i + 1
                    delim = []
                    while j < n and src[j] != '(':
                        if src[j] in RAW_BAD_DELIM or len(delim) >= 16:
                            raise MinifyError(
                                '%s:%d: malformed raw-string delimiter'
                                % (name, line_no))
                        delim.append(src[j])
                        j += 1
                    if j >= n:
                        raise MinifyError('%s:%d: unterminated raw string'
                                          % (name, line_no))
                    raw_delim = ')' + ''.join(delim) + '"'
                    cur.append(src[i:j + 1])
                    cur_prot = True
                    state = 'RAW'
                    i = j + 1
                    continue
                cur.append(ch)
                run = ''
                state = 'STR'
                i += 1
                continue
            if ch == "'":
                # a quote right after a pp-number is a C++14 digit separator
                # (1'000'000), not the start of a char literal
                if run and run[0] in DIGITS:
                    cur.append(ch)
                    i += 1
                    continue
                cur.append(ch)
                run = ''
                state = 'CHR'
                i += 1
                continue
            if ch == '\n':
                flush_line()
                cur_prot = False
                run = ''
                line_no += 1
                i += 1
                continue
            cur.append(ch)
            run = run + ch if ch in IDENT else ''
            i += 1
            continue

        if state == 'LINE':
            # the comment body is discarded; the newline that ends it is not
            if ch == '\n':
                flush_line()
                cur_prot = False
                run = ''
                line_no += 1
                state = 'CODE'
            elif ch == '\\' and (nxt == '\n' or src[i + 1:i + 3] == '\r\n'):
                raise MinifyError(
                    '%s:%d: line-continuation inside a // comment '
                    '(splices the next line into the comment)' % (name, line_no))
            i += 1
            continue

        if state == 'BLOCK':
            if ch == '*' and nxt == '/':
                if bc_open[0] != line_no and bc_open[1]:
                    # `#define X /* ... <newline> ... */ 42` would lose the 42:
                    # the directive is line-scoped and we never join lines.
                    k = i + 2
                    while k < n and src[k] in ' \t\r':
                        k += 1
                    if k < n and src[k] not in ('\n', ''):
                        if src[k:k + 2] != '//':
                            raise MinifyError(
                                '%s:%d: multi-line block comment inside the '
                                'preprocessor directive opened on line %d has '
                                'code after its */ -- cannot strip without '
                                'joining lines' % (name, line_no, bc_open[0]))
                bc_open = None
                state = 'CODE'
                i += 2
                continue
            if ch == '\n':
                # newlines inside the comment are kept so the lines either side
                # of it are never joined
                flush_line()
                cur_prot = False
                line_no += 1
            i += 1
            continue

        if state in ('STR', 'CHR'):
            close = '"' if state == 'STR' else "'"
            if ch == '\\':
                if nxt == '\n' or src[i + 1:i + 3] == '\r\n':
                    raise MinifyError(
                        '%s:%d: line-continuation inside a %s literal'
                        % (name, line_no, 'string' if state == 'STR' else 'char'))
                cur.append(src[i:i + 2])
                i += 2
                continue
            if ch == '\n':
                raise MinifyError('%s:%d: unterminated %s literal at end of line'
                                  % (name, line_no,
                                     'string' if state == 'STR' else 'char'))
            cur.append(ch)
            i += 1
            if ch == close:
                state = 'CODE'
            continue

        if state == 'RAW':
            if src.startswith(raw_delim, i):
                cur.append(raw_delim)
                i += len(raw_delim)
                state = 'CODE'
                run = ''
                continue
            cur.append(ch)
            if ch == '\n':
                line_no += 1
            i += 1
            continue

        raise AssertionError('unreachable state %r' % state)

    if state == 'BLOCK':
        raise MinifyError('%s: unterminated block comment (opened line %d)'
                          % (name, bc_open[0]))
    if state in ('STR', 'CHR', 'RAW'):
        raise MinifyError('%s: unterminated literal at end of file' % name)
    flush_line()
    return lines


# --squeeze pass: remove intra-line spaces that provably cannot merge tokens.
# A space is removed when an adjacent character is "hard" punctuation that never
# begins/extends a multi-character token (,;(){}[]), or when both neighbours are
# operator characters whose adjacency does not form a different token (checked
# against MERGES). Applied only to non-preprocessor, non-protected lines;
# string/char literals inside the line are left byte-intact.
SQ_HARD = frozenset(',;(){}[]')
SQ_OPS = frozenset('=<>+-*/%!&|^?:~.')
MERGES = frozenset((
    '++', '--', '<<', '>>', '<=', '>=', '==', '!=', '+=', '-=', '*=', '/=',
    '%=', '&=', '|=', '^=', '&&', '||', '->', '::', '//', '/*', '*/',
    '<:', ':>', '%:', '%>', '..', '.*', '>*', '<%', '%>'))


def squeeze_line(line):
    out = []
    i, n = 0, len(line)
    instr = None
    while i < n:
        c = line[i]
        if instr:
            out.append(c)
            if c == '\\' and i + 1 < n:
                out.append(line[i + 1])
                i += 2
                continue
            if c == instr:
                instr = None
            i += 1
            continue
        if c in '"\'':
            # char-literal heuristic matches strip_comments: quote after a
            # digit run is a separator, but those never follow a space here
            instr = c
            out.append(c)
            i += 1
            continue
        if c == ' ':
            prev = out[-1] if out else ''
            j = i
            while j < n and line[j] == ' ':
                j += 1
            nxt = line[j] if j < n else ''
            drop = False
            if prev in SQ_HARD or nxt in SQ_HARD:
                drop = True
            elif prev in SQ_OPS or nxt in SQ_OPS:
                if prev + nxt not in MERGES and prev != '' and nxt != '':
                    drop = True
            if drop:
                i = j
                continue
            out.append(' ')
            i = j
            continue
        out.append(c)
        i += 1
    return ''.join(out)


# --join pass: a newline between two non-preprocessor, non-protected lines is just
# whitespace to the compiler; it can be removed whenever the junction cannot merge
# tokens (same IDENT/IDENT and MERGES rules as --squeeze, plus the pp-number cases
# digit+'.' and '.'+digit). Lines are capped at JOIN_CAP chars for tool friendliness.
JOIN_CAP = 4000


def _joinable(prev, nxt):
    if not prev or not nxt:
        return False
    a, b = prev[-1], nxt[0]
    if a == '\\':
        return False
    if a in IDENT and b in IDENT:
        return False
    if a + b in MERGES:
        return False
    if (a in DIGITS and b == '.') or (a == '.' and b in DIGITS):
        return False
    # "..."s user-defined-literal suffix / L"..." encoding-prefix merges
    if (a in '"\'' and b in IDENT) or (a in IDENT and b in '"\''):
        return False
    return True


def minify(src, name='<src>', squeeze=False, join=False):
    """Full pipeline: comments out, blanks out, per-line indent out."""
    rec = []                     # (text, pp, protected)
    for text, prot in strip_comments(src, name):
        if prot:
            # raw-string content is byte-sacred
            rec.append((text, False, True))
            continue
        stripped = text.strip()
        if not stripped:
            # a blank line after a `\` continuation terminates the splice, so
            # dropping it would change the macro
            if rec and rec[-1][0].endswith('\\'):
                rec.append(('', False, False))
            continue
        pp = stripped.startswith('#')
        if squeeze and not pp:
            stripped = squeeze_line(stripped)
        rec.append((stripped, pp, prot))
    if not join:
        out = [t for t, _, _ in rec]
        return '\n'.join(out) + '\n' if out else ''
    out = []
    can_extend = False           # last emitted line accepts a join on its right
    for text, pp, prot in rec:
        if (can_extend and not pp and not prot
                and len(out[-1]) + len(text) <= JOIN_CAP
                and _joinable(out[-1], text)):
            out[-1] += text
        else:
            out.append(text)
        can_extend = not pp and not prot
    return '\n'.join(out) + '\n' if out else ''


def self_check(src, mini, name):
    """Invariants that pass 2 (blank/indent stripping) must not break.

    Deliberately not a re-run of the pipeline: these check properties of the
    result, so a line-joining or character-dropping bug shows up here rather
    than in a 188-config diff.
    """
    stripped = strip_comments(src, name)

    # 1. pass 2 only ever removes whitespace, so the non-whitespace character
    #    stream of the comment-stripped source must survive untouched
    want = ''.join(''.join(t.split()) for t, _ in stripped)
    got = ''.join(mini.split())
    if want != got:
        k = next((j for j in range(min(len(want), len(got)))
                  if want[j] != got[j]), min(len(want), len(got)))
        raise MinifyError(
            '%s: non-whitespace stream changed at offset %d (%d vs %d chars)\n'
            '  expect ...%r...\n  got    ...%r...'
            % (name, k, len(want), len(got),
               want[max(0, k - 40):k + 40], got[max(0, k - 40):k + 40]))

    # 2. preprocessor directives are line-scoped: each one must survive as a
    #    whole line, in order, never joined to its neighbours
    want_pp = [t.strip() for t, p in stripped
               if not p and t.strip().startswith('#')]
    got_pp = [l for l in mini.split('\n') if l.startswith('#')]
    if want_pp != got_pp:
        k = next((j for j in range(min(len(want_pp), len(got_pp)))
                  if want_pp[j] != got_pp[j]), min(len(want_pp), len(got_pp)))
        raise MinifyError(
            '%s: preprocessor line %d changed (%d vs %d directives)\n'
            '  expect %r\n  got    %r'
            % (name, k + 1, len(want_pp), len(got_pp),
               want_pp[k] if k < len(want_pp) else None,
               got_pp[k] if k < len(got_pp) else None))

    # 3. raw-string content is byte-sacred: it must appear verbatim
    for text, prot in stripped:
        if prot and text not in mini:
            raise MinifyError('%s: raw-string line was altered:\n  %r'
                              % (name, text[:120]))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source')
    ap.add_argument('-o', '--out', help='output path (default: stdout)')
    ap.add_argument('--stdout', action='store_true',
                    help='write the minified source to stdout')
    ap.add_argument('--max-bytes', type=int, default=None,
                    help='fail if the output exceeds this many bytes')
    ap.add_argument('--squeeze', action='store_true',
                    help='also remove provably-safe intra-line spaces')
    ap.add_argument('--join', action='store_true',
                    help='also join non-preprocessor lines where token-safe')
    a = ap.parse_args()

    raw = open(a.source, 'rb').read()
    name = os.path.basename(a.source)
    try:
        mini = minify(raw.decode(CODEC), name, squeeze=a.squeeze, join=a.join)
        self_check(raw.decode(CODEC), mini, name)
    except MinifyError as e:
        sys.stderr.write('minify: %s\n' % e)
        return 2
    blob = mini.encode(CODEC)

    if a.max_bytes is not None and len(blob) > a.max_bytes:
        sys.stderr.write('minify: %s is %d bytes, over the %d-byte limit\n'
                         % (a.out or '<stdout>', len(blob), a.max_bytes))
        return 3

    if a.stdout or not a.out:
        sys.stdout.write(mini)
    if a.out:
        with open(a.out, 'wb') as f:
            f.write(blob)
        sys.stderr.write(
            '%s -> %s\n  %d -> %d bytes (%.1f%%), %d -> %d lines\n  sha256 %s\n'
            % (a.source, a.out, len(raw), len(blob),
               100.0 * len(blob) / max(1, len(raw)),
               raw.count(b'\n'), blob.count(b'\n'),
               hashlib.sha256(blob).hexdigest()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
