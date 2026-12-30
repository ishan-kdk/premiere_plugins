from pathlib import Path
import re

# Check UNC path structure
unc_path = r'//localhost/E$/EDITOR-AI/media/mixkit-business-people-at-work-meeting-4809-hd-ready.mp4'
p = Path(unc_path).resolve()
print('UNC resolved:', p)
print('Parts:', p.parts)
print('Drive:', p.drive)
print('Root:', p.root)
print('Anchor:', p.anchor)

# Try different patterns on the raw string
raw = r'\\localhost\E$\EDITOR-AI\media\mixkit-business-people-at-work-meeting-4809-hd-ready.mp4'
patterns = [
    r'^\\\\([^\\]+)\\([A-Za-z])\\$(.*)',
    r'^\\\\([^\\]+)\\([A-Za-z]):(.*)',
    r'^\\\\([^\\]+)\\(\$\w+)(.*)',
]

for pattern in patterns:
    match = re.match(pattern, raw)
    print(f'Pattern {pattern}: {match}')
    if match:
        print(f'  Groups: {match.groups()}')

# The correct pattern for the resolved path
print()
print('Analyzing p.anchor:', repr(p.anchor))
print('p.drive:', repr(p.drive))