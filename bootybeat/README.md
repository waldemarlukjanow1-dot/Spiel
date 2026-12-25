# Booty Beat Challenge (Rhythmus-Spiel im Piano-Tiles-Stil)

**Aktuell: v2** (`booty_beat_challenge_v2.mp4`, 43,5 s, 90 BPM): Überschrift „CAN YOU FOLLOW THE BEAT?“,
BPM-Anzeige, ganze Figur mit Kopf/Armen/Beinen in der Mitte, unten 3 Bahnen LEFT / BOTH / RIGHT
mit Leuchtstrahlen zur jeweiligen Backe. Ende: Musik stoppt, die Figur dreht sich um - ein Mann
mit Bart, Kamera fährt aufs Gesicht, eine Augenbraue geht hoch (🤨), Pfeife + Boom.
v1 (`booty_beat_challenge.mp4`, 120 BPM, 20 s) bleibt erhalten; ihr Code steht im Git-Verlauf (Commit fbbe26a).


Figur von hinten (Stil nach Vorlage: hellblaues Shirt, dunkelblaue blickdichte Leggings),
deren linke und rechte Pobacke unabhängig im Takt anspannen. Tiles fallen auf die
Trefferlinie: **Türkis = links, Pink = rechts, Gold (breit) = beide**. Kurze Tiles = kurzes,
knackiges Anspannen, lange Tiles = halten. Jede Tile spielt eine Note (links tief, rechts hoch).

```bash
pip install numpy skia-python soundfile   # Linux zusätzlich: apt install libegl1 ffmpeg
python erstelle_video.py                  # -> booty_beat_challenge_v2.mp4 + booty_beat_vorschau_v2.mp4
```

| Datei | Inhalt |
|---|---|
| `timeline.py` | Zentrale Zeitachse: 90 BPM, Einzähler + 14 Takte, Plot-Twist-Zeiten, Muster, Anspann-Kurven |
| `render.py` | Skia-Zeichnung: Layout, Figur (hinten/vorne, Gesicht 🤨), Backen-Verformung, Tiles, Drehung, Zoom |
| `musik.py` | Eigener synthetischer Beat + Tile-Noten, Schluss: Stopp, Whoosh, Pfeife, Boom |
| `erstelle_video.py` | Rendert Bild + Ton und muxt (H.264/AAC, -14 LUFS) |

Ablauf v2: 0-5 s Einstieg, 5-16 s einfache Kombinationen, 16-24 s Doppel/Achtel, 24-32 s lange Halte
und Pause, 32-38,7 s Finale, danach Stille, Umdrehen, Zoom, 🤨 (~1,8 s gehalten).
