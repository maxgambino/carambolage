# Carambolage

Jeu de voiture 3D dans le navigateur. On lance sa voiture sur un tremplin, au milieu d'un carrefour bondé, pour provoquer le plus gros accident en chaîne possible.

Les véhicules, la ville, la lumière et les explosions sont fabriqués avec Blender. Le jeu tourne avec Three.js (image) et Rapier (physique).

## Jouer en local

Le dossier `web/` se suffit à lui-même, sans étape de construction :

```bash
python3 -m http.server 8000 --directory web
```

Puis ouvrir http://localhost:8000.

| Touche | Action |
|---|---|
| ← → | Diriger, même après le choc |
| Espace | Turbo, puis ralenti après l'impact |
| E | Détonation, quand la jauge est pleine |
| C | Caméra : tout le trafic, ou ma voiture |
| R | Rejouer |
| M | Son |

## Organisation

- `web/` : le jeu
  - `js/main.js` : boucle de jeu, règles, chocs, interface
  - `js/traffic.js` : les conducteurs (distances, réflexes, freinage, embardées)
  - `js/director.js` : la caméra qui anticipe et filme les chocs du trafic
  - `js/vehicles.js` : suspension, tôle qui se plie, pièces détachables
  - `js/world.js`, `js/fx.js`, `js/audio.js`, `js/lib.js` : ville, effets, sons, matériaux
- `blender/` : les scripts qui fabriquent les modèles, les textures, la ville et les explosions
- `out/blend/` : les fichiers Blender, à ouvrir directement
- `dev/` : les tests automatiques (Playwright)

## Refabriquer les éléments Blender

Python 3.11, puis :

```bash
pip install -r requirements.txt
```

Chaque script de `blender/` se lance séparément, par exemple `python cars.py` depuis ce dossier. Certains scripts contiennent des chemins absolus (`/home/user/carambolage`) à adapter.

## Tests

Avec Playwright installé, depuis `dev/` :

```bash
./sw.sh
```

Cinq parties sont simulées en parallèle, avec le score, les véhicules détruits et les explosions.

## Bibliothèques incluses

Three.js (licence MIT) et Rapier (licence Apache 2.0). Les textes sont dans `web/lib/`.
