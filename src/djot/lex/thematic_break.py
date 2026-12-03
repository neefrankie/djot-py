from .cursor import Cursor, LineContext

def is_thematic_break(cursor: Cursor, line: LineContext) -> bool:
    # re.compile(r'[-*][ \t]*[-*][ \t]*[-*][-* \t]*\r?\n')
    # I don't think this regex is correct for thematic break.
    """
    Veriry if current line is valid Thematic Break (---, ***, ___ 等)
    要求：
    1. After remving whitespace, the line must consists only of '-' or '*'
    2. char length must >= 3
    3. only space or tab is allowed between chars
    """
    # strip whitespace
    line_slice = cursor.line_text(line)
    stripped = line_slice.strip()
    
    if len(stripped) < 3:
        return False
        
    # Check first non-spache char: -, *, _
    marker = stripped[0]
    if marker not in "-*":
        return False
        
    # Remove all space and tab inside chars.
    # Check if rest chars are aoo marker char
    cleaned = "".join(c for c in stripped if c not in cursor._SPACE_TAB)
    
    return len(cleaned) >= 3 and all(c == marker for c in cleaned)