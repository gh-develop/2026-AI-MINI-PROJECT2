import type { Row } from './api'

type Help = { title: string; problem: string; impact: string; steps: string[] }
// 스캐너가 실제로 확인한 패턴의 의미를 설명한다. 악용 성공이나 심각도를 추측하지 않는다.
const weaknesses: Record<string, Help> = {
  'CWE-89': {
    title: '입력값이 데이터베이스 명령에 섞일 가능성',
    problem:
      'SQL 명령을 입력값과 함께 조합하는 패턴이 발견됐습니다. 외부 입력이 명령의 일부로 해석될 수 있는지 확인해야 합니다.',
    impact:
      '입력값으로 SQL의 의미를 바꿀 수 있다면, 허용되지 않은 데이터 조회나 수정으로 이어질 수 있습니다.',
    steps: [
      'SQL 문장과 입력값을 분리하고 언어·DB 라이브러리의 매개변수 바인딩을 사용하세요. Java에서는 PreparedStatement의 ?와 setString이 예입니다.',
      '외부 입력이 실제로 해당 SQL에 도달하는지, 앞 단계에서 안전하게 처리되는지 확인하세요.',
    ],
  },
  'CWE-79': {
    title: '사용자 입력이 웹 화면의 코드로 해석될 가능성',
    problem:
      '요청에서 받은 값이 웹 응답으로 출력되는 패턴이 발견됐습니다. 브라우저가 이 값을 일반 글자 대신 HTML이나 스크립트로 해석할 수 있는지 확인해야 합니다.',
    impact:
      '안전하지 않은 출력은 다른 사용자의 브라우저에서 원하지 않는 스크립트 실행으로 이어질 수 있습니다.',
    steps: [
      'HTML 본문·속성·JavaScript 등 출력 위치에 맞는 인코딩을 적용하세요.',
      '템플릿의 자동 이스케이프를 사용하고, HTML을 허용해야 한다면 검증된 정화 도구를 사용하세요.',
    ],
  },
  'CWE-22': {
    title: '허용한 폴더 밖의 파일에 접근할 가능성',
    problem:
      '외부 입력을 파일 경로로 사용하는 패턴이 발견됐습니다. 최종 경로가 허용한 폴더 안에 남는지 확인해야 합니다.',
    impact: '경로 제한을 벗어날 수 있다면 공개하지 않은 파일이나 설정 정보가 노출될 수 있습니다.',
    steps: [
      '입력값을 그대로 경로로 사용하지 말고 허용된 파일 식별자와 연결하세요.',
      '경로를 정규화한 뒤 기준 폴더 안에 있는지 검증하고 심볼릭 링크도 확인하세요.',
    ],
  },
  'CWE-78': {
    title: '외부 입력이 실행할 명령을 바꿀 가능성',
    problem:
      '외부 입력을 운영체제 명령 실행에 넘기는 패턴이 발견됐습니다. 실행 프로그램이나 인자를 사용자가 바꿀 수 있는지 확인해야 합니다.',
    impact:
      '실행할 명령을 조작할 수 있다면 서버의 파일과 기능에 원하지 않는 접근이 생길 수 있습니다.',
    steps: [
      '가능하면 명령 실행 대신 해당 기능을 제공하는 라이브러리를 사용하세요.',
      '명령이 꼭 필요하면 실행 파일과 허용 인자를 고정하고 입력을 허용 목록으로 검증하세요.',
    ],
  },
  'CWE-95': {
    title: '입력 문자열을 코드로 실행할 가능성',
    problem: 'eval을 통한 동적 평가 호출이 발견됐습니다. 외부 입력이 코드로 해석되는지 검토해야 합니다.',
    impact: '외부 입력이 그대로 실행된다면 애플리케이션 권한으로 원하지 않는 코드가 실행될 수 있습니다.',
    steps: [
      '문자열 코드 평가 대신 명시적인 함수나 데이터 파서를 사용하세요.',
      '호출의 입력 출처와 실제 사용 목적을 검토하세요. 이 경고만으로 취약점이 확정되지는 않습니다.',
    ],
  },
  'CWE-798': {
    title: '코드에 비밀번호가 직접 적혀 있을 가능성',
    problem:
      '비밀번호 변수에 문자열을 직접 넣는 패턴이 발견됐습니다. 실제 인증 정보인지 교육용·테스트용 값인지 확인해야 합니다.',
    impact: '실제 비밀번호라면 코드나 저장소를 볼 수 있는 사람에게 인증 정보가 노출될 수 있습니다.',
    steps: [
      '실제 인증 정보는 코드에서 제거하고 비밀 관리 도구나 실행 환경에서 전달하세요.',
      '이미 노출된 실제 비밀번호는 교체하고 저장소 기록과 배포 파일도 확인하세요.',
    ],
  },
  'CWE-916': {
    title: '비밀번호 저장에 부적절할 수 있는 MD5 사용',
    problem:
      'MD5 해시 사용이 발견됐습니다. 이 값이 비밀번호 저장에 쓰이는지 확인해야 합니다. 일반적인 체크섬 용도만으로 비밀번호 취약점이 확정되지는 않습니다.',
    impact:
      '비밀번호를 빠른 해시로 저장하면 데이터 유출 시 비밀번호 추측 공격을 쉽게 만들 수 있습니다.',
    steps: [
      '비밀번호 저장에는 Argon2id 같은 비밀번호 전용 해시와 적절한 비용 설정을 사용하세요.',
      '기존 비밀번호 해시의 전환 계획을 마련하고 구현은 검증된 인증 라이브러리를 사용하세요.',
    ],
  },
  'CWE-330': {
    title: '예측하기 쉬운 난수를 보안 기능에 사용할 가능성',
    problem:
      '일반 난수 생성기 Random 사용이 발견됐습니다. 보안 토큰이나 비밀번호 재설정 코드에 사용되는지 확인해야 합니다.',
    impact:
      '보안에 쓰이는 값을 예측할 수 있다면 인증이나 접근 제한을 우회하는 데 악용될 수 있습니다.',
    steps: [
      '보안 목적의 난수에는 SecureRandom을 사용하세요.',
      '게임·표시 순서 등 보안과 무관한 용도인지 먼저 확인하세요.',
    ],
  },
  'CWE-611': {
    title: 'XML 처리 중 외부 파일이나 주소를 읽을 가능성',
    problem:
      '요청 본문을 XML 파서로 읽는 패턴이 발견됐습니다. 외부 엔티티와 DTD 처리가 차단되어 있는지 확인해야 합니다.',
    impact:
      '외부 엔티티가 허용된 파서에서는 의도하지 않은 파일 읽기나 외부 통신이 생길 수 있습니다.',
    steps: [
      '신뢰할 수 없는 XML에 대해 외부 엔티티·외부 DTD 접근을 비활성화하세요.',
      '사용 중인 파서의 보안 설정과 라이브러리 버전을 확인하세요.',
    ],
  },
  'CWE-918': {
    title: '입력한 주소로 서버가 대신 접속할 가능성',
    problem:
      '외부 입력 URL로 서버가 연결하는 패턴이 발견됐습니다. 접속 가능한 주소 범위가 제한되는지 확인해야 합니다.',
    impact:
      '주소를 제한하지 않으면 외부에서 직접 접근할 수 없는 내부 서비스로 서버가 대신 요청을 보낼 수 있습니다.',
    steps: [
      '접속 가능한 프로토콜·호스트·포트를 허용 목록으로 제한하세요.',
      'DNS 해석 결과와 리다이렉트 후 주소까지 확인하고 내부망 접근을 제한하세요.',
    ],
  },
}
const rules: Record<string, { cwe: string; reason: string }> = {
  'jdbc-sqli': {
    cwe: 'CWE-89',
    reason: 'executeQuery에 문자열을 결합한 SQL이 전달되는 패턴입니다.',
  },
  'mybatis-substitution': {
    cwe: 'CWE-89',
    reason:
      'MyBatis의 ${...} 치환이 발견됐습니다. 값 바인딩인 #{...}와 달리 문자열이 SQL에 직접 들어갈 수 있습니다.',
  },
  'prepared-sql-taint': {
    cwe: 'CWE-89',
    reason:
      '외부 입력에서 SQL 준비 호출로 이어지는 데이터 흐름이 탐지됐습니다. PreparedStatement를 쓰더라도 SQL 문장 자체에 입력을 결합했는지 확인해야 합니다.',
  },
  'raw-xss': { cwe: 'CWE-79', reason: '요청 파라미터를 응답 writer로 직접 출력하는 패턴입니다.' },
  'formatted-xss-taint': {
    cwe: 'CWE-79',
    reason: '외부 입력이 응답의 format 호출로 전달되는 데이터 흐름이 탐지됐습니다.',
  },
  'path-traversal': {
    cwe: 'CWE-22',
    reason: '요청 파라미터로 파일 경로를 만들어 읽는 패턴입니다.',
  },
  'file-input-taint': {
    cwe: 'CWE-22',
    reason: '외부 입력이 FileInputStream의 파일 경로로 전달되는 데이터 흐름이 탐지됐습니다.',
  },
  'command-injection': {
    cwe: 'CWE-78',
    reason: '요청 파라미터가 Runtime.exec에 전달되는 패턴입니다.',
  },
  'hardcoded-password': {
    cwe: 'CWE-798',
    reason: 'password 변수에 문자열 리터럴을 대입하는 패턴입니다.',
  },
  'fast-password-hash': {
    cwe: 'CWE-916',
    reason: 'MessageDigest에서 MD5 알고리즘을 선택하는 패턴입니다.',
  },
  'predictable-random': {
    cwe: 'CWE-330',
    reason: '보안 전용이 아닌 java.util.Random 생성 패턴입니다.',
  },
  'xml-external-entity': {
    cwe: 'CWE-611',
    reason: '요청 XML을 DocumentBuilder로 파싱하는 패턴입니다. 파서 설정을 별도로 확인해야 합니다.',
  },
  'untrusted-url': {
    cwe: 'CWE-918',
    reason: '요청 파라미터의 URL로 openConnection을 호출하는 패턴입니다.',
  },
}

