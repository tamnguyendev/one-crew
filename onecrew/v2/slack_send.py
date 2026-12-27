"""slack_send: one HTTPS request at a time to the Slack Web API, with a fixed text for every failure.

Same shape as decision_client_core: no redirect is followed, 15 seconds, at most 65537 bytes read. The token is only in the Authorization header: never in
the address, a message, an exception or a repr. post() never sends twice; SendError.unknown_outcome says whether the message may have arrived."""
import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from ..ledger import LedgerError

BASE_URL = 'https://slack.com/api/'
TIMEOUT = 15
READ_LIMIT = 65537
REPLIES_LIMIT = 4194305                   # a page of thread messages is far longer than the answer to a post
CODES = frozenset({'invalid_auth', 'not_authed', 'token_revoked', 'channel_not_found', 'not_in_channel', 'is_archived', 'missing_scope',
                   'user_not_found', 'cannot_dm_bot', 'ratelimited', 'account_inactive', 'restricted_action', 'message_not_found', 'cant_update_message', 'edit_window_closed', 'thread_not_found',
                   'msg_too_long', 'invalid_ts', 'already_pinned', 'no_pin'})
METHOD = re.compile(r'[A-Za-z]+(?:\.[A-Za-z]+)*')


class SendError(LedgerError):
    """A fixed text. unknown_outcome: the request went out and the network or the clock ended it, so the message may or may not have arrived."""

    def __init__(self, message, unknown_outcome=False, unsent=False):
        super().__init__(message)
        self.unknown_outcome, self.unsent = unknown_outcome, unsent


class RateLimited(SendError):
    def __init__(self, retry_after):
        super().__init__('Slack yêu cầu chờ rồi gửi lại')
        self.retry_after = retry_after


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None             # the 3xx then reaches the caller as an HTTPError, which is refused with a fixed text


class _Opening:
    def connect(self):
        try: super().connect()
        except OSError as error:
            error.unsent = True     # nothing was sent
            raise


class _Http(_Opening, http.client.HTTPConnection): pass
class _Https(_Opening, http.client.HTTPSConnection): pass


class Opening(urllib.request.HTTPHandler, urllib.request.HTTPSHandler):
    def http_open(self, request): return self.do_open(_Http, request)
    def https_open(self, request): return self.do_open(_Https, request)


class SlackClient:
    def __init__(self, token, base_url=BASE_URL, opener=None):
        if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or ' ' in token:
            raise SendError('Token Slack không dùng được')
        self._token = token
        self._base = base_url if base_url.endswith('/') else base_url + '/'
        self._opener = opener if opener is not None else urllib.request.build_opener(NoRedirect, Opening)

    def __repr__(self):
        return 'SlackClient()'

    def call(self, method, payload, query=False):
        """POST the JSON payload to <base>/<method> once (query: GET with the payload in the address, for a reading method that takes no JSON); the decoded
        answer when Slack says ok, else a fixed SendError."""
        if not isinstance(method, str) or METHOD.fullmatch(method) is None: raise SendError('Tên lệnh Slack không đúng')
        headers = {'Content-Type': 'application/json; charset=utf-8', 'Authorization': 'Bearer ' + self._token}
        if query:
            request = urllib.request.Request(self._base + method + '?' + urllib.parse.urlencode(payload), method='GET', headers=headers)
        else:
            body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            request = urllib.request.Request(self._base + method, data=body, method='POST', headers=headers)
        limit = REPLIES_LIMIT if query else READ_LIMIT
        try:
            with self._opener.open(request, timeout=TIMEOUT) as response:
                raw = response.read(limit)
        except urllib.error.HTTPError as error:
            raise self._failure(error) from None
        except Exception as error:             # noqa: BLE001 - the network ended it: the text is fixed, the cause is not repeated
            raise SendError('Không nối được Slack', True, getattr(getattr(error, 'reason', None), 'unsent', False)) from None
        return self._answer(raw, limit)

    @staticmethod
    def _failure(error):
        if error.code == 429:
            try:
                wait = int(error.headers.get('Retry-After', '30'))
            except (TypeError, ValueError, AttributeError):
                wait = 30
            return RateLimited(max(1, min(3600, wait)))
        if 300 <= error.code < 400: return SendError('Slack chuyển hướng yêu cầu, đã từ chối')
        return SendError('Slack trả lời không như mong đợi', error.code >= 500)

    def _answer(self, raw, limit=READ_LIMIT):
        if isinstance(raw, str): raw = raw.encode('utf-8')
        try:
            if not isinstance(raw, bytes) or len(raw) >= limit or self._token.encode('utf-8') in raw: raise ValueError()
            result = json.loads(raw)
            if not isinstance(result, dict): raise ValueError()
        except (ValueError, RecursionError):
            raise SendError('Slack trả lời không đọc được', True) from None
        if result.get('ok') is True: return result
        code = result.get('error')
        if isinstance(code, str) and code in CODES: raise SendError(f'Slack không nhận (mã lỗi {code})')
        if code in ('internal_error', 'fatal_error'): raise SendError('Slack báo lỗi máy chủ', True)     # it may have taken the message first
        raise SendError('Slack trả lỗi không nhận ra')


