def trim_verbatim(text: str) -> str:
    if text.startswith(' `'):
        text = text[1:]

    if text.endswith('` '):
        text = text[:-1]
    
    return text

def replace_newline(s: str) -> str:
    return s.replace('\r', ' ').replace('\n', ' ')

def remove_newline(s: str) -> str:
    return s.replace('\r', '').replace('\n', '')

def get_raw_format(text: str) -> str:
    """Remove the leading and trailing curly braces and equals sign."""
    start = 0
    end = len(text)

    if text.startswith('{='):
        start += 2
    elif text.startswith('='):
        start += 1

    if text.endswith('}'):
        end -= 1

    return text[start:end]