export function findingHelp(finding: Row) {
  const rule = rules[String(finding.rule)]
  const cwe =
    (typeof finding.cwe === 'string' ? finding.cwe.match(/CWE-\d+/)?.[0] : undefined) ?? rule?.cwe
  const help = weaknesses[cwe ?? '']
  if (finding.kind === 'SCA')
    return {
      title: '사용 중인 라이브러리 버전과 보안 공지가 일치합니다',
      problem: `${String(finding.package ?? '라이브러리')} ${String(finding.version ?? '')} 버전이 조회한 보안 공지의 영향 범위에 해당합니다.`,
      impact:
        '해당 라이브러리의 취약한 기능을 실제로 사용한다면 서비스에 영향을 줄 수 있습니다. 버전 일치만으로 공격 성공이 확인된 것은 아닙니다.',
      steps: [
        '연결된 보안 공지에서 영향 조건과 수정된 버전을 확인하세요.',
        '영향을 받지 않는 유지보수 버전으로 업데이트하고 호환성과 회귀 테스트를 확인하세요.',
      ],
      reason: '패키지 이름과 버전을 보안 공지의 영향 범위와 대조한 결과입니다.',
      cwe: undefined,
    }
  return {
    ...(help ?? {
      title: '보안 검토가 필요한 코드 패턴',
      problem:
        '검사 규칙과 일치하는 코드가 발견됐습니다. 이 규칙에 대한 쉬운 설명이 아직 등록되지 않아 코드와 탐지 정보를 직접 확인해야 합니다.',
      impact: '현재 정보만으로 실제 영향이나 공격 가능성을 확정할 수 없습니다.',
      steps: ['문제가 표시된 줄과 주변 코드를 담당 개발자와 함께 검토하세요.'],
    }),
    reason: rule?.reason ?? '검사 도구가 보고한 패턴 일치 결과입니다.',
    cwe,
  }
}

