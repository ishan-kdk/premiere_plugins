import engine
from pathlib import Path

roots = [Path('E:/EDITOR-AI/media').resolve()]

# Test cases - using raw strings
test_cases = [
    r'E:/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'E:\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\localhost\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'//localhost/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
    r'\\127.0.0.1\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4',
]

for tc in test_cases:
    try:
        result = engine.media_path(tc, roots)
        print(f'OK: {tc} -> {result}')
    except Exception as e:
        print(f'FAIL: {tc} -> {e}')