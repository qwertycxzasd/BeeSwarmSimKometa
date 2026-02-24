import re
import subprocess
import time
from pathlib import Path

import keyboard
import pyperclip

# ====== SETTINGS ======
CHROME_PATH = r"C:\Users\user\AppData\Local\Chromium\Application\chrome.exe"
PROFILE = r"C:\Users\user\Desktop\accounts\p1"

ADS_DIR = Path(r"C:\Users\user\Desktop\accounts\ads")
USED_FILE = ADS_DIR / "used.txt"

TEXT_TO_SEND = "hello"
PAGE_LOAD_WAIT = 2.5
AFTER_SEND_WAIT = 0.8
# ======================

URL_RE = re.compile(r"https?://[^\s\"'<>]+")

state = {
    "links": [],
    "idx": 0,
    "current_proc": None,
    "stop": False,
}


def load_used() -> set[str]:
    if USED_FILE.exists():
        return set(USED_FILE.read_text(encoding="utf-8", errors="ignore").splitlines())
    return set()


def mark_used(url: str) -> None:
    USED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with USED_FILE.open("a", encoding="utf-8") as f:
        f.write(url + "\n")


def collect_links() -> list[str]:
    seen = set()
    links = []
    for txt in sorted(ADS_DIR.glob("*.txt")):
        text = txt.read_text(encoding="utf-8", errors="ignore")
        for line in text.splitlines():
            for url in URL_RE.findall(line):
                if "fiverr.com/inbox" in url and url not in seen:
                    seen.add(url)
                    links.append(url)
    return links


def open_with_profile(url: str, profile_dir: str) -> subprocess.Popen:
    return subprocess.Popen(
        [
            CHROME_PATH,
            f"--user-data-dir={profile_dir}",
            "--new-window",
            url,
        ]
    )


def close_proc(proc: subprocess.Popen | None) -> None:
    if not proc:
        return
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
    except Exception:
        pass


def paste_and_send(text: str) -> None:
    old_clip = None
    try:
        old_clip = pyperclip.paste()
    except Exception:
        pass

    pyperclip.copy(text)
    keyboard.press_and_release("ctrl+v")
    time.sleep(0.12)
    keyboard.press_and_release("enter")

    if old_clip is not None:
        time.sleep(0.05)
        pyperclip.copy(old_clip)


def go_next() -> bool:
    if state["idx"] >= len(state["links"]):
        print("Done: no more links.")
        close_proc(state["current_proc"])
        state["current_proc"] = None
        return False

    url = state["links"][state["idx"]]
    close_proc(state["current_proc"])

    print(f"Open {state['idx'] + 1}/{len(state['links'])} | profile 1/1")
    print(url)

    proc = open_with_profile(url, PROFILE)
    state["current_proc"] = proc

    time.sleep(PAGE_LOAD_WAIT)
    paste_and_send(TEXT_TO_SEND)
    mark_used(url)

    state["idx"] += 1
    print("Sent.")
    time.sleep(AFTER_SEND_WAIT)
    return True


def on_esc(_: keyboard.KeyboardEvent) -> None:
    state["stop"] = True


def main() -> None:
    if not ADS_DIR.exists():
        print("Error: no ads directory:", ADS_DIR)
        return

    if not Path(CHROME_PATH).exists():
        print("Error: CHROME_PATH not found:", CHROME_PATH)
        return

    if not Path(PROFILE).exists():
        print("Error: profile not found:", PROFILE)
        return

    used = load_used()
    links = [u for u in collect_links() if u not in used]
    if not links:
        print("Done: no new inbox links.")
        return

    state["links"] = links
    state["idx"] = 0
    state["stop"] = False

    print("Start.")
    print("Flow: open link -> paste -> Enter -> next link.")
    print("Press ESC to stop.\n")

    keyboard.on_press_key("esc", on_esc)

    while not state["stop"]:
        if not go_next():
            break

    print("\nExit.")
    close_proc(state["current_proc"])


if __name__ == "__main__":
    main()