export function reviewStatus(value: unknown) {
  if (value === 'ADVISORY_MATCH')
    return {
      label: '보안 공지와 버전 일치',
      detail:
        '사용 중인 버전이 공지의 영향 범위에 해당합니다. 실제 사용 조건을 추가로 확인해야 합니다.',
    }
  if (value === 'CANDIDATE')
    return {
      label: '의심 코드 발견 · 확인 필요',
      detail:
        '검사 규칙에 맞는 코드가 발견된 상태입니다. 실제 공격이 가능한지, 앞 단계에서 안전하게 처리하는지는 별도 확인이 필요합니다.',
    }
  if (value === 'REVIEW_REQUIRED')
    return {
      label: '담당자 확인 필요',
      detail:
        '자동 검토만으로 확정하지 않은 항목입니다. 입력 흐름과 실행 환경을 담당자가 확인해야 합니다.',
    }
  return {
    label: '검토 상태 확인 필요',
    detail: '이 결과에는 해석 가능한 검토 상태가 없습니다. 탐지 정보와 실제 코드를 확인해 주세요.',
  }
}

export const remediationLabels: Record<string, string> = {
  PARAMETERIZE: 'SQL 문장과 입력값을 분리해 매개변수로 바인딩하기',
  VALIDATE_INPUT: '허용할 입력 범위를 검증하고 사용 위치에 맞게 안전하게 처리하기',
  UPGRADE_DEPENDENCY: '보안 공지를 확인해 영향받지 않는 라이브러리 버전으로 업데이트하기',
  REVIEW_CONFIGURATION: '실제 사용 목적과 보안 설정을 담당자가 확인하기',
}
