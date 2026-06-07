#!/usr/bin/env python3.12
"""phase 문서 생성기.

docs/reference/{java_ide,python_ide} 의 검증된 코드를 읽어,
docs/phases/{java,python}/phase-NN-*.md 를 Red(테스트) -> Green(구현) -> Gate 구조로 전사한다.
코드는 reference 파일에서 그대로 복사하므로 누락/추론이 없다.
"""

from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(ROOT, "reference")
OUT = os.path.join(ROOT, "phases")

FENCE = {
    ".java": "java", ".py": "python", ".gradle": "groovy",
    ".toml": "toml", ".properties": "properties",
}


def read(lang_dir: str, rel: str) -> str:
    path = os.path.join(REF, lang_dir, rel)
    with open(path, encoding="utf-8") as f:
        return f.read().rstrip("\n")


def fence_for(rel: str) -> str:
    _, ext = os.path.splitext(rel)
    return FENCE.get(ext, "")


def emit_files(lang_dir: str, files: list[str]) -> str:
    out = []
    for rel in files:
        out.append(f"**`{rel}`**\n")
        out.append(f"```{fence_for(rel)}")
        out.append(read(lang_dir, rel))
        out.append("```\n")
    return "\n".join(out)


def gen(lang_key: str, lang_dir: str, gate_cmd: str, gate_expect: str, phases: list[dict]) -> None:
    out_dir = os.path.join(OUT, lang_key)
    os.makedirs(out_dir, exist_ok=True)
    index = [f"# {lang_key} 페이즈 문서 (따라치기용)\n",
             "각 페이즈는 **Red(테스트 먼저) → Green(구현) → Gate(검증)** 순서다. "
             "`_archive` 가 아닌 빈 스켈레톤에 직접 타이핑하고, 막히면 "
             f"`docs/reference/{lang_dir}` 의 완성본과 대조한다.\n",
             "| # | 페이즈 | 게이트 |", "|---|--------|--------|"]
    for p in phases:
        num = f"{p['num']:02d}"
        slug = p["slug"]
        fname = f"phase-{num}-{slug}.md"
        index.append(f"| {num} | [{p['title']}]({fname}) | `{gate_cmd}` |")

        body = [f"# {lang_key} Phase {num} — {p['title']}\n",
                f"> **honest slice**: {p['slice']}\n"]
        if p.get("intro"):
            body.append(p["intro"] + "\n")

        # 1. Red — 테스트
        body.append("## 1. Red — 테스트 먼저 작성\n")
        if p.get("tests"):
            body.append("아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.\n")
            body.append(emit_files(lang_dir, p["tests"]))
        else:
            body.append("이 페이즈는 새 테스트가 없다.\n")

        # 2. Green — 구현
        body.append("## 2. Green — 구현 추가\n")
        if p.get("impls"):
            body.append(emit_files(lang_dir, p["impls"]))
        else:
            note = p.get("impl_note", "이 페이즈는 새 구현 파일이 없다.")
            body.append(note + "\n")

        # 3. Gate
        body.append("## 3. Gate — 검증\n")
        body.append(f"```bash\n{gate_cmd}\n```\n")
        body.append(f"기대: {gate_expect}\n")
        if p.get("outro"):
            body.append("\n---\n\n" + p["outro"] + "\n")

        with open(os.path.join(out_dir, fname), "w", encoding="utf-8") as f:
            f.write("\n".join(body))

    with open(os.path.join(out_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index) + "\n")
    print(f"{lang_key}: {len(phases)} phase docs + index 생성")


