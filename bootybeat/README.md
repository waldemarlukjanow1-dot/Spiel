# Booty Beat Challenge (Rhythmus-Spiel im Piano-Tiles-Stil)

Figur von hinten (Stil nach Vorlage: hellblaues Shirt, dunkelblaue blickdichte Leggings),
deren linke und rechte Pobacke unabhängig im Takt anspannen. Tiles fallen auf die
Trefferlinie: **Türkis = links, Pink = rechts, Gold (breit) = beide**. Kurze Tiles = kurzes,
knackiges Anspannen, lange Tiles = halten. Jede Tile spielt eine Note (links tief, rechts hoch).

```bash
pip install numpy skia-python soundfile   # Linux zusätzlich: apt install libegl1 ffmpeg
python erstelle_video.py                  # -> booty_beat_challenge.mp4 + booty_beat_vorschau.mp4
```

| Datei | Inhalt |
|---|---|
| `timeline.py` | Zentrale Zeitachse: 120 BPM, 10 Takte (20 s), Muster, Akkorde, Anspann-Kurven |
| `render.py` | Skia-Zeichnung: Neon-Hintergrund, Figur, Backen-Verformung, Tiles, Funken, Kamerawackeln |
| `musik.py` | Eigener synthetischer Beat (Kick, Clap, Hats, Bass, Pad, Riser) + Tile-Noten |
| `erstelle_video.py` | Rendert Bild + Ton und muxt (H.264/AAC, -14 LUFS) |

Ablauf: Takt 1-2 einfach, 3-6 Halte, Doppel, Triolen, 7 schnelle 16tel-Wechsel,
8 langer Halt + Pause mit Snare-Roll, 9 Drop, 10 Wirbel + langes gemeinsames Anspannen,
das genau am Loop-Punkt löst (nahtlose Endlosschleife).
