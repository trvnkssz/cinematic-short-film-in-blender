# cinematic-short-film-in-blender

**« SEIZE PAR MINUTE »**, court métrage dramatique réalisé dans Blender (Cycles), en français. Haut-Jura, février 1957.
Le scénario est dans `docs/scenario.md`.

État : en production. Le décor, les personnages, les plans, le montage et la bande-son sont scriptés. Le rendu final, l'étalonnage, les sous-titres et l'export 4K restent à faire.

## Contenu

- `src/timeline.py` : horloge du film (24 i/s, une respiration = 90 images), répliques, montage, synchro labiale
- `src/setd.py`, `src/chars.py`, `src/actor.py` : décor et lumières, personnages, costumes et poses
- `src/shots.py` : tous les plans
- `src/queue_.py`, `src/farm.sh` : file de rendu, qui reprend là où elle s'est arrêtée
- `src/sound.py` : mixage, bruitages, vent et musique
- `src/test_*.py`, `src/t_*.py`, `src/par.sh`, `src/sheet.py` : essais et planches-contact
- `audio/vo/` : prises de voix (mp3) et minutage des mots (json)
- `audio/score.mid` : partition, générée par `src/sound.py`

## Installation

Il faut Python 3.13, ffmpeg, fluidsynth et la banque FluidR3 GM (`fluid-soundfont-gm` sous Ubuntu).

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Les personnages utilisent [MPFB2](https://github.com/makehumancommunity/mpfb2) (commit `30c159e4632ce72a6c0c6ec9650987cf432608cc`), à installer comme extension Blender 5.3 sous le nom `mpfb`, dans `extensions/user_default`.

Les prises de voix doivent être converties en wav avant le mixage :

```bash
for f in audio/vo/*.mp3; do ffmpeg -y -i "$f" -ac 1 -ar 48000 "${f%.mp3}.wav"; done
```

## Utilisation

```bash
src/farm.sh
```

```bash
.venv/bin/python src/sound.py
```

Les images vont dans `render/`, le mixage dans `audio/mix.wav`. Ces fichiers ne sont pas versionnés.

## Crédits

Voix : générées avec ElevenLabs (offre gratuite, vérifier les conditions avant tout usage commercial). Personnages : MakeHuman / MPFB2.
