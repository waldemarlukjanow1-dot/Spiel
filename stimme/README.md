# TikTok-Stimme

Text eingeben, fertige MP3 bekommen. Tiefe, lebendige Männerstimme, schnelles
TikTok-Tempo, kurze natürliche Pausen, Lautstärke für Social Media gemastert.

## Benutzen

```bash
python sprich.py "Dein Text hier" -o video1.mp3
python sprich.py -i skript.txt -o video2.mp3
```

Optionen:

| Option | Wirkung |
|---|---|
| `--tempo 1.1` | schneller (0.9 = langsamer) |
| `--ausdruck 0.9` | mehr Emotion/Betonung (0.5 = neutral) |
| `--versuche 3` | Versuche pro Abschnitt, Versprecher werden automatisch aussortiert (1 = aus) |
| `-o datei.wav` | Export als WAV (24 Bit) statt MP3 |
| `--seed 7` | andere Variante desselben Textes (gleicher Seed = gleiches Ergebnis) |
| `--kein-tempo` | Tempo nicht nachträglich anpassen |

Tipp: Klingt ein Satz komisch, einfach mit anderem `--seed` neu erzeugen.
Zahlen und Abkürzungen ausschreiben („neunundneunzig“ statt „99“).

Qualität prüfen (Tonhöhe, Tempo, Pausen, Verständlichkeit):

```bash
python pruefe.py video1.mp3 --text "Dein Text hier"
```

## Einrichtung (einmalig)

Python 3.11–3.13 und ffmpeg (mit rubberband) nötig.

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Beim ersten Start lädt Chatterbox das Modell (~3 GB). Auf einem Mac mit
Apple-Chip oder einer NVIDIA-Grafikkarte läuft es deutlich schneller als auf CPU.

## Technik

- **Chatterbox Multilingual** (Resemble AI, MIT-Lizenz): Sprachgenerierung
  mit Klangfarbe aus einer Referenzaufnahme, Deutsch unterstützt.
- **Referenz:** `referenz_tief_cc0.wav`, lebendige Sätze aus dem
  Thorsten-Voice-Datensatz (CC0), um 2 Halbtöne inkl. Formanten tiefer
  gelegt (männlicher, voller). Die KI erzeugt daraus neu, deshalb klingt das
  Ergebnis sauber statt nachträglich verbogen.
- **Selbstkontrolle:** Jeder Abschnitt wird per Whisper geprüft und bei
  Versprechern neu erzeugt (bis zu 3 Versuche).
- **Nachbearbeitung:** weiche Übergänge, leicht unregelmäßige Pausen,
  höchstens 5 % Tempoangleich, sanfte Kompression, -14 LUFS.
- Chatterbox setzt ein unhörbares Wasserzeichen (Perth), das die Aufnahme
  als KI-generiert kennzeichnet. TikTok verlangt ohnehin, KI-Inhalte zu kennzeichnen.

## Lizenz der Stimme

Modell MIT, Referenzstimme CC0, also auch kommerziell nutzbar.
