# java Phase 00 — 스켈레톤 / 빌드 하네스

> **honest slice**: Gradle 9 + Java 25 toolchain + JUnit 6 위에서 smoke test 1개가 green.

먼저 빌드 설정을 만들고, Gradle wrapper 를 생성한다:

```bash
cd java_ide
gradle wrapper --gradle-version 9.1.0 --distribution-type bin
```


## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/SmokeTest.java`**

```java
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
```

## 2. Green — 구현 추가

**`settings.gradle`**

```groovy
// 루트 프로젝트 이름. 단일 모듈 학습 프로젝트.
rootProject.name = 'java-ide'
```

**`build.gradle`**

```groovy
// java_ide 빌드 설정 (Gradle 9.x + Java 25 toolchain + JUnit 6.1)
//
// 학습 포인트:
// - toolchain: 빌드를 돌리는 Gradle 데몬 JVM과, 코드를 컴파일/테스트하는 JDK를 분리한다.
//   여기서는 시스템에 설치된 JDK 25(temurin)를 toolchain으로 지정한다.
// - junit-bom: 여러 JUnit 아티팩트 버전을 BOM 하나로 정렬한다(버전 일관성).
plugins {
    id 'java'
}

group = 'ide'
version = '0.1.0'

java {
    toolchain {
        // Java 25. Gradle 9.1+ 가 인식한다. 시스템 JDK 25(SDKMAN temurin)에서 auto-detect.
        languageVersion = JavaLanguageVersion.of(25)
    }
}

repositories {
    mavenCentral()
}

dependencies {
    // 최신 GA: JUnit 6.1.0 (Platform/Jupiter/Vintage). BOM 으로 버전 관리.
    testImplementation platform('org.junit:junit-bom:6.1.0')
    testImplementation 'org.junit.jupiter:junit-jupiter'
    testRuntimeOnly 'org.junit.platform:junit-platform-launcher'
}

test {
    useJUnitPlatform()
    testLogging {
        events 'passed', 'failed', 'skipped'
    }
}
```

**`gradle/wrapper/gradle-wrapper.properties`**

```properties
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\://services.gradle.org/distributions/gradle-9.1.0-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