# ============================ JAVA manifest ============================
JAVA = [
    dict(num=0, slug="skeleton", title="스켈레톤 / 빌드 하네스",
         slice="Gradle 9 + Java 25 toolchain + JUnit 6 위에서 smoke test 1개가 green.",
         intro="먼저 빌드 설정을 만들고, Gradle wrapper 를 생성한다:\n\n"
               "```bash\ncd java_ide\ngradle wrapper --gradle-version 9.1.0 --distribution-type bin\n```\n",
         impls=["settings.gradle", "build.gradle", "gradle/wrapper/gradle-wrapper.properties"],
         tests=["src/test/java/ide/SmokeTest.java"]),
    dict(num=1, slug="source-model", title="소스 모델 (Position/Range/SourceText)",
         slice="offset <-> (line, column) 변환이 실제로 동작한다.",
         tests=["src/test/java/ide/source/SourceModelTest.java"],
         impls=["src/main/java/ide/source/Position.java",
                "src/main/java/ide/source/Range.java",
                "src/main/java/ide/source/SourceText.java"]),
    dict(num=2, slug="diagnostics", title="진단 모델",
         slice="진단을 모아 위치(offset)순으로 정렬해 돌려준다.",
         tests=["src/test/java/ide/diagnostic/DiagnosticTest.java"],
         impls=["src/main/java/ide/diagnostic/Severity.java",
                "src/main/java/ide/diagnostic/Diagnostic.java",
                "src/main/java/ide/diagnostic/DiagnosticCollector.java"]),
    dict(num=3, slug="token", title="토큰 (TokenType/Token)",
         slice="Token 생성·동등성·trivia 구분·키워드 분류가 동작한다.",
         tests=["src/test/java/ide/lexer/TokenTest.java"],
         impls=["src/main/java/ide/lexer/TokenType.java",
                "src/main/java/ide/lexer/Token.java"]),
    dict(num=4, slug="lexer-core", title="렉서 코어",
         slice="대표 스니펫 `x = 10 + y` 가 실제 토큰 스트림으로 변환된다.",
         intro="> 참고: 아래 `Lexer.java` 는 Phase 5(주석/제네릭/@) 내용까지 포함한 **최종본**이다. "
               "지금 전부 작성해도 Phase 4 테스트는 그대로 통과하며, Phase 5에서는 테스트만 추가한다.",
         tests=["src/test/java/ide/lexer/LexerTest.java"],
         impls=["src/main/java/ide/lexer/Lexer.java"]),
    dict(num=5, slug="lexer-java-specific", title="렉서 언어고유 (주석/제네릭 <>/@)",
         slice="주석은 trivia 로 분리, 제네릭 `<` `>` 는 단일 토큰, 어노테이션 `@` 인식.",
         tests=["src/test/java/ide/lexer/LexerJavaSpecificTest.java"],
         impls=[],
         impl_note="`Lexer.java` 는 Phase 4에서 최종본으로 작성했다. 이 페이즈는 그 동작을 검증하는 "
                   "테스트만 추가하면 통과한다."),
    dict(num=6, slug="ast", title="AST 노드 + 순회",
         slice="노드 트리를 만들고 children() 순회와 S-식 printer 가 동작한다.",
         tests=["src/test/java/ide/parser/ast/AstTest.java"],
         impls=["src/main/java/ide/parser/ast/AstNode.java",
                "src/main/java/ide/parser/ast/Expression.java",
                "src/main/java/ide/parser/ast/Statement.java",
                "src/main/java/ide/parser/ast/TypeNode.java",
                "src/main/java/ide/parser/ast/AstWalker.java",
                "src/main/java/ide/parser/ast/AstPrinter.java"]),
    dict(num=7, slug="parser-expression", title="파서 표현식 (Pratt 우선순위)",
         slice="`1 + 2 * 3` 이 우선순위를 반영한 트리 `(+ 1 (* 2 3))` 로 파싱된다.",
         intro="> 참고: 아래 `Parser.java` 는 Phase 8(문장/선언 + 에러복구)까지 포함한 **최종본**이다. "
               "지금 전부 작성해도 Phase 7 테스트는 통과하며, Phase 8에서는 테스트만 추가한다.",
         tests=["src/test/java/ide/parser/ParserExpressionTest.java"],
         impls=["src/main/java/ide/parser/Precedence.java",
                "src/main/java/ide/parser/Parser.java"]),
    dict(num=8, slug="parser-statement", title="파서 문장/선언 + 에러 복구",
         slice="클래스+메서드/지역문이 파싱되고, 에러 토큰에서 다음 문장으로 동기화 복구된다.",
         tests=["src/test/java/ide/parser/ParserStatementTest.java"],
         impls=[],
         impl_note="`Parser.java` 는 Phase 7에서 최종본으로 작성했다(문장/선언/에러복구 포함). "
                   "이 페이즈는 그 동작을 검증하는 테스트만 추가한다."),
    dict(num=9, slug="symbol-table", title="심볼테이블 / 스코프",
         slice="중첩 스코프에서 parent 체인 lookup 과 섀도잉이 동작한다.",
         tests=["src/test/java/ide/analyzer/SymbolTableTest.java"],
         impls=["src/main/java/ide/analyzer/SymbolKind.java",
                "src/main/java/ide/analyzer/Symbol.java",
                "src/main/java/ide/analyzer/Scope.java"]),
    dict(num=10, slug="semantic", title="의미분석 (미정의 이름 + 타입검사)",
         slice="미정의 이름을 진단(E_UNDEF)하고, int 에 문자열 리터럴이면 E_TYPE.",
         tests=["src/test/java/ide/analyzer/SemanticAnalyzerTest.java"],
         impls=["src/main/java/ide/analyzer/AnalysisResult.java",
                "src/main/java/ide/analyzer/SemanticAnalyzer.java"]),
    dict(num=11, slug="highlight", title="구문 하이라이팅",
         slice="토큰 스트림이 (range, style) 스팬 리스트로 변환된다(주석 포함).",
         tests=["src/test/java/ide/features/HighlighterTest.java"],
         impls=["src/main/java/ide/features/HighlightSpan.java",
                "src/main/java/ide/features/Highlighter.java"]),
    dict(num=12, slug="features", title="자동완성 + 정의이동 (지역변수)",
         slice="prefix 로 완성 후보를 내고 참조->정의 위치를 돌려준다(깨진 코드에서도).",
         tests=["src/test/java/ide/features/FeaturesTest.java"],
         impls=["src/main/java/ide/features/SymbolIndex.java",
                "src/main/java/ide/features/Completion.java",
                "src/main/java/ide/features/GotoDefinition.java"]),
    dict(num=13, slug="session", title="통합 IdeSession",
         slice="작은 프로그램이 full 파이프라인을 통과하고 edit 후 실제 reanalyze 된다.",
         tests=["src/test/java/ide/session/IdeSessionTest.java"],
         impls=["src/main/java/ide/session/IdeAnalysis.java",
                "src/main/java/ide/session/IdeSession.java"]),
]

