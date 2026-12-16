#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Kabyle spell checker using Hunspell.
# Usage: posieve check-kabyle-spell file.po
#        posieve kab:check-kabyle-spell file.po

import subprocess
import shutil
from pology.report import report


def setup_sieve(p):
    p.set_desc("Check spelling in Kabyle translations using Hunspell.")
    p.add_param("dict", str, defval="kab",
                desc="Hunspell dictionary name.")
    p.add_param("timeout", str, defval="5",
                desc="Timeout in seconds for hunspell call.")


class Sieve(object):

    def __init__(self, params):
        self.dict_name = params.dict
        self.timeout = int(params.timeout)
        self.issues = 0
        self.checked = 0
        
        if not shutil.which("hunspell"):
            report("ERROR: hunspell not found in PATH")
            self.available = False
        else:
            self.available = True

    def process(self, msg, cat):
        if not self.available:
            return
        
        for text in msg.msgstr:
            if not text or not text.strip():
                continue
            
            self.checked += 1
            
            try:
                proc = subprocess.run(
                    ["hunspell", "-d", self.dict_name, "-l"],
                    input=text,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout
                )
            except subprocess.TimeoutExpired:
                report("TIMEOUT checking: %s" % msg.msgid[:40])
                continue
            except Exception as e:
                report("ERROR running hunspell: %s" % str(e))
                continue
            
            misspelled = [w.strip() for w in proc.stdout.strip().split("\n") if w.strip()]
            
            if misspelled:
                self.issues += 1
                kab_preview = text[:50] + "..." if len(text) > 50 else text
                report("Misspelled in: %s" % kab_preview)
                report("  Words: %s" % ", ".join(misspelled))

    def finalize(self):
        if not self.available:
            report("Spell checker unavailable (hunspell not installed)")
        else:
            report("Checked %d strings, found %d issues." % (self.checked, self.issues))
