# -*- coding: utf-8 -*-
"""
Validation hooks for Turkish (tr) translations of KDE software.

All hooks are of type V3C:  hook(msgstr, msg, cat) -> [(start, end, note), ...]
An empty list means "no problem". Rules call them like this:

    *hook name="tr:checks/title-case-name" on="msgstr"

Dashes in the specification become underscores in the function name
(title-case-name -> title_case_name).

Notes returned by the hooks and the "hint" texts in the rule files are
deliberately in Turkish: they are shown to Turkish translators.

Author : KDE Türkçe Yerelleştirme Ekibi <kde-l10n-tr@kde.org>
License: GPLv3 or later
"""

import re

# --- Turkish letter sets -----------------------------------------------------
# Python's re.IGNORECASE makes i, ı, İ and I match each other, and 'İ'.lower()
# returns two characters. Case tests are therefore done explicitly with these
# sets, and (?i) is never used.
_UPPER = frozenset("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZQWX")
_LOWER = frozenset("abcçdefgğhıijklmnoöprsştuüvyzqwx")

# Words that may stay lowercase inside Title Case (conjunctions, particles).
_PARTICLES = frozenset([
    "ve", "veya", "ile", "için", "de", "da", "mi", "mı", "mu", "mü",
    "ki", "ya", "ama", "gibi", "kadar", "ise", "bir",
])
# Unit symbols, e.g. "8 bit", "96 dpi".
_UNITS = frozenset([
    "bit", "dpi", "ppi", "k", "px", "mm", "cm", "fps", "hz", "khz",
    "mb", "gb", "kb", "kbps", "bpp", "ms",
])

# Blanks out non-prose parts with spaces of the same length, so that the
# positions found in the masked text equal the positions in the original text.
_MASK_RX = re.compile("|".join([
    r"<[^>]*>",                                          # tag
    r"&(?:[A-Za-z][\w.\-]*|#\d+|#x[0-9A-Fa-f]+);",       # XML entity
    r"(?:https?|ftp|file|mailto):\S+",                   # URL
    r"%(?:L?\d+|n)|%[sdi]|\{[A-Za-z0-9_]+\}",            # placeholder
    r"&(?=\w)",                                          # accelerator marker
]))
_WORD_RX = re.compile(r"[^\W\d_][\w’'.\-]*")


def _mask(text):
    return _MASK_RX.sub(lambda m: " " * len(m.group(0)), text)


def _ctx(msg):
    return getattr(msg, "msgctxt", None) or ""


def _id_tokens(msg):
    tokens = set(re.findall(r"[\w.\-/’']+", getattr(msg, "msgid", "") or ""))
    plural = getattr(msg, "msgid_plural", None)
    if plural:
        tokens |= set(re.findall(r"[\w.\-/’']+", plural))
    return tokens


def _itstool_path(msg):
    for comment in getattr(msg, "auto_comment", None) or []:
        match = re.search(r"\(itstool\) path:\s*(\S+)", comment)
        if match:
            return match.group(1)
    return ""


def _exempt(word, id_tokens):
    """Is the word exempt from case checks? (brand, unit, identifier)"""
    if word in id_tokens:                       # appears verbatim in the source: npm, openSUSE
        return True
    if word.lower() in _UNITS:
        return True
    if re.search(r"[A-ZÇĞİÖŞÜ]", word[1:]):     # sRGB, openSUSE, KDE
        return True
    if re.search(r"[\d_.]", word):              # dict.cc, python3, file.kpp
        return True
    return False


def _words(masked):
    for match in _WORD_RX.finditer(masked):
        word = match.group(0).rstrip(".-’'")
        if word:
            yield match.start(), word


_EN_SMALL_WORDS = frozenset(
    "a an the of to in for and or on with by at from as is are be via per vs".split())


def _source_words(msg):
    source = _MASK_RX.sub(lambda m: "" if m.group(0) == "&" else " ", msg.msgid or "")
    return [m.group(0) for m in _WORD_RX.finditer(source)
            if m.group(0).lower() not in _EN_SMALL_WORDS]


def _source_is_title_case(msg):
    """Is every significant word of the source capitalized?"""
    words = _source_words(msg)
    return bool(words) and all(not w[0].islower() for w in words)


