"""Transport receipts and public text previews for a single sandbox invocation."""
import json
import subprocess
import tempfile
import threading
import time


# Written by the sandbox after reading the complete assignment, before invoking Claude.
DELIVER = """set -e
umask 077
inbox=$(mktemp)
trap 'rm -f "$inbox"' EXIT
cat > "$inbox"
printf '%s\\n' '{"type":"onecrew_inbox_received"}'
"$@" < "$inbox"
"""


def preview_text(text):
    # Also suppress a partially received metadata header between stream chunks.
    head = text.split("ONECREW_TRACE", 1)[0]
    line = head.rsplit("\n", 1)[-1]
    if line.strip() and "ONECREW_TRACE".startswith(line.strip()):
        head = head[:-len(line)]
    return head.strip()[:4000]


def read_result(argv, *, data, timeout, on_sent, on_preview=None):
    last = None
    sent = False
    draft = ""
    published = ""
    next_write = 0
    expired = threading.Event()
    with tempfile.TemporaryFile() as prompt:
        prompt.write(data.encode())
        prompt.seek(0)
        with subprocess.Popen(argv, stdin=prompt, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as proc:
            def stop():
                expired.set()
                proc.kill()

            timer = threading.Timer(timeout, stop)
            timer.start()
            try:
                for line in proc.stdout:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    kind = row.get("type")
                    if kind == "onecrew_inbox_received" and not sent:
                        on_sent()
                        sent = True
                    elif kind == "result":
                        last = row
                    elif on_preview and kind == "stream_event":
                        event = row.get("event") or {}
                        delta = event.get("delta") or {}
                        if event.get("type") == "message_start":
                            draft = ""
                        if event.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
                            draft += delta["text"]
                            visible = preview_text(draft)
                            now = time.monotonic()
                            if visible and len(visible.strip("*# \n")) >= 6 and visible != published and now >= next_write:
                                on_preview(visible)
                                published = visible
                                next_write = now + 0.35
                code = proc.wait()
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
                timer.join()
    if expired.is_set():
        raise TimeoutError("Claude chưa hoàn tất trong thời gian được duyệt.")
    if last is None and not code:
        raise ValueError("Luồng Claude đã đóng trước khi có kết quả cuối.")
    if last and last.get("subtype") != "success":
        last["is_error"] = True
    return subprocess.CompletedProcess(argv, code, json.dumps(last) if last else "", "")
