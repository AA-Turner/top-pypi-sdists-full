# -*- coding: utf-8 -*-
"""3.7.29: line breaks other than '\n' in Grid/Card string children and in
border titles."""
import pytest

from flexablelib.layout import Card, Grid, GridCell
from flexablelib.text_width import visible_width

BREAKS = ['\r', '\r\n', '\v', '\f', '\x1c', '\x1d', '\x1e', '\x85',
          '\u2028', '\u2029']


@pytest.mark.parametrize('brk', BREAKS)
@pytest.mark.parametrize('border', [None, 'single'])
def test_string_child_breaks_lines_like_newline(brk, border):
    want = Grid(['x\ny', 'b'], border=border).render(width=16)
    got = Grid(['x' + brk + 'y', 'b'], border=border).render(width=16)
    assert got == want
    assert brk.strip('\n') not in got or brk == '\r\n'
    assert '\r' not in got


@pytest.mark.parametrize('brk', BREAKS)
def test_crlf_child_leaves_no_carriage_return(brk):
    out = Grid(['uno' + brk + 'dos'], columns=1, border='rounded').render(
        width=12)
    assert '\r' not in out
    assert [line.strip('│ ') for line in out.split('\n')[1:-1]] == ['uno',
                                                                    'dos']
    assert {visible_width(line) for line in out.split('\n')} == {12}


def test_card_body_breaks_lines_on_carriage_return():
    assert Card(body='x\ry').render(width=12) == \
        Card(body='x\ny').render(width=12)


@pytest.mark.parametrize('brk', ['\u2028', '\u2029'])
def test_title_with_unicode_line_separator_stays_on_border(brk):
    out = Grid([GridCell('x', title='a' + brk + 'b')], columns=1,
               border='single').render(width=16)
    lines = out.split('\n')
    assert len(lines) == 3
    assert brk not in out
    assert lines[0].startswith('┌─ a b ─')
