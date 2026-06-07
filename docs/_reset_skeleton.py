#!/usr/bin/env python3.12
"""java_ide / python_ide 를 '구조만' 스켈레톤으로 리셋한다.

- 디렉토리 구조와 모든 파일은 그대로 두되, 내용은 placeholder(헤더 안내)로 비운다.
- 빌드 설정(build.gradle/pyproject 등)·gradle wrapper·각 패키지 __init__.py·phase-0 smoke 테스트는
  실제 내용을 유지한다 → 스켈레톤 상태에서도 `./gradlew test` / `pytest` 가 green.
- 완성본은 docs/reference/{lang}_ide, 작성 순서는 docs/phases/{lang} 참고.
"""

from __future__ import annotations

import os

from _gen_phase_docs import JAVA, PY

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(ROOT)

# 실제 내용을 유지할 파일(placeholder 로 비우지 않음)
KEEP = {
    "settings.gradle", "build.gradle", "gradle-wrapper.properties",
    "pyproject.toml", "__init__.py", "SmokeTest.java", "test_smoke.py",
}


def files_with_phase(manifest):
    """{상대경로: (phase_num, slug, title)} 매핑."""
    out = {}
    for p in manifest:
        for rel in p.get("impls", []) + p.get("tests", []):
            out[rel] = (p["num"], p["slug"], p["title"])
    return out


def java_package(rel: str) -> str:
    parts = rel.split("/")
    i = parts.index("java")
    return ".".join(parts[i + 1:-1])


def placeholder(lang_dir: str, rel: str, phase) -> str:
    num, slug, title = phase
    doc = f"docs/phases/{'java' if lang_dir == 'java_ide' else 'python'}/phase-{num:02d}-{slug}.md"
    ref = f"docs/reference/{lang_dir}/{rel}"
    if rel.endswith(".java"):
        pkg = java_package(rel)
        return (f"package {pkg};\n\n"
                f"// Phase {num:02d} — {title}\n"
                f"// 작성 가이드: {doc}\n"
                f"// 완성본 대조: {ref}\n")
    # python
    return (f'"""Phase {num:02d} — {title}.\n\n'
            f"작성 가이드: {doc}\n"
            f"완성본 대조: {ref}\n"
            f'"""\n')


def reset(lang_dir: str, manifest) -> int:
    mapping = files_with_phase(manifest)
    count = 0
    for rel, phase in mapping.items():
        base = os.path.basename(rel)
        if base in KEEP:
            continue
        path = os.path.join(PROJ, lang_dir, rel)
        if not os.path.exists(path):
            print(f"  (없음, 건너뜀) {rel}")
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(placeholder(lang_dir, rel, phase))
        count += 1
    return count


if __name__ == "__main__":
    j = reset("java_ide", JAVA)
    p = reset("python_ide", PY)
    print(f"java_ide: {j} 파일 placeholder, python_ide: {p} 파일 placeholder")
