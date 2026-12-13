<!--
  TELEGRAM ZAHLEN-FLASH (ca. 07:15) – frisch publizierte Zahlen von SMI/SMIM-Firmen. Frei anpassbar.
-->

# Task: short Telegram "Results flash" about results published this morning

Companies expected to report today (from the calendar): {{COMPANIES}}
(See also work/flash_candidates.json.)

## What to do
- For each company: open its investor-relations / media release page or a free news source
  (cash.ch, finews.ch, AWP via cash.ch, company website) and check whether results or an ad-hoc
  announcement were published TODAY ({{DATE_ISO}}), typically at 06:30 or 07:00 Swiss time.
- Also check briefly whether any other SMI company published material ad-hoc news this morning.
- Only use what is published. Compare with analyst consensus only if a source states the consensus.
- If a pre-market indication for the stock is already published, add it; otherwise leave it out.

## Format (Telegram HTML, only <b> and <i>, bullets "- ", short)
<b>Results flash – {dd Mon}</b>

<b>Company</b> (SMI)
- Sales CHF x bn (+y% organic); vs. consensus if known
- Core EPS / margin: ...
- Guidance: confirmed / raised / lowered ...
- Pre-market: ... (only if published)

Maximum about 6 lines per company. Neutral wording, no recommendations.

## Output
Write the message to work/message.txt.
If nothing has been published yet, write exactly: NONE
