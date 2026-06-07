package ide;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 0 — 빌드/테스트 하네스가 살아있는지 확인하는 smoke test.
 * 이 테스트가 green이면 Gradle 9.x + Java 25 toolchain + JUnit 6.1 파이프라인이 동작한다는 뜻.
 */
class SmokeTest {

    @Test
    void harnessWorks() {
        assertEquals(4, 2 + 2);
    }
}
