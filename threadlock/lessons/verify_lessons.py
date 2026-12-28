"""只运行本课程作者提供的本地教学片段，修改讲义后请先审阅代码。"""
from pathlib import Path
import io
import os
import re
from contextlib import redirect_stdout
from check_exercises import check
import labs
from allegro_jacobian import check as check_hand
from trace_lab import measure, DEFAULT

os.chdir(Path(__file__).resolve().parent)
for n in range(1, 21):
    path = Path(f"Lesson{n:02d}.md")
    text = path.read_text(encoding="utf-8")
    snippet, = re.findall(r"^\x60{3}python\n(.*?)^\x60{3}", text, re.M | re.S)
    for link in re.findall(r"\]\(([^)]*)\)", text):
        if not link.startswith("https://") and not Path(link.split("#")[0]).is_file():
            raise ValueError((path, link))
    with redirect_stdout(io.StringIO()):
        exec(compile(snippet, path.name, "exec"), {"__name__": "__main__"})
    print(n, "markdown PASS")
for n in range(1, 8):
    check(n, labs)
print("7 reference exercises PASS")
print("Allegro", check_hand())
print("Trajectory", measure(DEFAULT))
