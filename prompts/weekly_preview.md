<!--
  TELEGRAM WOCHENVORSCHAU (Sonntag 19:00) – Inhalt und Format. Frei anpassbar.
-->

# Task: Telegram message "Week ahead" for {{WEEK_FROM}} to {{WEEK_TO}}, sent Sunday {{PUBLISH_AT}}

## Inputs
- work/calendar.json: the coming week's economic events (Swiss time, consensus, previous),
  earnings from the Yahoo Finance calendar, manual events, exchange holidays, expiries.
- Check and complete with WebSearch / WebFetch (about 8 to 15 searches):
  - Central bank decisions and important speeches this week: SNB, ECB, Fed, BoE, BoJ
    (official calendars: snb.ch, ecb.europa.eu, federalreserve.gov, bankofengland.co.uk, boj.or.jp).
  - Results and AGMs of SMI and SMIM companies, and large US and EU companies this week.
  - Swiss data the calendar may miss (KOF, procure.ch PMI, SECO, FSO/BFS).
  - Exchange holidays and closures (SIX, Eurex, NYSE, LSE, Tokyo, Hong Kong).
  Only add items you can confirm from a source.

## Format (Telegram, mobile friendly)
- English. Telegram HTML with only <b> and <i>. Bullets with "- ". Swiss time, 24h.
- Escape "&" as "&amp;", "<" as "&lt;" in normal text.
- First a block with the 3 to 5 most important events of the week, then the days.

Template:
<b>Week ahead – {dd Mon} to {dd Mon yyyy}</b>

<b>Key events</b>
- Thu 09:30: SNB monetary policy assessment
- ...

<b>Monday dd Mon</b>
- 10:00 EZ: ... (cons. ..., prev. ...)
- Earnings: Company (SMI)

<b>Tuesday dd Mon</b>
- ...

<i>All times Swiss time.</i>

Keep each day compact (max. about 8 lines). Leave out low-relevance data.
If consensus or previous are not available, omit them.

## Output
Write the final message text (and nothing else) to work/message.txt.
