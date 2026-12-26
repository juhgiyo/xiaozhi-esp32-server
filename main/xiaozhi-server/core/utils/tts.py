import os
import re
import sys
import importlib

from config.logger import setup_logging
from core.utils.textUtils import check_emoji

logger = setup_logging()

punctuation_set = {
    "，",
    ",",  # Chinese comma + English comma
    "。",
    ".",  # Chinese period + English period
    "！",
    "!",  # Chinese exclamation mark + English exclamation mark
    "“",
    "”",
    '"',  # Chinese double quotation marks + English quotation mark
    "：",
    ":",  # Chinese colon + English colon
    "-",
    "－",  # English hyphen + Chinese full-width dash
    "、",  # Chinese enumeration comma
    "[",
    "]",  # Square brackets
    "【",
    "】",  # Chinese square brackets
    "~",  # Tilde
}

def create_instance(class_name, *args, **kwargs):
    # Create a TTS instance
    if os.path.exists(os.path.join('core', 'providers', 'tts', f'{class_name}.py')):
        lib_name = f'core.providers.tts.{class_name}'
        if lib_name not in sys.modules:
            sys.modules[lib_name] = importlib.import_module(f'{lib_name}')
        return sys.modules[lib_name].TTSProvider(*args, **kwargs)

    raise ValueError(f"Unsupported TTS type: {class_name}. Check that type is set correctly in its configuration")