# --- 1. Title Case: Name / GenericName / ExtraNames -------------------------
def title_case_name(msgstr, msg, cat):
    """'Name' and 'GenericName' of .desktop/.json files must be in Title Case."""
    ctx = _ctx(msg)
    if ctx in ("Name", "GenericName"):
        parts = [(0, msgstr)]
    elif ctx.endswith("ExtraNames"):            # 'Original Path;Deletion Date'
        parts, pos = [], 0
        for item in msgstr.split(";"):
            parts.append((pos, item))
            pos += len(item) + 1
    else:
        return []
    if ("calligra._desktop_" in (getattr(cat, "filename", None) or "")
            and not _source_is_title_case(msg)):
        return []                               # stencil labels ("Storage array", "press")
    id_tokens = _id_tokens(msg)
    spans = []
    for offset, text in parts:
        for index, (start, word) in enumerate(_words(_mask(text))):
            if (word[0] in _LOWER and not (index > 0 and word in _PARTICLES)
                    and not _exempt(word, id_tokens)):
                spans.append((offset + start, offset + start + len(word),
                              "Başlık Düzeni: “%s” büyük harfle başlamalı." % word))
    return spans


# --- 2. Sentence case: Comment / Description / appdata summary ---------------
def sentence_case_description(msgstr, msg, cat):
    """Comment/Description/summary must be in sentence case. A text in which
    every word is capitalized is taken for Title Case and reported."""
    ctx = _ctx(msg)
    path = _itstool_path(msg)
    if not (ctx in ("Comment", "Description", "comment")
            or path.endswith("component/summary")):
        return []
    id_tokens = _id_tokens(msg)
    content = []
    for start, word in _words(_mask(msgstr)):
        if word in _PARTICLES or _exempt(word, id_tokens):
            continue
        content.append(word)
    if len(content) >= 2 and all(word[0] in _UPPER for word in content):
        return [(0, len(msgstr),
                 "Cümle düzeni: yalnızca ilk sözcük (ve özel adlar) büyük harfle "
                 "başlamalı; bu metin Başlık Düzeni gibi görünüyor.")]
    return []


# --- 3. Plural suffix after a numeral ----------------------------------------
_PLURAL_NUMERAL_RX = re.compile(r"(?:%n|%L?\d+|\b\d+)\s+[^\W\d_]+(?:lar|ler)\b")


def plural_after_numeral(msgstr, msg, cat):
    """In plural entries the noun after a numeral stays singular: “%n dosya”."""
    if not getattr(msg, "msgid_plural", None):
        return []
    return [(m.start(), m.end(),
             "Sayıdan sonra ad tekil olmalı (“%n dosya”, “%1 dosyalar” değil).")
            for m in _PLURAL_NUMERAL_RX.finditer(msgstr)]


# --- 4. Balance of “ ” --------------------------------------------------------
def quote_balance(msgstr, msg, cat):
    source = _mask(msg.msgid or "")
    if '"' in source and not re.search(r'(?<!\d)"', source):
        return []                               # only inch signs: 6 x 8"
    masked = _mask(msgstr)
    if masked.count("“") != masked.count("”"):
        return [(0, len(msgstr), "“ ve ” sayıları eşit değil.")]
    return []


# --- 5. The Query context must not be translated -----------------------------
def query_unchanged(msgstr, msg, cat):
    if _ctx(msg) == "Query" and msgstr != msg.msgid:
        return [(0, len(msgstr),
                 "“Query” bağlamındaki dizgi çevrilmemeli; özgün metinle aynı olmalı.")]
    return []


# --- 6. Source starts uppercase, translation starts lowercase ----------------
_INITIAL_CASE_SKIP_CTX = ("Name", "GenericName", "Comment", "Description", "Keywords",
                          "Query", "comment")


