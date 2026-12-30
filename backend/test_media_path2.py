import engine
from pathlib import Path
import re

# Check what Path does with various inputs
test_cases = [
    r'E:/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'E:\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\localhost\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'//localhost/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\127.0.0.1\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
]

for tc in test_cases:
    print(f'Input: {tc}')
    p = Path(tc)
    print(f'  is_absolute: {p.is_absolute()}')
    try:
        resolved = p.resolve(strict=True)
        print(f'  resolved: {resolved}')
        print(f'  resolved is_absolute: {resolved.is_absolute()}')
    except Exception as e:
        print(f'  resolve error: {e}')

    # Test my regex on raw input
    match = re.match(r'^\\\\(?:localhost|127\.0\.0\.1|\.)\\([A-Za-z])\$(.*)', tc)
    print(f'  regex on raw: {match}')
    if match:
        print(f'    groups: {match.groups()}')

    # Test on resolved
    try:
        resolved = p.resolve(strict=True)
        match2 = re.match(r'^\\\\(?:localhost|127\.0\.0\.1|\.)\\([A-Za-z])\$(.*)', str(resolved))
        print(f'  regex on resolved: {match2}')
        if match2:
            print(f'    groups: {match2.groups()}')
    except:
        pass
    print()