# ============================ PYTHON manifest ============================
PY = [
    dict(num=0, slug="skeleton", title="스켈레톤 / 테스트 하네스",
         slice="Python 3.12 + pytest 위에서 smoke test 1개가 green.",
         impls=["pyproject.toml", "ide/__init__.py"],
         tests=["tests/test_smoke.py"]),
    dict(num=1, slug="source-model", title="소스 모델",
         slice="offset <-> (line, column) 변환이 실제로 동작한다.",
         tests=["tests/test_source.py"], impls=["ide/source.py"]),
    dict(num=2, slug="diagnostics", title="진단 모델",
         slice="진단을 모아 위치(offset)순으로 정렬해 돌려준다.",
         tests=["tests/test_diagnostic.py"], impls=["ide/diagnostic.py"]),
    dict(num=3, slug="token", title="토큰",
         slice="Token 생성·동등성·trivia 구분·키워드 분류 + NEWLINE/INDENT/DEDENT 타입 존재.",
         tests=["tests/test_token.py"],
         impls=["ide/lexer/__init__.py", "ide/lexer/token_types.py", "ide/lexer/token.py"]),
    dict(num=4, slug="lexer-core", title="렉서 코어",
         slice="대표 스니펫 `x = 10 + y` 가 실제 토큰 스트림으로 변환된다.",
         intro="> 참고: 아래 `lexer.py` 는 Phase 5(INDENT/DEDENT/주석/묵시적 결합)까지 포함한 **최종본**이다. "
               "지금 전부 작성해도 Phase 4 테스트(레이아웃 토큰 제외 비교)는 통과한다.",
         tests=["tests/test_lexer.py"], impls=["ide/lexer/lexer.py"]),
    dict(num=5, slug="lexer-indent", title="렉서 언어고유 (INDENT/DEDENT)",
         slice="들여쓰기 스택 알고리즘이 INDENT/DEDENT 를 실제로 발행한다.",
         tests=["tests/test_lexer_indent.py"], impls=[],
         impl_note="`lexer.py` 는 Phase 4에서 최종본으로 작성했다(들여쓰기 처리 포함). "
                   "이 페이즈는 그 동작을 검증하는 테스트만 추가한다."),
    dict(num=6, slug="ast", title="AST 노드 + 순회",
         slice="노드 트리를 만들고 children() 순회와 S-식 printer 가 동작한다.",
         tests=["tests/test_ast.py"],
         impls=["ide/parser/__init__.py", "ide/parser/ast_nodes.py",
                "ide/parser/ast_walker.py", "ide/parser/ast_printer.py"]),
    dict(num=7, slug="parser-expression", title="파서 표현식 (Pratt)",
         slice="`1 + 2 * 3` 이 `(+ 1 (* 2 3))` 로 파싱된다. (논리 and/or 는 키워드)",
         intro="> 참고: 아래 `parser.py` 는 Phase 8(문장/선언 + 에러복구)까지 포함한 **최종본**이다.",
         tests=["tests/test_parser_expression.py"],
         impls=["ide/parser/precedence.py", "ide/parser/parser.py"]),
    dict(num=8, slug="parser-statement", title="파서 문장/선언 + 에러 복구",
         slice="def/class/if/while suite 가 파싱되고 에러에서 동기화 복구된다.",
         tests=["tests/test_parser_statement.py"], impls=[],
         impl_note="`parser.py` 는 Phase 7에서 최종본으로 작성했다. 이 페이즈는 테스트만 추가한다."),
    dict(num=9, slug="symbol-table", title="심볼테이블 / 스코프 (LEGB)",
         slice="중첩 스코프에서 parent 체인 lookup 과 섀도잉이 동작한다.",
         tests=["tests/test_symbol_table.py"],
         impls=["ide/analyzer/__init__.py", "ide/analyzer/symbol_table.py"]),
    dict(num=10, slug="semantic", title="의미분석 (미정의 이름)",
         slice="미정의 이름을 진단(E_UNDEF). 할당이 곧 정의, builtin 은 미리 심는다.",
         tests=["tests/test_semantic_analyzer.py"],
         impls=["ide/analyzer/scope_analyzer.py"]),
    dict(num=11, slug="highlight", title="구문 하이라이팅",
         slice="토큰 스트림이 (range, style) 스팬 리스트로 변환된다(주석 포함).",
         tests=["tests/test_highlighter.py"],
         impls=["ide/features/__init__.py", "ide/features/highlighter.py"]),
    dict(num=12, slug="features", title="자동완성 + 정의이동",
         slice="prefix 로 완성 후보를 내고 참조->정의 위치를 돌려준다(깨진 코드에서도).",
         tests=["tests/test_features.py"],
         impls=["ide/features/symbol_index.py", "ide/features/autocomplete.py",
                "ide/features/goto_definition.py"]),
    dict(num=13, slug="session", title="통합 IdeSession",
         slice="작은 프로그램이 full 파이프라인을 통과하고 edit 후 실제 reanalyze 된다.",
         tests=["tests/test_session.py"], impls=["ide/session.py"]),
]

if __name__ == "__main__":
    gen("java", "java_ide", "./gradlew test", "해당 페이즈 테스트 PASSED.", JAVA)
    gen("python", "python_ide", "python -m pytest", "해당 페이즈 테스트 passed.", PY)
