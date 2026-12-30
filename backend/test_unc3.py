from pathlib import Path
import re

def normalize_unc_path(path_str: str) -> str:
    """Convert UNC paths pointing to localhost to local drive letter paths."""
    # Match UNC paths like \\localhost\E$\... or //localhost/E$/...
    # The path is already resolved, so it uses backslashes
    match = re.match(r'^\\\\(?:localhost|127\.0\.0\.1|\.)\\([A-Za-z])\$(.*)', path_str)
    if match:
        drive, rest = match.groups()
        # Convert rest to use forward slashes for Path
        rest = rest.replace('\\', '/')
        return f'{drive}:/{rest}'
    return path_str

# Test
unc_path = r'//localhost/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4'
p = Path(unc_path).resolve()
print('UNC resolved:', p)

normalized = normalize_unc_path(str(p))
print('Normalized:', normalized)

normalized_path = Path(normalized).resolve()
print('Normalized path:', normalized_path)

roots = [Path('E:/EDITOR-AI/media').resolve()]
print('Is relative to root:', normalized_path.is_relative_to(roots[0]))