"""에러 패턴 감지 모듈.

에러 로그 텍스트에서 에러 패턴을 감지하고 타임스탬프를 추출합니다.
"""

import re
from typing import Optional


def looks_like_error(text: str) -> bool:
    """텍스트가 에러 로그처럼 보이는지 판별한다.

    일반적인 에러 키워드를 기반으로 판별합니다.
    """
    t = (text or "").lower()
    patterns = [
        "critical",
        "exception",
        "traceback",
        "error",
        "fatal",
        "panic",
        " 500 ",
        "failed",
        "segfault",
        "oom",
    ]
    return any(p in t for p in patterns)


def extract_event_time(text: str) -> Optional[str]:
    """에러 로그에서 이벤트 시간을 YYYYMMDD-HHMMSS 형식으로 추출한다.

    지원 형식:
    - [2025-09-03T12:40:11.143303+09:00] (ISO 대괄호)
    - 2025-08-13 14:43 (일반 날짜)
    """
    # ISO 타임스탬프: [2025-09-03T12:40:11...]
    m1 = re.search(r"\[(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", text or "")
    if m1:
        ymd = m1.group(1).replace("-", "")
        hms = m1.group(2).replace(":", "")
        return f"{ymd}-{hms}"

    # 일반 날짜: 2025-08-13 14:43
    m2 = re.search(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})", text or "")
    if m2:
        ymd = m2.group(1).replace("-", "")
        hm = m2.group(2).replace(":", "")
        return f"{ymd}-{hm}00"

    return None
