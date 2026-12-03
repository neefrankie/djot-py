from .cursor import Cursor

def parse_caption_token(cursor: Cursor, pos: int) -> int | None:
    """
    '^ ' starts a caption. However, the token is dropped.
    Caption starts after this token.
    """
    # Same as regex r"\^[ \t]+"
    if not cursor.is_hat(pos):
        return None
    
    pos += 1

    if not cursor.is_space_or_tab(pos):
        return None

    space_len = cursor.peek_indent(pos)

    return space_len + 1