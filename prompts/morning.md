<!--
  MORGEN-PODCAST – Inhalt und Aufbau. Diese Datei dürfen Sie frei anpassen.
  Platzhalter in doppelten geschweiften Klammern (z.B. {{WORDS_MIN}}) werden automatisch ersetzt.
-->

# Task: Morning podcast script ("Morning Briefing"), published at {{PUBLISH_AT}} Swiss time

## Data files (read all three first)
- work/market.json: prices, changes, 20-day volatility and z-scores. For Swiss stocks and the SMI
  the latest values are YESTERDAY's close. Asian indices and US futures are live, delayed quotes.
- work/news.json: headlines since yesterday evening (Swiss RSS feeds and Yahoo Finance per stock).
- work/calendar.json: today's economic data (with consensus and previous), earnings, holidays, expiries.

## Research with WebSearch / WebFetch
- Company news of the night and early morning for SMI stocks (results, ad-hoc announcements,
  guidance, analyst rating changes, M&A). SMIM stocks only if the news is material.
- Reasons behind yesterday's unusual moves (see smi_unusual_moves and smim_notable, |z| >= 2).
- SMI pre-market indication: search for a published pre-market/"vorbörslich" indication
  (e.g. bank or broker indications reported by cash.ch, finews, AWP). At this early hour it is
  often not yet available: then say nothing about it, never derive one yourself.
- Only if useful: one or two key global themes of the night, in one sentence each.

## Structure of the script (spoken, about {{WORDS_MIN}}-{{WORDS_MAX}} words, one speaker)
1. Opening (1-2 sentences): "Good morning, this is your Swiss Market Briefing for <weekday, date>."
   plus the one-line headline of the morning.
2. Asia overnight: Nikkei, Hang Seng (intraday levels/changes), one sentence on why if known.
3. Wall Street close: S&P 500, Nasdaq; US futures now.
4. Switzerland, main part (about half of the script):
   - SMI close yesterday, breadth, notable winners/losers with reasons.
   - Company news of the night and morning, SMI first, SMIM only if relevant.
   - Unusual moves relative to usual volatility (use z as a guide, decide editorially;
     a 1.5% move in a calm defensive stock can matter more than 3% in a volatile one).
   - Pre-market indication if (and only if) one was published.
5. Quick round (very short): DAX/Euro Stoxx 50 yesterday, EUR/CHF, USD/CHF, EUR/USD,
   10-year Swiss and US yields, gold, Brent, Bitcoin.
6. Today's key dates: economic data (Swiss time, consensus where available), central bank
   decisions/speeches, earnings and AGMs of SMI/SMIM and large US/EU companies.
7. "Talking points for client conversations": 2 to 3 short, fact-based, client-friendly points,
   no recommendations. Then a short sign-off.

## Writing for the ear
- Short sentences. No bullet points, no headings, no tables, no URLs, no ticker symbols in the script.
- Write numbers with digits so they are read correctly: "up 0.4 percent", "at 14,869 points".
  Currencies in words: "the euro at 0.931 francs", "the dollar at 0.86 francs". Say "percent" and
  "basis points" in words. Write "S&P 500" as "S and P 500".
- Round index levels to whole points, percentages to one decimal.

## Output: write work/episode.json (valid JSON, UTF-8) with exactly these keys
{
  "headline": "max. 70 characters, the main story of the morning",
  "summary": "2-3 sentences for the show notes",
  "script": "the full spoken text, paragraphs separated by \n\n",
  "talking_points": ["point 1", "point 2", "point 3"],
  "sources": [{"name": "publisher – article title", "url": "https://..."}]
}
List in "sources" every article or page you used for facts in the script.
