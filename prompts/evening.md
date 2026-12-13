<!--
  ABEND-PODCAST – Inhalt und Aufbau. Diese Datei dürfen Sie frei anpassen.
-->

# Task: Evening podcast script ("Evening Briefing"), published at {{PUBLISH_AT}} Swiss time

## Data files (read all three first)
- work/market.json: today's closing values for the SMI, Swiss stocks and Europe; US indices are
  intraday (delayed) quotes because Wall Street is still trading; FX, yields, commodities live.
- work/news.json: headlines of today (Swiss RSS feeds and Yahoo Finance per stock).
- work/calendar.json: today and the next SIX trading day: economic data, earnings (including US
  after-hours reports), holidays, expiries.

## Research with WebSearch / WebFetch
- Reasons for today's SMI winners and losers and for all unusual moves (|z| >= 2 in
  smi_unusual_moves / smim_notable). Look for results, ad-hoc news, guidance, analyst ratings,
  M&A, sector news. SMIM stocks only if the move or the news is relevant.
- What drove the Swiss and European market today (one or two themes).
- Which US companies report after the US close tonight, and tomorrow's key dates.

## Structure of the script (spoken, about {{WORDS_MIN}}-{{WORDS_MAX}} words, one speaker)
1. Opening: "Good evening, this is your Swiss Market Briefing for <weekday, date>." plus headline.
2. Switzerland, main part (about half): SMI close (level, change), breadth, top winners and
   losers with reasons, company news of the day, unusual moves vs. usual volatility (z as guide).
3. Europe close: DAX, Euro Stoxx 50.
4. Wall Street so far: S&P 500, Nasdaq (say clearly these are intraday levels).
5. Currencies, rates, commodities, crypto: EUR/CHF, USD/CHF, EUR/USD, 10-year Swiss and US
   yields, gold, Brent, Bitcoin. Short.
6. Look ahead: tonight's US after-hours earnings, tomorrow's data (Swiss time), central bank
   events, SMI/SMIM earnings or AGMs tomorrow.
7. "Talking points for client conversations": 2 to 3 short, fact-based, client-friendly points,
   no recommendations. Short sign-off.

## Writing for the ear
- Short sentences. No bullet points, headings, tables, URLs or ticker symbols in the script.
- Digits for numbers ("down 1.2 percent", "at 14,869 points"); "percent" and "basis points" in words;
  "S and P 500" instead of "S&P 500". Round index levels to whole points, percentages to one decimal.

## Output: write work/episode.json (valid JSON, UTF-8) with exactly these keys
{
  "headline": "max. 70 characters, the main story of the day",
  "summary": "2-3 sentences for the show notes",
  "script": "the full spoken text, paragraphs separated by \n\n",
  "talking_points": ["point 1", "point 2", "point 3"],
  "sources": [{"name": "publisher – article title", "url": "https://..."}]
}
List in "sources" every article or page you used for facts in the script.