CHANNEL_ID = re.compile(r'[A-Z0-9]{2,20}')
STAMP = re.compile(r'[0-9]{1,12}\.[0-9]{1,12}')


def open_dm(client, user_id):
    channel = client.call('conversations.open', {'users': user_id}).get('channel')
    found = channel.get('id') if isinstance(channel, dict) else None
    if not isinstance(found, str) or CHANNEL_ID.fullmatch(found) is None: raise SendError('Slack trả lời không đọc được')
    return found


def update(client, channel, ts, text):
    """chat.update: the text of an earlier message of ours, changed in place (the name and the picture stay)."""
    client.call('chat.update', {'channel': channel, 'ts': ts, 'text': text})


def post(client, channel, text, thread_ts=None, username=None, icon_emoji=None):
    body = {'channel': channel, 'text': text, 'unfurl_links': False, 'unfurl_media': False}
    for key, value in (('thread_ts', thread_ts), ('username', username), ('icon_emoji', icon_emoji)):
        if value is not None: body[key] = value
    sent = client.call('chat.postMessage', body).get('ts')
    if not isinstance(sent, str) or STAMP.fullmatch(sent) is None: raise SendError('Slack trả lời không đọc được', True)
    return sent


def pin(client, channel, ts):
    """pins.add: pin one message of ours (needs the pins:write scope; a refusal is a SendError with its fixed code)."""
    client.call('pins.add', {'channel': channel, 'timestamp': ts})


def unpin(client, channel, ts):
    """pins.remove: take the pin off one message of ours."""
    client.call('pins.remove', {'channel': channel, 'timestamp': ts})


def replies(client, channel, ts, oldest, pages):
    """conversations.replies: the messages of the thread `ts` after `oldest` (Slack adds the head message), at most `pages` pages of 100.
    Needs channels:history or groups:history."""
    found, cursor = [], None
    for _ in range(pages):
        asked = {'channel': channel, 'ts': ts, 'oldest': oldest, 'limit': 100}
        if cursor: asked['cursor'] = cursor
        answer = client.call('conversations.replies', asked, query=True)
        messages, more = answer.get('messages'), answer.get('response_metadata')
        if not isinstance(messages, list): raise SendError('Slack trả lời không đọc được', True)
        found += [message for message in messages if isinstance(message, dict)]
        cursor = more.get('next_cursor') if isinstance(more, dict) else None
        if not answer.get('has_more') or not cursor: break
    return found


def revoke(client):
    """auth.revoke: True only when Slack says the token no longer works."""
    return client.call('auth.revoke', {}).get('revoked') is True
