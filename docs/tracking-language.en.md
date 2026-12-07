<a id="trang-theo-dõi-hai-thứ-tiếng-english--tiếng-việt"></a>

# Using the tracking page in English and Vietnamese

<a id="trang-chọn-ngôn-ngữ-thế-nào"></a>

## How to choose language
Each view (`/`, `/overview`, `/sessions`, `/direction`, error page, and `/api/...`) derives the language from the first source with the correct value `vi` or `en`:

1. `lang=` of the address;
2. browser cookies `onecrew-lang`;
3. `"lang"` in the `<state root>/tracking.json` of the ledger (re-read on each request);
4. If nothing is selected, English is used (including for old ledgers not yet selected).

Other values (including `EN` or empty) are considered null and never reprinted to the page. Open the page without asking.

<a id="đổi-ngôn-ngữ-trên-trang"></a>

## Change language on the page
At the top of every page there is `English · Tiếng Việt`: two links to the correct address being viewed with `lang=en` or `lang=vi`, keeping the other parameter and the section `#...`.

When address has `lang=vi` or `lang=en`, the page records cookies `onecrew-lang` (`Path=/; Max-Age=31536000; SameSite=Strict`); if not, do not record. Cookies are written by the page script, the server does not record anything and still only receives GET. Cookies are shared for all tracking pages on this machine (all windows) in that browser.

<a id="liên-kết-giữ-ngôn-ngữ-thế-nào"></a>

## How linking keeps language
- Addresses with `lang=en`: all links and calls `/api/` of the page bearing `lang=en`.
- Address has `lang=vi`: language is remembered by cookies. The link of the page built by the server only brings `lang=vi` when it is removed, the page is no longer in Vietnamese (cookies and `tracking.json` not for Vietnamese).
- Address without `lang`: link does not carry `lang`, to click on the link does not become an option.

<a id="chọn-khi-cài-đặt"></a>

## Select when installing
- `onecrew init --lang en|vi` save `"lang"` to `<state root>/tracking.json`, keep all other keys.
- Interactive init without `--lang` or `--yes` prompts for English or Vietnamese. Enter keeps the previous choice. A ledger without a choice defaults to English.
- Without an explicit language, unattended init skips the language prompt and leaves the saved preference alone. Other init operations still run.
- If `tracking.json` is damaged, leave it in place. Initialization reports the problem.

A language-only configuration does not set the dashboard port. The normal port selection still applies.

<a id="không-đổi"></a>

## No changes
- Command line (`onecrew track list`, `show`, `evidence`, `--json`) is still in Vietnamese as before.
- The text for `init`, `doctor`, `owner` follows `ONECREW_LANG` (`messages.py`); `ONECREW_LANG` does not affect the page, and the ledger's `"lang"` does not affect that text.
- The JSON key and the code values (status, kind, tone, state, etc.) are the same in both languages.

<a id="chữ-nào-không-dịch"></a>

## Text that stays in its original language
Writers do not translate: title, objective, question and choice of host, task sentence, plan name, project name. Free sentences written by other program also do not translate: checker output end line, reviewer, reason for stopping, hook sentence. The fixed labels put by other modules on the page (`owner_results`, `session_observe`, receipt sentence beginning of `report`, `finding_blocker`) are translated at the tracking page level; those modules remain unchanged.

<a id="bảng-chữ-tracking_text"></a>

## Alphabet `tracking_text`
`onecrew/v2/tracking_text.py` is the alphabet of the tracking page:

- The key is in Vietnamese correctly written in the code; `t(khóa)` returns the key itself, unless the language of the view is `en`.
- `PY`: Python-made text (possibly with a placeholder `{tên}`). `PAGE`: markup, style, and script fragments; English version replaces all fragments in a single pass, longest fragment first.
- Server set language for each request (`use`); in addition to the default server Vietnamese.

Add new text on the page: write Vietnamese as usual, wrap `t(...)` if Python builds (then add `PY`), or add fragments to `PAGE` if it is in trang/script. Change a Vietnamese text, change the key. `tests/test_trangen.py` detect Vietnamese text left on English pages. Test build pages on the clipboard that compares Vietnamese text called `keep_vietnamese(<sổ tạm>)` (`tests/ngonngu_vi.py`).

<a id="khối-lang-choice"></a>

## `lang-choice` block
The language changer and cookie script are in the `<!--lang-choice-->…<!--/lang-choice-->` (HTML) or `/*lang-choice*/…/*/lang-choice*/` (JS blocks).