def initial_case_lowered(msgstr, msg, cat):
    ctx = _ctx(msg)
    if (ctx in _INITIAL_CASE_SKIP_CTX or ctx.endswith("TRANSLATORS")
            or ctx.endswith(("ExtraNames", "Keywords"))):
        return []
    source = msg.msgid or ""
    if source[:1].isspace():
        return []                               # " Pixels": a suffix, not the start of a text
    translation = msgstr.lstrip()
    if (not translation or not source
            or not (translation[0] in _LOWER and source[0] in _UPPER)):
        return []
    first = re.match(r"[^\s,;:]+", translation).group(0)
    if (re.search(r"[\d_.\-/&;]", first) or _exempt(first, _id_tokens(msg))
            or re.split(r"[’']", first)[0] in _plain(source).split()):
        return []                                   # identifier: kdenlive_render
    return [(0, len(first),
             "Özgün metin büyük harfle başlıyor; çeviri de büyük harfle başlamalı.")]


# --- For the optional (disabled) rules ---------------------------------------
_PLACEHOLDER_RX = re.compile(r"%(?:L?\d+|n)|%[sdi]|\{[A-Za-z0-9_]+\}")
_TAG_NAME_RX = re.compile(r"</?([A-Za-z][A-Za-z0-9]*)\b[^>]*>")


def placeholder_match(msgstr, msg, cat):
    wanted = set(_PLACEHOLDER_RX.findall(msg.msgid or ""))
    plural = getattr(msg, "msgid_plural", None)
    found = set(_PLACEHOLDER_RX.findall(msgstr))
    if plural:
        wanted |= set(_PLACEHOLDER_RX.findall(plural))
        mismatch = found - wanted
    else:
        mismatch = found ^ wanted
    if mismatch:
        return [(0, len(msgstr),
                 "Yer tutucu uyumsuzluğu: %s" % ", ".join(sorted(mismatch)))]
    return []


def tag_match(msgstr, msg, cat):
    def tag_counts(text):
        counts = {}
        for name in _TAG_NAME_RX.findall(text):
            counts[name] = counts.get(name, 0) + 1
        return counts
    wanted = tag_counts(msg.msgid or "")
    if getattr(msg, "msgid_plural", None):
        for name, count in tag_counts(msg.msgid_plural).items():
            wanted[name] = max(wanted.get(name, 0), count)
    if tag_counts(msgstr) != wanted:
        return [(0, len(msgstr), "Etiket kümesi özgün metinle uyuşmuyor.")]
    return []


# ==========================================================================
# KDE HIG (develop.kde.org/hig/text_and_labels): case by context marker
# ==========================================================================
# HIG: sentence case for text ending with a period or colon, text that is
# clearly a sentence, subtitles, tooltips, transient status messages and
# placeholders; labels of radio buttons, checkboxes, combobox items and labels
# placed in front of a control. Everything else (buttons, menu items, window,
# tab, group and column titles) is Title Case.
_HIG_SENTENCE = frozenset([
    "@info", "@info:tooltip", "@info:whatsthis", "@info:status", "@info:progress",
    "@info:placeholder", "@info:usagetip", "@info:label", "@info:radiobutton",
    "@tooltip", "@item:tooltip",
    "@option:check", "@option:radio", "@option:checkbox", "@action:checkbox",
    "@item:inlistbox",
    "@label", "@label:textbox", "@label:listbox", "@label:inlistbox", "@label:spinbox",
    "@label:slider", "@label:chooser", "@label:textfield", "@label:textarea",
    "@label:radio", "@label:checkbox",
])
_HIG_TITLE = frozenset([
    "@action", "@action:button", "@action:inmenu", "@action:intoolbar", "@intoolbar",
    "@title", "@title:window", "@title:menu", "@title:tab", "@title:group",
    "@title:dialog", "@title:column", "@title:row", "@label:button", "@item:inmenu",
    "@label:title",
])
_MARKER_RX = re.compile(r"(@[a-z]+(?::[a-z]+)?)")
_QUOTED_RX = re.compile(r"“[^”]*”|‘[^’]*’")
# Inline elements whose content is a UI name, key, or file name: capitals are free there.
_UI_CONTENT_RX = re.compile(
    r"<(shortcut|interface|guilabel|guibutton|guimenu|guimenuitem|filename|command|"
    r"application|emphasis|b|i|em|strong|code|icode|link|a|keycap)\b[^>]*>.*?</\1>", re.S)
