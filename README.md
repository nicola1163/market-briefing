# Swiss Market Briefing – automatische Marktbriefings

Dieses Projekt erstellt automatisch und kostenlos:

| Ausgabe | Wann (Schweizer Zeit) | Wo |
|---|---|---|
| Morgen-Podcast (ca. 5 Min., Englisch) | Mo–Fr 07:00 | Apple Podcasts (privater Feed) |
| Abend-Podcast (ca. 5 Min., Englisch) | Mo–Fr 19:00 | Apple Podcasts |
| Tagesagenda | Mo–Fr 07:00 | Telegram |
| Wochenvorschau | So 19:00 | Telegram |
| Zahlen-Flash (nur an Tagen mit SMI/SMIM-Zahlen) | Mo–Fr ca. 07:15–07:30 | Telegram |
| Warnung, wenn etwas schiefgeht | sofort | Telegram |

An SIX-Feiertagen gibt es keine Podcasts. Die Tagesagenda meldet dann kurz, dass die Börse geschlossen ist.

---

## Inhalt

1. [So funktioniert es](#1-so-funktioniert-es)
2. [Ordnerstruktur](#2-ordnerstruktur)
3. [Checkliste: Konten und Schlüssel](#3-checkliste-konten-und-schlüssel)
4. [Einrichtung Schritt für Schritt](#4-einrichtung-schritt-für-schritt)
5. [Testen, bevor die Zeitpläne aktiv werden](#5-testen-bevor-die-zeitpläne-aktiv-werden)
6. [Zeitpläne einschalten](#6-zeitpläne-einschalten)
7. [Anpassungen (Stimme, Länge, Märkte, Inhalte, Zeiten)](#7-anpassungen)
8. [Manuell auslösen](#8-manuell-auslösen)
9. [Fehlerbehebung](#9-fehlerbehebung)
10. [Grenzen und Hinweise](#10-grenzen-und-hinweise)

---

## 1. So funktioniert es

```
             GitHub Actions (Cron, kostenlos)
                          │
   ┌──────────────────────┼─────────────────────────────┐
   │ 1. Daten sammeln (Python)                          │
   │    - Kurse: yfinance (SMI, SMIM, Indizes, Devisen, │
   │      Rohstoffe, Bitcoin, US-Rendite)               │
   │    - Rendite Eidgenossen 10J: CNBC-Kursseite        │
   │    - 20-Tage-Volatilität und z-Wert je Titel       │
   │    - News: RSS (finews, cash.ch, NZZ, Yahoo/Titel) │
   │    - Kalender: Forex Factory, Earnings (yfinance), │
   │      SIX-Feiertage, Verfalltage, eigene Termine    │
   │                                                    │
   │ 2. Claude Code (Ihr Abo) liest die Daten, recher-  │
   │    chiert im Web nach Gründen und News und         │
   │    schreibt Skript bzw. Telegram-Nachricht         │
   │    (Anweisungen aus dem Ordner prompts/)           │
   │                                                    │
   │ 3. Podcast: edge-tts macht daraus eine MP3         │
   │ 4. Warten bis 07:00 bzw. 19:00                     │
   │ 5. Veröffentlichen                                 │
   └──────────┬───────────────────────────┬─────────────┘
              │                           │
   MP3 → GitHub Release         Telegram-Bot → Ihr Handy
   Feed → GitHub Pages (feed.xml)
              │
        Apple Podcasts
```

**Pünktlichkeit:** GitHub startet geplante Abläufe oft 5–20 Minuten zu spät. Darum startet der
Morgen-Podcast schon um 06:10 und wartet nach getaner Arbeit bis 07:00. Um 06:35 gibt es einen
Reservelauf. Fällt der erste Lauf aus, übernimmt der zweite. Hat der erste schon geliefert, beendet
sich der zweite sofort.

**Sommer- und Winterzeit:** GitHub rechnet in UTC. Jede Startzeit steht darum zweimal in der
Workflow-Datei (Winter und Sommer). Das Programm prüft bei jedem Start, welche Zeile gerade gilt.
Bei der anderen beendet es sich sofort. Sie müssen bei der Zeitumstellung nichts tun.

**Zahlen-Flash um ca. 07:15:** Viele Schweizer Firmen publizieren Zahlen um 07:00. Dann ist der
Morgen-Podcast schon fertig. Darum prüft das System um 07:08, ob laut Kalender eine SMI- oder
SMIM-Firma heute Zahlen bringt. Nur dann sucht Claude die Medienmitteilung und schickt eine
Kurzinfo per Telegram (Kennzahlen, Guidance, falls publiziert Konsens und vorbörsliche Indikation).
Gibt es keine Zahlen, passiert nichts und es wird keine Claude-Nutzung verbraucht. Wegen der
GitHub-Verzögerung kommt der Flash meist zwischen 07:15 und 07:30.

**Qualitätsregeln** (in `prompts/_rules.md` fest verankert): Zahlen nur aus abgerufenen Daten,
fehlende Werte werden weggelassen, Quellen in den Shownotes, neutraler Ton, keine Anlageempfehlungen.
Zusätzlich vergleicht das Programm jede Zahl im Skript mit den gesammelten Daten. Was es dort nicht
findet (z.B. Umsatzzahlen aus einer Medienmitteilung), steht in der Zusammenfassung des Laufs auf
GitHub unter «Figures to double-check».

---

## 2. Ordnerstruktur

```
market-briefing/
├── README.md                  ← diese Anleitung
├── requirements.txt           ← Python-Pakete
├── config/                    ← IHRE EINSTELLUNGEN
│   ├── settings.yaml          ← Stimme, Länge, Zeiten, Claude-Modell, Flash ein/aus
│   ├── markets.yaml           ← SMI/SMIM-Titel, Indizes, Devisen, Rohstoffe, Watchlist Zahlen
│   ├── feeds.yaml             ← RSS-Quellen und offizielle Kalender
│   ├── holidays.yaml          ← SIX-Feiertage
│   └── events.yaml            ← eigene Termine (z.B. Generalversammlungen)
├── prompts/                   ← INHALT UND TON (frei anpassbar)
│   ├── style.md               ← Ton und Zielpublikum (für alles)
│   ├── morning.md             ← Aufbau Morgen-Podcast
│   ├── evening.md             ← Aufbau Abend-Podcast
│   ├── daily_agenda.md        ← Telegram-Tagesagenda
│   ├── weekly_preview.md      ← Telegram-Wochenvorschau
│   ├── earnings_flash.md      ← Telegram-Zahlen-Flash
│   └── _rules.md              ← technische Regeln (bitte nicht ändern)
├── assets/cover.png           ← Podcast-Cover (3000×3000)
├── briefing/                  ← Programmcode (Python)
└── .github/workflows/         ← Zeitpläne für GitHub Actions
    ├── morning-podcast.yml
    ├── evening-podcast.yml
    ├── daily-agenda.yml
    ├── weekly-preview.yml
    ├── earnings-flash.yml
    └── _pipeline.yml          ← gemeinsamer Ablauf
```

Hinweis: Ordner, die mit einem Punkt beginnen (`.github`), sind im Mac-Finder versteckt.
Einblenden mit **Cmd + Shift + .** (Punkt).

---

## 3. Checkliste: Konten und Schlüssel

| ☐ | Was | Wozu | Kosten |
|---|---|---|---|
| ☐ | **GitHub-Konto** (github.com) | Führt alles aus, speichert MP3s, hostet den Feed | gratis |
| ☐ | **GitHub Desktop** (desktop.github.com) | Lädt das Projekt ohne Kommandozeile hoch | gratis |
| ☐ | **Claude-Abo** (Pro oder Max, haben Sie bereits) | Recherche und Texte | im Abo enthalten |
| ☐ | **Claude-Token** (`claude setup-token`) | Damit GitHub Ihr Abo nutzen darf | – |
| ☐ | **Telegram-App** und eigener **Bot** (via @BotFather) | Nachrichten aufs Handy | gratis |
| ☐ | **Telegram-Chat-ID** | Damit der Bot weiss, wem er schreibt | – |
| ☐ | **Apple Podcasts** (iPhone oder Mac) | Podcast hören | gratis |

Am Ende liegen in GitHub drei **Secrets** (geheime Werte) und eine **Variable**:

| Name | Art | Inhalt |
|---|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Secret | Token aus `claude setup-token` (beginnt mit `sk-ant-oat01-`) |
| `TELEGRAM_BOT_TOKEN` | Secret | Token von BotFather (Form `123456789:AAH...`) |
| `TELEGRAM_CHAT_ID` | Secret | Ihre Chat-ID (eine Zahl) |
| `SCHEDULE_ENABLED` | Variable | erst nach den Tests auf `true` setzen |

Tokens gehören **nie** in eine Datei im Projekt, nur in GitHub Secrets.

---

## 4. Einrichtung Schritt für Schritt

Planen Sie etwa 45 Minuten ein.

### Schritt 4.1 – GitHub-Konto anlegen

1. Öffnen Sie <https://github.com/signup>.
2. E-Mail, Passwort und Benutzernamen wählen. Der Benutzername erscheint später in der Feed-Adresse
   (`https://IHRNAME.github.io/...`). Wählen Sie also einen neutralen Namen, z.B. nicht Ihren vollen Namen.
3. E-Mail bestätigen. Der Gratis-Plan genügt.
4. Empfohlen: unter *Settings → Password and authentication* die Zwei-Faktor-Anmeldung einschalten.

### Schritt 4.2 – Projekt auf GitHub hochladen (mit GitHub Desktop)

1. GitHub Desktop installieren: <https://desktop.github.com>. Öffnen und mit dem GitHub-Konto anmelden.
2. Den Projektordner `market-briefing` an einen festen Ort kopieren, z.B. `Dokumente/market-briefing`.
3. In GitHub Desktop: **File → Add Local Repository…** und den Ordner `market-briefing` wählen.
   (Der Ordner ist schon ein Git-Repository.)
4. Falls «No commits yet» erscheint: Unten links bei *Summary* «Erste Version» eintragen und
   **Commit to main** klicken.
5. Oben **Publish repository** klicken:
   - Name: z.B. `market-briefing`
   - **Haken bei «Keep this code private» entfernen.** Das Repository muss öffentlich sein,
     damit GitHub Actions und GitHub Pages unbegrenzt gratis sind. Es enthält keine persönlichen
     Daten und keine Tokens.
   - **Publish Repository** klicken.
6. Später geänderte Dateien hochladen: in GitHub Desktop eine *Summary* eintippen,
   **Commit to main**, dann **Push origin**.

### Schritt 4.3 – Claude-Token erzeugen

Damit GitHub Claude mit Ihrem Abo nutzen darf, brauchen Sie einen langlebigen Token.

1. Programm **Terminal** öffnen (Cmd + Leertaste, «Terminal» tippen, Enter).
2. Claude Code ist auf Ihrem Mac bereits installiert. Falls nicht: Anleitung auf <https://claude.com/claude-code>.
3. Diesen Befehl eingeben und Enter drücken:
   ```bash
   claude setup-token
   ```
4. Es öffnet sich der Browser. Mit Ihrem Claude-Konto anmelden und den Zugriff bestätigen.
5. Im Terminal erscheint ein langer Token, der mit `sk-ant-oat01-` beginnt. **Ganz** markieren und
   kopieren (Cmd + C). Er wird nur dieses eine Mal angezeigt.
6. Den Token noch nirgends speichern, sondern direkt in Schritt 4.6 bei GitHub einfügen.
7. Der Token ist ein Jahr gültig. Tragen Sie sich eine Erinnerung ein, um ihn dann zu erneuern
   (gleicher Ablauf, dann das Secret in GitHub überschreiben).

### Schritt 4.4 – Telegram-Bot anlegen

1. In Telegram oben in der Suche **@BotFather** eingeben und öffnen (blauer Haken beachten).
2. **Start** drücken, dann `/newbot` senden.
3. Einen Anzeigenamen schicken, z.B. `Market Briefing`.
4. Einen Benutzernamen schicken. Er muss auf `bot` enden und einmalig sein, z.B. `mein_marktbriefing_bot`.
5. BotFather antwortet mit einem **Token** in der Form `123456789:AAH...`. Kopieren und für Schritt 4.6
   bereithalten. Diesen Token niemandem zeigen: Wer ihn hat, kann als Ihr Bot Nachrichten senden.

### Schritt 4.5 – Telegram-Chat-ID herausfinden

1. In Telegram Ihren neuen Bot suchen (den Benutzernamen aus 4.4), öffnen, **Start** drücken und
   irgendeine Nachricht senden, z.B. `hallo`.
2. Im Browser diese Adresse öffnen. Ersetzen Sie dabei `<TOKEN>` durch den Bot-Token aus 4.4
   (ohne spitze Klammern):
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
3. In der Antwort steht etwas wie `"chat":{"id":987654321,"first_name":...`.
   Die Zahl nach `"id":` ist Ihre **Chat-ID**.
   Erscheint nur `{"ok":true,"result":[]}`: dem Bot nochmals eine Nachricht senden und die Seite neu laden.

### Schritt 4.6 – Secrets in GitHub hinterlegen

1. Auf github.com Ihr Repository `market-briefing` öffnen.
2. **Settings** (Zahnrad, oben rechts im Repository) → links **Secrets and variables** → **Actions**.
3. Reiter **Secrets** → **New repository secret**. Drei Secrets anlegen, Namen exakt so schreiben:

   | Name | Secret |
   |---|---|
   | `CLAUDE_CODE_OAUTH_TOKEN` | Token aus 4.3 |
   | `TELEGRAM_BOT_TOKEN` | Token aus 4.4 |
   | `TELEGRAM_CHAT_ID` | Zahl aus 4.5 |

   Jeweils **Add secret** klicken. Secrets lassen sich später nicht mehr ansehen, nur überschreiben.
   Das ist so gewollt.

### Schritt 4.7 – GitHub Pages einschalten (für den Podcast-Feed)

1. Im Repository: **Settings → Pages**.
2. Unter *Build and deployment* bei **Source** die Option **GitHub Actions** wählen.
   Mehr ist nicht nötig. Die Seite entsteht beim ersten Podcast-Lauf.

### Schritt 4.8 – Actions prüfen

1. Reiter **Actions** im Repository öffnen. Falls GitHub fragt, ob Workflows aktiviert werden sollen:
   **I understand my workflows, go ahead and enable them**.
2. Links sehen Sie fünf Workflows: *Morning podcast*, *Evening podcast*, *Daily agenda (Telegram)*,
   *Weekly preview (Telegram)*, *Earnings flash (Telegram)*.

Die Zeitpläne laufen ab jetzt zwar an, **liefern aber noch nichts**. Ohne die Variable
`SCHEDULE_ENABLED = true` beendet sich jeder geplante Lauf sofort (Meldung im Log:
«schedules not activated yet»).

---

## 5. Testen, bevor die Zeitpläne aktiv werden

### Test 1 – Telegram-Nachricht

1. **Actions → Daily agenda (Telegram) → Run workflow**.
2. Bei *mode* **test** stehen lassen → grünen Knopf **Run workflow** klicken.
3. Nach 2–5 Minuten kommt in Telegram eine Nachricht, die mit `[TEST]` beginnt.
4. Den Ablauf live mitverfolgen: auf den Lauf klicken → *pipeline / run*.

### Test 2 – Testfolge des Podcasts

1. **Actions → Morning podcast → Run workflow**, *mode* = **test**.
2. Der Lauf dauert ca. 8–15 Minuten (Daten, Recherche durch Claude, Sprachausgabe, Veröffentlichung).
3. Danach unter **Releases** (rechte Spalte der Repository-Startseite) prüfen: Dort liegt eine MP3
   mit «TEST» im Titel.
4. Die Feed-Adresse lautet:
   ```
   https://IHRNAME.github.io/market-briefing/feed.xml
   ```
   (IHRNAME in Kleinbuchstaben.) Unter `https://IHRNAME.github.io/market-briefing/` steht eine kleine
   Übersichtsseite mit der genauen Adresse.

### Test 3 – In Apple Podcasts abonnieren

- **iPhone:** App *Podcasts* → unten **Mediathek** → oben rechts **⋯** → **Sendung per URL folgen…**
  → Feed-Adresse einfügen → **Folgen**.
- **Mac:** App *Podcasts* → Menü **Ablage → Sendung per URL folgen…**

Die Testfolge sollte erscheinen. Testfolgen werden automatisch gelöscht, sobald die erste echte Folge
veröffentlicht wird.

Optional: Weitere Tests mit *Evening podcast* und *Weekly preview*.

---

## 6. Zeitpläne einschalten

Wenn die Tests geklappt haben:

1. **Settings → Secrets and variables → Actions → Reiter Variables → New repository variable**.
2. Name: `SCHEDULE_ENABLED`, Wert: `true` → **Add variable**.

Ab dann läuft alles automatisch. Pausieren: Wert auf `false` ändern.

---

## 7. Anpassungen

Alle Anpassungen laufen gleich ab: Datei in einem Texteditor ändern (z.B. TextEdit im Modus
*Format → In reinen Text umwandeln* oder besser den kostenlosen Editor *Visual Studio Code*),
speichern, in GitHub Desktop **Commit** und **Push**. Alternativ direkt auf github.com: Datei öffnen →
Stift-Symbol → ändern → **Commit changes**.

Bei `.yaml`-Dateien auf die Einrückung mit Leerzeichen achten (keine Tabs).

### Stimme
`config/settings.yaml` → Abschnitt `voice`:
```yaml
voice:
  name: en-GB-RyanNeural     # z.B. en-GB-SoniaNeural, en-GB-ThomasNeural, en-US-AndrewNeural
  rate: "+0%"                # "-5%" langsamer, "+5%" schneller
```
Hörproben: `edge-tts --list-voices` (lokal) oder die Testfunktion im Microsoft Edge Browser
(«Laut vorlesen»).

### Länge
`config/settings.yaml` → `podcast.words_min` / `words_max`. Faustregel: 140 Wörter ≈ 1 Minute.
Für 7 Minuten z.B. 950–1000.

### Märkte und Titel
`config/markets.yaml`. Ticker wie bei Yahoo Finance (Schweizer Aktien mit `.SW`, z.B. `NESN.SW`).
- SMI- und SMIM-Liste: nach jeder Indexüberprüfung (jährlich im September) aktualisieren.
- Weitere Indizes, Devisen oder Rohstoffe: neue Zeile `TICKER: Anzeigename` im passenden Abschnitt.
- Watchlist für US- und EU-Quartalszahlen: `earnings_watch_us` / `earnings_watch_eu`.

### Inhalt und Ton
Im Ordner `prompts/`. Das sind normale Texte in Englisch (Deutsch geht auch), die Claude als
Arbeitsanweisung liest. Beispiele:
- Mehr Gewicht auf Banken: in `morning.md` und `evening.md` einen Satz ergänzen.
- Talking Points anders formulieren: in `style.md` oder am Ende von `morning.md`/`evening.md`.
- Telegram-Format: `daily_agenda.md`, `weekly_preview.md`.

`_rules.md` bitte nicht ändern: Dort stehen Dateinamen und Qualitätsregeln, auf die das Programm angewiesen ist.

### Zeiten
1. In `config/settings.yaml` unter `schedule` die `slots` (Startzeiten) und `publish_at` ändern.
2. Die passenden Cron-Zeilen ausrechnen lassen (lokal, siehe Abschnitt 8) mit
   `python -m briefing crons`, oder selbst rechnen: Winterzeit = Schweizer Zeit minus 1 Stunde,
   Sommerzeit = minus 2 Stunden.
3. Die Zeilen in der jeweiligen Datei in `.github/workflows/` unter `schedule:` ersetzen.

Empfehlung: Startzeit mindestens 45 Minuten vor `publish_at`. Startzeiten auf :00 oder :30 meiden,
weil GitHub dann besonders ausgelastet ist.

### Zahlen-Flash
`config/settings.yaml` → `flash`: `enabled: false` schaltet ihn aus. Mit `always_check: true` sucht
Claude an jedem Werktag, auch ohne bekannten Termin.

### Eigene Termine, Generalversammlungen
`config/events.yaml`, z.B.:
```yaml
events:
  - date: 2027-04-16
    title: "Nestlé AGM"
    category: agm
  - date: 2027-02-04
    time: "07:00"
    title: "Novartis FY results"
    category: earnings
    flash: true
```

### Feiertage
`config/holidays.yaml`. Einmal pro Jahr mit dem offiziellen SIX-Handelskalender abgleichen.
Zusätzliche Schliesstage unter `extra:` eintragen.

### Claude-Modell
`config/settings.yaml` → `claude.model`: `sonnet` (Standard, schont das Nutzungslimit) oder `opus`
(gründlicher, verbraucht mehr).

---

## 8. Manuell auslösen

### Auf GitHub (empfohlen)
**Actions** → gewünschten Workflow wählen → **Run workflow** → *mode*:
- **test**: ohne Zeit- und Feiertagsprüfung. Podcast-Titel mit «TEST», Telegram mit «[TEST]».
- **now**: echte Ausgabe sofort, ohne Warten. Ersetzt eine bereits vorhandene Folge vom selben Tag.

### Lokal auf dem Mac (optional)
Einmalig einrichten (Terminal, im Projektordner):
```bash
cd ~/Documents/market-briefing
```
```bash
python3 -m venv .venv
```
```bash
.venv/bin/pip install -r requirements.txt
```
Dann z.B.:
```bash
.venv/bin/python -m briefing run morning --mode test
```
Weitere Befehle: `run evening|agenda|weekly|flash`, `data morning` (nur Daten sammeln, ohne Claude),
`check-tickers` (alle Ticker prüfen), `crons` (Cron-Zeilen berechnen), `cover` (Cover neu erzeugen),
`telegram-test`.

Lokal wird **nichts veröffentlicht**. MP3, Skript und Shownotes landen im Ordner `out/`. Telegram-
Nachrichten werden lokal nur gesendet, wenn Sie vorher im Terminal die zwei Werte setzen:
```bash
export TELEGRAM_BOT_TOKEN="..." TELEGRAM_CHAT_ID="..."
```
(Diese Werte nur im Terminal setzen, nie in eine Datei schreiben.)

---

## 9. Fehlerbehebung

Bei jedem Fehler schickt Ihnen der Bot eine Warnung mit Link zum fehlgeschlagenen Lauf. Dort auf
*pipeline / run* klicken und den rot markierten Schritt öffnen. Unten auf der Lauf-Seite gibt es
unter **Artifacts** die Arbeitsdateien des Laufs (Daten, Skript) zum Herunterladen.

| Problem | Ursache und Lösung |
|---|---|
| Geplante Läufe enden sofort mit «schedules not activated yet» | Variable `SCHEDULE_ENABLED` fehlt oder ist nicht `true` (Abschnitt 6). |
| «not a slot for this season» im Log | Normal. Das ist die Cron-Zeile der anderen Jahreszeit. |
| «already delivered today» | Normal. Der Reservelauf merkt, dass der Hauptlauf schon geliefert hat. |
| Claude-Schritt schlägt fehl, «Invalid API key», «401» oder «OAuth» | Token abgelaufen oder falsch kopiert. Schritt 4.3 wiederholen und das Secret `CLAUDE_CODE_OAUTH_TOKEN` überschreiben. |
| Claude meldet Nutzungslimit (usage limit) | Ihr Abo-Limit ist erreicht. In `settings.yaml` `model: sonnet` verwenden, den Flash auf `always_check: false` lassen oder ein grösseres Abo wählen. |
| Keine Telegram-Nachricht, Fehler «chat not found» | Chat-ID falsch, oder Sie haben dem Bot noch nie geschrieben. Schritt 4.5 wiederholen. |
| Telegram «Unauthorized» | Bot-Token falsch. Secret `TELEGRAM_BOT_TOKEN` überschreiben. |
| Agenda kommt in einfacher Form mit Warnung «Claude failed» | Claude war nicht erreichbar. Das Programm hat automatisch eine einfache Version aus den Kalenderdaten geschickt. |
| Feed lässt sich nicht abonnieren / 404 | Pages-Quelle muss «GitHub Actions» sein (4.7). Es braucht mindestens einen erfolgreichen Podcast-Lauf. Adresse in Kleinbuchstaben prüfen. |
| Schritt «deploy» schlägt fehl: «not allowed to deploy to github-pages» | Settings → Environments → github-pages → Deployment branches: `main` muss erlaubt sein. |
| «Resource not accessible by integration» | Settings → Actions → General → Workflow permissions → **Read and write permissions** → Save. |
| Ein Titel fehlt im Podcast oder «MISSING» bei `check-tickers` | Ticker hat sich geändert (z.B. nach Namensänderung). Auf finance.yahoo.com das aktuelle Symbol suchen und in `markets.yaml` anpassen. |
| Sprachausgabe schlägt fehl (edge-tts) | Der kostenlose Microsoft-Dienst war kurz gestört. Lauf mit *mode = now* neu starten. Bei Dauerproblemen: `pip install -U edge-tts` (passiert auf GitHub automatisch bei jedem Lauf). |
| Podcast zu kurz oder zu lang | `words_min`/`words_max` anpassen, ggf. `rate` der Stimme. |
| Folge kommt deutlich nach 07:00 | GitHub war stark verzögert. Startzeiten (`slots` und Cron) 10–15 Minuten früher legen. |
| Zeitpläne laufen plötzlich gar nicht mehr | GitHub pausiert Zeitpläne in öffentlichen Repositories nach 60 Tagen ohne Änderungen. Das Programm macht darum automatisch alle ~40 Tage eine Mini-Änderung. Falls trotzdem: Actions → Workflow → «Enable workflow». |

---

## 10. Grenzen und Hinweise

- **Datenqualität:** yfinance (Yahoo Finance) und die CNBC-Kursseite sind kostenlose, inoffizielle
  Quellen mit ca. 15–20 Minuten Verzögerung. Sie können gelegentlich ausfallen oder Werte fehlen
  lassen. Dann lässt das System den Wert weg, statt zu schätzen.
- **SMI-Vorbörse:** Um 06:10 gibt es meist noch keine veröffentlichte vorbörsliche Indikation.
  Der Morgen-Podcast erwähnt sie nur, wenn Claude eine publizierte Quelle findet. Sonst stützt er
  sich auf US-Futures und Asien.
- **Wirtschaftskalender:** Der kostenlose Forex-Factory-Export enthält jeweils nur die laufende Woche
  (Sonntag bis Samstag). Für die Wochenvorschau am Sonntag ist das die kommende Woche.
  Earnings-Termine von Yahoo sind teils nur geschätzt (dann mit «not confirmed» markiert).
  Claude prüft wichtige Termine zusätzlich auf offiziellen Seiten.
- **Öffentliches Repository:** Code, Feed und MP3s sind für jeden mit dem Link abrufbar. Der Feed ist
  mit `itunes:block` für Podcast-Verzeichnisse gesperrt und erscheint nicht in der Suche von Apple
  Podcasts. Er enthält nur öffentliche Marktinformationen, keine persönlichen Daten.
- **Sprachausgabe:** edge-tts nutzt den kostenlosen Vorlesedienst von Microsoft Edge. Er ist nicht
  offiziell als Schnittstelle dokumentiert und könnte sich ändern.
- **Claude-Nutzung:** Jeder Lauf verbraucht einen Teil Ihres Abo-Kontingents (je nach Tag ca.
  5–15 Minuten Claude-Arbeit). Die Läufe sind über den Tag verteilt.
- **Inhalte:** Nur frei zugängliche Quellen, keine Paywall-Umgehung. Die Shownotes verlinken alle
  verwendeten Artikel. Die Briefings sind für den eigenen Gebrauch gedacht.
- **Bank-Compliance:** Das System verarbeitet nur öffentliche Marktdaten. Keine Kunden- oder internen
  Bankinformationen eintragen. Klären Sie bei Bedarf intern, ob die Nutzung privater KI-Tools für
  Ihre Gesprächsvorbereitung erlaubt ist.

---

*For information only. Not investment advice.*