class MarkdownCleaner:
    """
    Wraps the Markdown cleanup: just call MarkdownCleaner.clean_markdown(text)
    """
    # Formula characters
    NORMAL_FORMULA_CHARS = re.compile(r'[a-zA-Z\\^_{}\+\-\(\)\[\]=]')

    @staticmethod
    def _replace_inline_dollar(m: re.Match) -> str:
        """
        When a complete "$...$" is matched:
          - if it contains typical formula characters => remove the $ on both sides
          - otherwise (plain numbers, currency, and so on) => keep "$...$" as is
        """
        content = m.group(1)
        if MarkdownCleaner.NORMAL_FORMULA_CHARS.search(content):
            return content
        else:
            return m.group(0)

    @staticmethod
    def _replace_table_block(match: re.Match) -> str:
        """
        Called back when a whole table block is matched.
        """
        block_text = match.group('table_block')
        lines = block_text.strip('\n').split('\n')

        parsed_table = []
        for line in lines:
            line_stripped = line.strip()
            if re.match(r'^\|\s*[-:]+\s*(\|\s*[-:]+\s*)+\|?$', line_stripped):
                continue
            columns = [col.strip() for col in line_stripped.split('|') if col.strip() != '']
            if columns:
                parsed_table.append(columns)

        if not parsed_table:
            return ""

        headers = parsed_table[0]
        data_rows = parsed_table[1:] if len(parsed_table) > 1 else []

        lines_for_tts = []
        if len(parsed_table) == 1:
            # Only one row
            only_line_str = ", ".join(parsed_table[0])
            lines_for_tts.append(f"Single-row table: {only_line_str}")
        else:
            lines_for_tts.append(f"The table headers are: {', '.join(headers)}")
            for i, row in enumerate(data_rows, start=1):
                row_str_list = []
                for col_index, cell_val in enumerate(row):
                    if col_index < len(headers):
                        row_str_list.append(f"{headers[col_index]} = {cell_val}")
                    else:
                        row_str_list.append(cell_val)
                lines_for_tts.append(f"Row {i}: {', '.join(row_str_list)}")

        return "\n".join(lines_for_tts) + "\n"

    @staticmethod
    def _replace_emphasis(m: re.Match) -> str:
        """* italics: keep the markers if the content is ASCII word characters, digits,
        or operators, and an ASCII word character is directly to the left.

        The content check tells multiplication from emphasis. The left check tells
        markers inside a word from separate emphasis.
        """
        before = m.string[m.start() - 1] if m.start() > 0 else ""
        if not (before.isascii() and before.isalnum()):
            return m.group(m.re.groups)
        if not re.fullmatch(r"[A-Za-z0-9_+\-*/().\s]+", m.group(1)):
            return m.group(m.re.groups)
        return m.group(0)

    @staticmethod
    def _replace_underscore(m: re.Match) -> str:
        """_ italics: not applied inside words (CommonMark), so keep the markers if an
        ASCII word character touches either side."""
        before = m.string[m.start() - 1] if m.start() > 0 else ""
        after = m.string[m.end()] if m.end() < len(m.string) else ""
        before_word = before.isascii() and before.isalnum()
        after_word = after.isascii() and after.isalnum()
        if before_word or after_word:
            return m.group(0)
        return m.group(m.re.groups)

    @staticmethod
    def _replace_lone_marker(m: re.Match) -> str:
        """Unpaired ** : keep it if a word character or an argument separator is to the
        left (exponentiation or unpacking), otherwise remove it."""
        before = m.string[m.start() - 1] if m.start() > 0 else ""
        if before and (before.isascii() and before.isalnum() or before in "(,"):
            return m.group(0)
        return ""

    # All regular expressions are precompiled (ordered by how often they run)
    # The static replace_xxx methods must be defined before this list, which takes their
    # __func__
    REGEXES = [
        (re.compile(r'```.*?```', re.DOTALL), ''),  # Code blocks
        (re.compile(r'^#+\s*', re.MULTILINE), ''),  # Headings
        # Bold
        (re.compile(r'\*\*(?=\S)(.+?)(?<=\S)\*\*'), r'\1'),
        (re.compile(r'__(?=\S)(.+?)(?<=\S)__'), r'\1'),
        # Digit group separators (1_000_000 -> 1000000). The whole number must be
        # separate from identifiers
        (re.compile(r'(?<![A-Za-z_])\d+(?:_\d{3})+(?![\dA-Za-z_])'), lambda m: m.group(0).replace("_", "")),
        # Italics with * and _, where the content may contain spaces
        (re.compile(r'(?<!\*)\*(?!\*)(?=\S)((?:[^*\s]|[ \t])+?)(?<=\S)\*'), _replace_emphasis.__func__),
        (re.compile(r'(?<!_)_(?!_)(?=\S)((?:[^_\s]|[ \t])+?)(?<=\S)_'), _replace_underscore.__func__),
        (re.compile(r'!\[.*?\]\(.*?\)'), ''),  # Images
        (re.compile(r'\[(.*?)\]\(.*?\)'), r'\1'),  # Links
        (re.compile(r'^\s*>+\s*', re.MULTILINE), ''),  # Quotes
        (
            re.compile(r'(?P<table_block>(?:^[^\n]*\|[^\n]*\n)+)', re.MULTILINE),
            _replace_table_block.__func__
        ),
        # Lists, excluding the ** form
        (re.compile(r'^\s*(?!\*\*)[*+-]\s*', re.MULTILINE), '- '),
        # Unpaired **
        (re.compile(r'\*\*'), _replace_lone_marker.__func__),
        (re.compile(r'\$\$.*?\$\$', re.DOTALL), ''),  # Block formulas
        (
            re.compile(r'(?<![A-Za-z0-9])\$([^\n$]+)\$(?![A-Za-z0-9])'),
            _replace_inline_dollar.__func__
        ),
        (re.compile(r'\n{2,}'), '\n'),  # Extra blank lines
    ]

    @staticmethod
    def clean_markdown(text: str) -> str:
        """
        Main entry point: runs all regular expressions in order to remove or replace
        Markdown
        """
        for regex, replacement in MarkdownCleaner.REGEXES:
            text = regex.sub(replacement, text)

        # Remove emoji
        text = check_emoji(text)

        # Check whether the text is all English and basic punctuation
        if text and all((c.isascii() or c.isspace() or c in punctuation_set) for c in text):
            # Keep the original spaces and return directly
            return text

        return text.strip()

def convert_percentage_to_range(percentage, min_val, max_val, base_val=None):
    """
    Convert a percentage (-100 to 100) to a value in the given range

    Args:
        percentage: percentage (-100 to 100)
        min_val: minimum of the target range
        max_val: maximum of the target range
        base_val: base value (optional, the middle of the range by default)

    Returns:
        The converted value
    """
    percentage, min_val, max_val = float(percentage), float(min_val), float(max_val)
    base_val = float(base_val) if base_val is not None else (min_val + max_val) / 2

    if percentage < 0:
        # Negative percentage: interpolate linearly from base_val to min_val
        result = base_val + (base_val - min_val) * (percentage / 100)
    else:
        # Positive percentage: interpolate linearly from base_val to max_val
        result = base_val + (max_val - base_val) * (percentage / 100)

    # Make sure the result is within the range
    return max(min_val, min(max_val, result))
