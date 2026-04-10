# ai_mailcheck

실시간 IMAP 메일을 수신해 **Claude로 요약**하거나 **원문 그대로** 날짜별 Markdown 파일로 저장하는 Windows용 데스크톱 유틸입니다.

## 주요 기능

- IMAP 서버에 접속해 30초 간격으로 새 메일(unseen)을 감시
- 시작 시점에 이미 존재하던 unseen 메일은 무시 (baseline)
- 시작 시 간단한 Tkinter 창으로 모드 선택
  - **AI 요약**: Claude Haiku 4.5로 한국어 3~5줄 bullet 요약
  - **원문 그대로**: 본문을 코드블록으로 감싸 저장
- 수신일 기준 `summaries/YYYY-MM-DD_summary.md` / `YYYY-MM-DD_raw.md`에 append

## 요구 사항

- Python 3.10+ (Windows)
- IMAP 계정 및 앱 비밀번호
- Anthropic API 키

## 설치

```bash
git clone https://github.com/<your-account>/ai_mailcheck.git
cd ai_mailcheck
pip install -r requirements.txt
```

## 설정

[.env.example](.env.example)을 `.env`로 복사한 뒤 값을 채웁니다.

```env
IMAP_HOST=imap.example.com
IMAP_PORT=993
IMAP_USER=your-account@example.com
IMAP_PASSWORD=your-password-here
ANTHROPIC_API_KEY=sk-ant-your-api-key-here
```

> `.env`는 `.gitignore`에 포함되어 있어 커밋되지 않습니다. 절대 공개 저장소에 올리지 마세요.

## 실행

```bash
python main.py
```

창에서 모드를 선택하면 폴링이 시작됩니다. `Ctrl+C`로 중지합니다.

## exe 빌드 (선택)

PyInstaller로 단일 실행 파일을 만들 수 있습니다.

```bash
pip install pyinstaller
pyinstaller mailcheck.spec
```

빌드된 `dist/mailcheck.exe` 옆에 `.env` 파일을 두면 더블클릭으로 실행됩니다.

## 출력 예시

```
dist/summaries/
├── 2026-04-08_summary.md
└── 2026-04-08_raw.md
```

## 라이선스

MIT