# The accelerator marker (&) is deliberately NOT masked: it can sit inside a word (Gü&venli).
_MASK_NOACCEL_RX = re.compile("|".join([
    r"<[^>]*>", r"&(?:[A-Za-z][\w.\-]*|#\d+|#x[0-9A-Fa-f]+);",
    r"(?:https?|ftp|file|mailto):\S+", r"%(?:L?\d+|n)|%[sdi]|\{[A-Za-z0-9_]+\}",
]))
_HIG_WORD_RX = re.compile(r"[^\W\d_][\w&’'.\-]*")
# "…" ends a sentence only when an uppercase letter follows (strings may start
# with a fragment such as "… sonrası").
# "%1. satır" is an ordinal, not the end of a sentence.
_SENTENCE_SPLIT_RX = re.compile(r"(?<=[.!?])(?<!\börn\.)(?<!\bvb\.)(?<!\bvs\.)(?<!\bbkz\.)(?!(?<=\d\.)\s+[a-zçğıöşü])\s+|(?<=…)\s+(?=[A-ZÇĞİÖŞÜ])")


def _marker(msg):
    match = _MARKER_RX.match(_ctx(msg))
    return match.group(1) if match else ""


def _blank(rx, text):
    return rx.sub(lambda m: " " * len(m.group(0)), text)


def _hig_words(text, id_tokens):
    """[(start, word, is_exempt)]. Exempt: inside quotes or UI elements, proper
    nouns with an apostrophe suffix, identifiers."""
    masked = _blank(_MASK_NOACCEL_RX, _blank(_QUOTED_RX, _blank(_UI_CONTENT_RX, text)))
    words = []
    for match in _HIG_WORD_RX.finditer(masked):
        token = match.group(0)
        word = token.rstrip(".-’'").replace("&", "")
        if not word:
            continue
        is_exempt = ("’" in token or "'" in token or _exempt(word, id_tokens)
                     or word in _PARTICLES
                     or (match.start() > 0 and masked[match.start() - 1] == "/")
                     or re.search(r"\d\s?$", masked[:match.start()]) is not None)   # units: 128 px
        words.append((match.start(), word, is_exempt))
    return words


def _plain(text):
    return re.sub(r"<[^>]*>", "", text).strip()


def _source_is_sentence_like(msg):
    """Is the English source 3+ words and in sentence case? (clearly a sentence)"""
    words = re.findall(r"[A-Za-z][A-Za-z'’]*",
                       re.sub(r"<[^>]*>|%\d+|&(?=\w)", "", msg.msgid or ""))
    rest = [w for w in words[1:] if w.lower() not in _EN_SMALL_WORDS]
    return len(words) >= 3 and any(w[0].islower() for w in rest)


def hig_title_case_by_context(msgstr, msg, cat):
    """Buttons, menu items and titles must be in Title Case (HIG)."""
    marker = _marker(msg)
    if marker not in _HIG_TITLE:
        return []
    plain = _plain(msgstr)
    if plain.endswith((".", ":", "?", "!")) or ": " in plain or re.search(r"[.!?]\s+\S", plain):
        return []                                   # HIG: period/colon => sentence case
    if marker.startswith("@title") and _source_is_sentence_like(msg):
        return []                                   # "Failed to import…": clearly a sentence
    words = _hig_words(msgstr, _id_tokens(msg))
    if len(words) >= 7:
        return []
    return [(start, start + len(word),
             "HIG: %s Başlık Düzeninde olmalı; “%s” büyük harfle başlamalı." % (marker, word))
            for start, word, is_exempt in words
            if word[0] in _LOWER and not is_exempt]


