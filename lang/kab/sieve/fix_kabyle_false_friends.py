#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Fix Kabyle false friends: replace Greek/Cyrillic lookalikes with correct Kabyle characters.
# Kabyle KDE translation team
# License: GPLv3

from pology.report import report

# False friend → correct Kabyle char
FIXES = {
    '\u03b5': '\u025b',  # ε → ɛ
    '\u03a3': '\u0190',  # Σ → Ɛ
    '\u03b3': '\u0263',  # γ → ɣ
    '\u0393': '\u0194',  # Γ → Ɣ
    '\u0510': '\u0190',  # Ԑ → Ɛ
    '\u0511': '\u025b',  # ԑ → ɛ
}


def setup_sieve(p):
    p.set_desc("Fix Kabyle false friends: replace Greek/Cyrillic lookalikes with correct Kabyle characters.")


class Sieve(object):

    def __init__(self, params):
        self.modified = 0

    def process(self, msg, cat):
        changed = False
        for i, text in enumerate(msg.msgstr):
            new_text = text
            for bad, good in FIXES.items():
                new_text = new_text.replace(bad, good)
            if new_text != text:
                msg.msgstr[i] = new_text
                changed = True
        if changed:
            self.modified += 1
            kab_text = msg.msgstr[0][:60] if len(msg.msgstr) > 0 else ""
            report("Fixed false friends in: %s" % kab_text)

    def finalize(self):
        report("Total entries fixed: %d" % self.modified)
