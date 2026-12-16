# Ball-Bounce-Video (Nachbau der Referenz)

2D-Physiksimulation: Bälle fliegen in einem weißen Kreis. In der Mitte sitzt ein
Zahnrad mit zwei grauen Bogen-Armen, die sich gegenläufig drehen. Gerät ein Ball
zwischen die Arme, ist er gefangen: Die Arme nehmen ihn mit und drücken ihn
genau so platt, wie der Spalt zwischen ihnen eng wird. Ist er auf 35 % gedrückt,
platzt er, und es entstehen JEDES Mal 4 neue Bälle
der nächsten Farbe. Start mit 1 Ball, danach füllt sich der Kreis:
Magenta → Türkis → Orange → Blau → Gelb → …

## Video erzeugen

```bash
pip install -r requirements.txt   # unter Linux zusätzlich: apt install libegl1 ffmpeg
python erstelle_video.py -o ball_test_15s.mp4
```

Ausgabe: 1080×1920, 60 fps, H.264 (High, CRF 16) + AAC 48 kHz, -14 LUFS.
Dauer mit `--sekunden`. Andere Startbedingungen mit `--seed` / `--winkel`.

Mit Bildwechsel (Bälle bis 10 s, dann Spin-Transition auf ein Bild, ab 10 s nur
noch der fremde Sound – dessen Samples werden nicht verändert, nur zeitlich platziert;
Ausgabe dann in seiner Abtastrate, also ohne Resampling):

```bash
python erstelle_video.py -o ball_taube_15s.mp4 --bild eingabe/taube.jpg --sound eingabe/furz.mov --wechsel 10
```

`--spin` = Dauer der Drehung (0,7 s), `--rand` = abgeschnittener Bildrand (40 px).
Die Bälle werden unter Ring, Armen und Zahnrad gezeichnet: Ein Ball ragt nie
sichtbar in einen Halbkreis hinein.

## Dateien

| Datei | Inhalt |
|---|---|
| `sim.py` | Physik: Geometrie, Kollisionen (Ball↔Kreis/Zahnrad/Arme/Ball), Zerplatzen, Nachwuchs |
| `render.py` | Zeichnen mit Skia: Kreis, Metall-Arme, Zahnrad, glänzende Bälle, Platz-Effekte |
| `audio.py` | Tonspur aus den Original-Sounds (`sounds/`): Ticken, Schlag beim Fangen, Knacken beim Platzen |
| `sounds/` | aus dem Referenzvideo geschnittene Sounds (tick, schlag, quetschen) |
| `furz_synth.py` | Eigener, synthetischer Furz-Sound (`sounds/furz_synth.wav`, frei nutzbar) |
| `uebergang.py` | Spin-Transition aufs Bild, Sound unverändert übernehmen |
| `erstelle_video.py` | Alles zusammen → MP4 |

## Aus der Referenz gemessen

| Größe | Wert (Kreisradius = 1) |
|---|---|
| Arm-Bogenradius | 0,338 (Bogen läuft durch die Mitte) |
| Armstärke | 0,061 |
| Bogenlänge | ca. 196° |
| Drehung Arm 1 / Arm 2 | +72 °/s / −100 °/s (konstant) |
| Arme schließen sich zum Ring | alle 2,09 s |
| Ballradius | 0,039 |
| Ballgeschwindigkeit | ca. 1,0 Radien/s, keine Schwerkraft |
| Zerplatzen | ~1,1 s (1 Ball), ~5,3 s (3), ~9,6 s (1) |
| Ticken | alle 0,52 s |

## Physik

- Feste Zeitschritte: 10 Teilschritte pro Frame (600 Hz).
- Arme sind kinematisch: Beim Stoß wird die Geschwindigkeit der Armoberfläche
  (ω × r) berücksichtigt, die Arme „schlagen“ die Bälle also mit.
- Elastische Stöße; die Ballgeschwindigkeit wird sanft auf 1,0 gehalten
  (die Bälle in der Referenz fliegen mit nahezu konstantem Tempo).
- Gefangen = Ball berührt beide Arme von gegenüberliegenden Seiten und passt
  nicht mehr dazwischen. Gefangene Bälle bleiben gefangen, bis sie platzen.
- Neue Bälle quellen an der Quetschstelle heraus, gleiten 0,3 s über die Arme
  und stoßen 0,2 s lang noch nicht mit anderen Bällen (kein Ruckeln).
- Überlappungen zwischen Bällen werden sanft aufgelöst (max. Weg je Teilschritt).