def hig_sentence_case_by_context(msgstr, msg, cat):
    """Tooltips, checkboxes, labels and placeholders must be in sentence case (HIG)."""
    marker = _marker(msg)
    if marker not in _HIG_SENTENCE or re.search(r"\bas in\b", _ctx(msg)):
        return []                                   # "@info replace as in …": a concatenated fragment
    is_proper_name = "country code" in _ctx(msg)                    # "Arnavutça (Arnavutluk)"
    source_is_fragment = _plain(msg.msgid or "")[:1].islower()      # "day(s)", "after"
    id_tokens = _id_tokens(msg)
    spans, pos = [], 0
    for sentence in _SENTENCE_SPLIT_RX.split(msgstr):
        if not sentence.strip():
            continue
        offset = msgstr.index(sentence, pos)
        pos = offset + len(sentence)
        words = _hig_words(sentence, id_tokens)
        content = [(start, word) for start, word, is_exempt in words if not is_exempt]
        stripped = sentence.lstrip()
        starts_with_letter = (stripped[:1].isalpha()
                              or (stripped[:1] == "&" and stripped[1:2].isalpha()))
        if (words and starts_with_letter and not source_is_fragment and not words[0][2]
                and words[0][1][0] in _LOWER
                and not re.search(r"[\d_.\-/]", words[0][1])
                and words[0][0] == len(sentence) - len(stripped)):
            start, word, _ = words[0]
            spans.append((offset + start, offset + start + len(word),
                          "HIG: %s Cümle Düzeninde olmalı; cümle büyük harfle başlamalı." % marker))
        if (not is_proper_name and len(content) >= 2
                and all(word[0] in _UPPER for _, word in content)):
            spans.append((offset, offset + len(sentence),
                          "HIG: %s Cümle Düzeninde olmalı; metin Başlık Düzeni gibi "
                          "(her sözcük büyük harfle) yazılmış." % marker))
    return spans


def hig_placeholder_ellipsis(msgstr, msg, cat):
    """HIG: placeholder text does not end with an ellipsis."""
    if _marker(msg) != "@info:placeholder":
        return []
    text = msgstr.rstrip()
    if re.search(r"(?:…|\.\.\.)(?:</\w+>)*$", text):
        return [(len(text) - 1, len(text),
                 "HIG: yer tutucu metni “…” ile bitmemeli (düğme/menüdeki anlamıyla çelişir).")]
    return []


# ==========================================================================
# Acronyms: concepts formed from the initial letters of an expression are
# written in ALL CAPS (URL, DPI, PPI, FPS, PDF, PNG ...). Time/unit
# abbreviations (sn, dk, ms, px, cm) are NOT covered; "kbps/Mbps" carry an SI
# prefix and stay as unit symbols.
# ==========================================================================
# Deliberately absent: IP (Turkish "ip" = rope), ID, LAN ("lan"), RAW, ASS ...
# anything that can be mistaken for a Turkish word.
_ACRONYMS = frozenset("""
URL URI HTTP HTTPS FTP SFTP SSH DNS VPN TCP UDP SMTP IMAP SSL TLS
HTML CSS XML JSON YAML CSV TSV API SDK GUI UI UX
DPI PPI FPS BPP RPM
RGB RGBA CMYK HSV HSL HDR LUT ICC EXIF XMP IPTC OCR DNG PSD
PDF PNG JPEG JPG SVG GIF TIFF BMP ZIP TXT ODF EDL SRT
WAV MP3 MP4 MKV AVI MOV AAC FLAC MIDI
CPU GPU RAM USB SSD HDD LCD OSD BIOS UUID UTF ASCII FFT NTSC PAL YUV SMPTE CRF
""".split())
# Content of code/file-name/command elements and quoted text (e.g. 'url' as a
# parameter name) is exempt.
_ACRONYM_CODE_RX = re.compile(
    r"<(filename|command|code|icode|literal|userinput|link|a|application)\b[^>]*>.*?</\1>", re.S)
_ACRONYM_TOKEN_RX = re.compile(
    r"(?<![\w.\x2f_\-:@#$%\\])([A-Za-z][A-Za-z0-9]{1,5})(?![\w\x2f]|\.[A-Za-z0-9])")


def find_lowercase_acronyms(text):
    """Known acronyms that are not written in all caps: [(start, end, word)]."""
    masked = _mask(_blank(_QUOTED_RX, _blank(_ACRONYM_CODE_RX, text)))
    return [(m.start(1), m.end(1), m.group(1))
            for m in _ACRONYM_TOKEN_RX.finditer(masked)
            if m.group(1).upper() in _ACRONYMS and m.group(1) != m.group(1).upper()
            and m.group(1) != "Exif"]               # the official spelling of the standard


def acronym_uppercase(msgstr, msg, cat):
    if _ctx(msg).endswith("Keywords"):
        return []                                   # search words
    return [(start, end, "Kısaltma tamamen büyük harfle yazılmalı: %s → %s." % (word, word.upper()))
            for start, end, word in find_lowercase_acronyms(msgstr)]
