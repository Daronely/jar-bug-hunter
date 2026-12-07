<div align="center">

# 🫙 Jar Bug Hunter

**Ten candidates. Five forks. Three merged pull requests. One honours roll.**

An agent skill + a zero-dependency toolkit that turns any coding agent into a
disciplined open-source bug hunter.

[![Website](https://img.shields.io/badge/website-hunter.jx3.ir-4ade80.svg)](https://hunter.jx3.ir/)
[![License: MIT](https://img.shields.io/badge/license-MIT-0b0b0f.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-0b0b0f.svg)](jarhunt/__main__.py)

</div>

---

## What it does

Give this repository's link to an AI agent and it learns the whole loop:

```
discover 10 candidates → rank by merge probability → cut to 5 or 3
   → fork → reproduce a real bug → fix + regression test → push a PR
   → sweep the inbox and answer every question → count merged PRs
   → write the honours roll into the profile README
```

The measure of success is **merged**, never "opened".

| Phase | Command | What happens |
| --- | --- | --- |
| 1 Discover | `jarhunt discover` | Mines Silent Stars, Good First Issue, Up For Grabs and GitHub search into one candidate list. |
| 2 Rank | `jarhunt rank` | Scores every candidate on seven signals and prints a merge probability in percent. |
| 3 Fork | `jarhunt fork` | Forks, clones, wires `upstream`, creates the fix branch. |
| 4–5 Hunt & fix | *by hand, with the agent* | Reproduce first, then the smallest correct fix plus a regression test. |
| 6 PR | `jarhunt pr open` | Opens the pull request from your fork's branch. |
| 7 Inbox | `jarhunt inbox` | Lists every thread where someone else had the last word, and marks the ones that need an answer. |
| 8 Honours | `jarhunt honors` | Counts merged PRs in other people's repos and writes the roll into your profile README. |

## Quick start

```bash
git clone https://github.com/Daronely/jar-bug-hunter
cd jar-bug-hunter

export GITHUB_TOKEN=ghp_...        # fine-grained: contents:write + pull_requests:write

python3 -m jarhunt discover --langs python,typescript,go --out candidates.json
python3 -m jarhunt rank     --in candidates.json --prefilter 30 --top 5 --out shortlist.json
python3 -m jarhunt report   --in shortlist.json --top 10 --out REPORT.md
```

No dependencies. Python 3.9+, standard library only. The full write-up lives at
[hunter.jx3.ir](https://hunter.jx3.ir/).

Then hand the repository (or just `AGENTS.md` + `SKILL.md`) to your agent and
let it work through phases 3 to 8.

## Files

| File | What it is |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | The boot file. Any agent that reads the repo starts here. |
| [`SKILL.md`](SKILL.md) | The full playbook — install it as a skill, or paste it into the chat. |
| [`PROMPT.md`](PROMPT.md) | A ready-to-paste prompt for a one-shot autonomous run. |
| [`docs/SCORING.md`](docs/SCORING.md) | The merge-probability model, weight by weight. |
| [`docs/SOURCES.md`](docs/SOURCES.md) | Every discovery source, and what it is good for. |
| [`docs/INBOX.md`](docs/INBOX.md) | How to triage and answer notifications. |
| [`docs/HONORS.md`](docs/HONORS.md) | The merged-PR roll and the profile README protocol. |
| [`jarhunt/`](jarhunt/) | The toolkit: `gh`, `discover`, `rank`, `fork`, `pr`, `inbox`, `honors`. |
| [`examples/REPORT.example.md`](examples/REPORT.example.md) | A real ranking produced by the tools. |

## Philosophy

- **One good merged PR beats ten ignored ones.**
- **No reproduction, no fix.**
- **No spam, no typo-farming, no unproven fixes — ever.**
- Stopping cleanly at a gate is a valid, expected outcome.

## راهنمای سریع (فارسی)

این ریپو یک **مهارتِ ایجنت + ابزار بدون وابستگی** است که هر هوش مصنوعیِ کدنویس را
به یک شکارچیِ منظمِ باگ در پروژه‌های متن‌باز تبدیل می‌کند.

چرخه‌ی کار:

1. **کشف** — با `jarhunt discover` سایت‌های معرفی ریپو (Silent Stars، Good First
   Issue، Up For Grabs) و خود گیت‌هاب را می‌گردد و ۱۰ پروژه‌ی پتانسیل‌دار پیدا
   می‌کند.
2. **رتبه‌بندی** — با `jarhunt rank` هر پروژه را با ۷ سیگنال امتیاز می‌دهد و
   **درصد احتمال مرج شدن PR** را چاپ می‌کند؛ بعد ۵ تا (یا ۳ تا) برتر انتخاب
   می‌شوند.
3. **فورک و شکار** — با `jarhunt fork` فورک می‌کند، باگ واقعی را اول بازتولید
   می‌کند، بعد کوچک‌ترین فیکس درست + تست رگرسیون می‌زند.
4. **پول‌ریکوست** — با `jarhunt pr open` PR را باز می‌کند.
5. **اینباکس** — با `jarhunt inbox` هر سوال و کامنتی که منتظر جواب است را لیست
   می‌کند تا ایجنت جواب بدهد.
6. **افتخارات** — با `jarhunt honors` PRهای مرج‌شده را می‌شمارد و لیستشان را
   داخل README پروفایل می‌نویسد.

توکن گیت‌هاب را فقط با دسترسی محدود (فقط فورک‌ها) بساز و هرگز داخل ریپو کامیتش
نکن.

## License

MIT © Amirali Ghoddousi ([Daronely](https://github.com/Daronely))
