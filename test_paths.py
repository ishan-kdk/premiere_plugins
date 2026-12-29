from pathlib import Path
import os

root_raw = "E:/EDITOR-AI/media"
root = Path(root_raw).resolve()
print(f"Root: {root}")

# Simulate path from Premiere (might have different slashes or case)
paths_to_test = [
    "E:/EDITOR-AI/media/video.mp4",
    "E:\\EDITOR-AI\\media\\video.mp4",
    "e:/editor-ai/media/video.mp4",
    "E:/EDITOR-AI/media/sub/video.mp4"
]

for p_raw in paths_to_test:
    p = Path(p_raw).resolve()
    print(f"Testing: {p_raw}")
    print(f"  Resolved: {p}")
    print(f"  Is relative to root: {p.is_relative_to(root)}")
