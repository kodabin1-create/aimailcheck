"""
실시간 IMAP 메일 수신 → (AI 요약 또는 원문 그대로) → Markdown 저장
"""
import os
import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from imap_tools import MailBox, AND
from anthropic import Anthropic

load_dotenv()

IMAP_HOST = os.environ["IMAP_HOST"]
IMAP_PORT = int(os.environ.get("IMAP_PORT", "993"))
IMAP_USER = os.environ["IMAP_USER"]
IMAP_PASSWORD = os.environ["IMAP_PASSWORD"]

# PyInstaller onefile에서는 __file__이 임시 추출 폴더라 exe 옆 경로가 필요
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent
SUMMARIES_DIR = BASE_DIR / "summaries"
SUMMARIES_DIR.mkdir(exist_ok=True)

# .env도 exe 옆에서 다시 로드 (load_dotenv()는 cwd 기준이라 더블클릭 시 못 찾을 수 있음)
load_dotenv(BASE_DIR / ".env")

client = Anthropic()


def summarize(subject: str, sender: str, body: str) -> str:
    """Claude로 메일 본문을 한국어로 요약."""
    body = (body or "").strip()
    if len(body) > 8000:
        body = body[:8000] + "\n...(생략)"

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=400,
        messages=[
            {
                "role": "user",
                "content": (
                    "다음 이메일을 한국어로 3~5줄 bullet로 요약해줘. "
                    "핵심 요청사항/마감일/금액 등 행동이 필요한 정보가 있으면 강조해.\n\n"
                    f"발신자: {sender}\n제목: {subject}\n\n본문:\n{body}"
                ),
            }
        ],
    )
    return msg.content[0].text.strip()


def append_to_markdown(
    mode: str, received: datetime, sender: str, subject: str, content: str
) -> Path:
    """수신일 기준 .md 파일에 한 건 append. mode: 'summary' 또는 'raw'."""
    date_str = received.strftime("%Y-%m-%d")
    if mode == "summary":
        md_path = SUMMARIES_DIR / f"{date_str}_summary.md"
        title = f"# 메일 요약 - {date_str}\n\n"
    else:
        md_path = SUMMARIES_DIR / f"{date_str}_raw.md"
        title = f"# 메일 원문 - {date_str}\n\n"

    new_file = not md_path.exists()
    with md_path.open("a", encoding="utf-8") as f:
        if new_file:
            f.write(title)
        f.write(f"## {received.strftime('%H:%M')} | {subject}\n")
        f.write(f"- **From:** {sender}\n\n")
        f.write(f"{content}\n\n---\n\n")
    return md_path


def process_message(msg, mode: str) -> None:
    received = msg.date or datetime.now()
    sender = msg.from_ or "(unknown)"
    subject = msg.subject or "(제목 없음)"
    body = msg.text or msg.html or ""

    print(f"[{received:%H:%M}] {sender} | {subject}")
    if mode == "summary":
        try:
            content = summarize(subject, sender, body)
        except Exception as e:
            content = f"_요약 실패: {e}_"
    else:
        # 원문 그대로 — 마크다운 코드블록으로 감싸 포맷 깨짐 방지
        content = f"```\n{body.strip()}\n```"

    path = append_to_markdown(mode, received, sender, subject, content)
    print(f"  → 저장: {path.name}")


def choose_mode() -> str:
    """시작 시 GUI로 모드 선택. 'summary' 또는 'raw' 반환. 창을 닫으면 None."""
    selected = {"mode": None}

    root = tk.Tk()
    root.title("메일 처리 모드 선택")
    root.geometry("360x200")
    root.resizable(False, False)

    label = tk.Label(
        root,
        text="메일을 어떻게 저장할까요?",
        font=("맑은 고딕", 12, "bold"),
        pady=20,
    )
    label.pack()

    def pick(mode: str) -> None:
        selected["mode"] = mode
        root.destroy()

    btn1 = tk.Button(
        root,
        text="1. AI 요약하기",
        width=25,
        height=2,
        font=("맑은 고딕", 10),
        command=lambda: pick("summary"),
    )
    btn1.pack(pady=5)

    btn2 = tk.Button(
        root,
        text="2. 그대로 저장하기",
        width=25,
        height=2,
        font=("맑은 고딕", 10),
        command=lambda: pick("raw"),
    )
    btn2.pack(pady=5)

    root.eval("tk::PlaceWindow . center")
    root.mainloop()
    return selected["mode"]


def _connect():
    return MailBox(IMAP_HOST, port=IMAP_PORT).login(
        IMAP_USER, IMAP_PASSWORD, initial_folder="INBOX"
    )


def run() -> None:
    mode = choose_mode()
    if mode is None:
        print("모드가 선택되지 않아 종료합니다.")
        return
    mode_label = "AI 요약" if mode == "summary" else "원문 그대로"
    print(f"선택된 모드: {mode_label}")
    print(f"Connecting to {IMAP_HOST}:{IMAP_PORT} as {IMAP_USER} ...")

    # 시작 시점에 이미 받은편지함에 있던 unseen 메일은 무시 (baseline)
    try:
        with _connect() as mailbox:
            seen_uids = {m.uid for m in mailbox.fetch(AND(seen=False), mark_seen=False, headers_only=True)}
        print(f"연결 성공. 폴링 모드(30초 간격)로 새 메일을 감시합니다... (Ctrl+C 중지)")
        print(f"시작 시점 unseen {len(seen_uids)}건은 무시합니다.")
    except KeyboardInterrupt:
        print("\n중지됨.")
        return
    except Exception as e:
        print(f"초기 연결 실패: {e}")
        return

    while True:
        try:
            with _connect() as mailbox:
                for msg in mailbox.fetch(AND(seen=False), mark_seen=True):
                    if msg.uid in seen_uids:
                        continue
                    seen_uids.add(msg.uid)
                    process_message(msg, mode)
        except KeyboardInterrupt:
            print("\n중지됨.")
            return
        except Exception as e:
            print(f"폴링 오류: {e}. 30초 후 재시도합니다.")

        try:
            time.sleep(30)
        except KeyboardInterrupt:
            print("\n중지됨.")
            return


if __name__ == "__main__":
    run()
