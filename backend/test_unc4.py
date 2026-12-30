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

# Test various UNC formats
test_unc_paths = [
    r'//localhost/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\localhost\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'//127.0.0.1/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\127.0.0.1\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'//my-server/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',  # non-localhost
]

for unc_path in test_unc_paths:
    p = Path(unc_path).resolve()
    print(f'Original: {unc_path}')
    print(f'Resolved: {p}')
    normalized = normalize_unc_path(str(p))
    print(f'Normalized: {normalized}')
    if normalized != str(p):
        normalized_path = Path(normalized).resolve()
        print(f'Normalized path: {normalized_path}')
    print()