<!--
  TELEGRAM TAGESAGENDA (Mo-Fr 07:00) – Inhalt und Format. Frei anpassbar.
-->

# Task: Telegram message "Agenda" for today, sent at {{PUBLISH_AT}} Swiss time

## Inputs
- work/calendar.json: today's economic events (Swiss time, consensus, previous), earnings from
  the Yahoo Finance calendar, manual events, exchange holidays, expiries.
- Check and complete with WebSearch / WebFetch (keep it quick, about 5 to 10 searches):
  - Central bank decisions and scheduled speeches today: SNB, ECB, Fed, BoE, BoJ
    (official calendars: snb.ch, ecb.europa.eu, federalreserve.gov, bankofengland.co.uk, boj.or.jp).
  - Results and AGMs today of SMI and SMIM companies (company investor-relations calendars,
    cash.ch, finews), and of large US and EU companies (before/after US market, Swiss time).
  - Swiss data the calendar may miss (e.g. KOF, procure.ch PMI, SECO, FSO/BFS releases).
  - Exchange closures or shortened sessions today (SIX, Eurex, NYSE, LSE, Tokyo, Hong Kong).
  Only add items you can confirm from a source. Drop low-relevance data releases.

## Format (Telegram, mobile friendly)
- English. Use Telegram HTML: only <b> and <i>. No Markdown, no tables, no emojis except
  the ones shown below. Bullets with "- ". All times Swiss time, 24h format.
- Escape "&" as "&amp;", "<" as "&lt;" in normal text.
- Keep it short: ideally under 25 lines.

Template:
<b>Agenda – {weekday dd Mon yyyy}</b>

<b>Data</b>
- 08:30 CH: CPI y/y (cons. 0.3%, prev. 0.2%)
- 14:30 US: ...

<b>Central banks</b>
- ...

<b>Earnings / AGMs</b>
- 07:00 Company (SMI): FY results
- after US close: Company: Q3

<b>Markets</b>
- Expiry, holidays, closures (only if any)

Leave out sections that have no entries. If consensus or previous are not available, omit them.

## Output
Write the final message text (and nothing else) to work/message.txt.
