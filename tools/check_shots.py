#!/usr/bin/env python3
"""Check every shot file in shots/ and print one line per Short.

    python tools/check_shots.py

It checks that the shots are numbered in order, that their times join up and that the last one is the end card,
and it lists the sounds a shot file asks for that kit/sound.py cannot make yet.
"""
import glob
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kit import sound


def have(name):
    """True if kit/sound.py has this effect ('pops' counts as 'pop')."""
    n = name.replace(' ', '_')
    return hasattr(sound, n) or (n.endswith('s') and hasattr(sound, n[:-1]))


def check(d):
    shots, errs = d['shots'], []
    if [s['n'] for s in shots] != list(range(1, len(shots) + 1)):
        errs.append('shots are not numbered 1, 2, 3 ...')
    if shots[0]['start'] != 0:
        errs.append('the first shot does not start at 0')
    for a, b in zip(shots, shots[1:]):
        if a['end'] != b['start']:
            errs.append('gap or overlap after shot %d' % a['n'])
    for s in shots:
        if s['end'] <= s['start']:
            errs.append('shot %d has no length' % s['n'])
        if not s.get('line') or not s.get('on_screen'):
            errs.append('shot %d is missing its line or its picture' % s['n'])
    if shots[-1]['end'] != d['estimate']['seconds']:
        errs.append('the last shot ends at %s but the estimate says %s' % (shots[-1]['end'], d['estimate']['seconds']))
    if not shots[-1].get('end_card'):
        errs.append('the last shot is not an end card')
    return errs


def main():
    files = sorted(glob.glob(os.path.join(ROOT, 'shots', '*.yaml')))
    bad, todo, total = 0, set(), 0
    print('%-28s %5s %4s %5s   %s' % ('shot file', 'shots', 'sec', 'words', 'sounds still to make'))
    for f in files:
        d = yaml.safe_load(open(f, encoding='utf-8'))
        errs = check(d)
        need = sorted({x for s in d['shots'] for x in s.get('sfx', []) if not have(x)})
        todo.update(need); total += len(d['shots']); bad += len(errs)
        print('%-28s %5d %4d %5d   %s' % (os.path.basename(f), len(d['shots']), d['estimate']['seconds'], d['estimate']['words'], ', '.join(need) or '-'))
        for e in errs:
            print('    PROBLEM: ' + e)
    print('\n%d shot files, %d shots, %d problems' % (len(files), total, bad))
    print('sounds the kit cannot make yet (%d): %s' % (len(todo), ', '.join(sorted(todo)) or 'none'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
