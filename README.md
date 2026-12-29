# Carambolage

Jeu de voiture 3D dans le navigateur. Deux modes : des courses contre cinq rivaux qu'on percute pour les sortir de la route, et des carrefours bondés où l'on jette sa voiture pour provoquer le plus gros accident en chaîne possible.

Les véhicules, la ville, la lumière et les explosions sont fabriqués avec Blender. Les bruitages sont de vrais enregistrements libres de droits. Le jeu tourne avec Three.js (image) et Rapier (physique).

## Jouer en local

Le dossier `web/` se suffit à lui-même, sans étape de construction :

```bash
python3 -m http.server 8000 --directory web
```

Puis ouvrir http://localhost:8000.

### Courses

| Touche | Action |
|---|---|
| ↑ | Accélérer |
| ↓ | Freiner, puis marche arrière |
| ← → | Tourner le volant |
| Espace | Frein à main, pour déraper ; ralenti pendant un accident |
| Maj | Turbo |
| E | Repartir tout de suite après un accident |
| R | Recommencer |

Le turbo se gagne en prenant des risques : frôler, rouler à contresens, déraper, rester dans l'aspiration ; il se recharge aussi doucement tout seul, comme celui des rivaux. Pousser un rival dans un mur, dans le trafic ou à la mer compte comme un takedown : le turbo se remplit et la réserve s'agrandit. Même accidenté, on peut diriger sa carcasse vers un rival.

La voiture du joueur a son propre modèle de conduite (`web/js/moteur.js`), dans l'esprit des jeux de course de rue : une direction nette qui ne rebondit pas, une forte adhérence qui monte avec la vitesse, et un dérapage déclenché au frein à main, que l'on tient au gaz et au volant. Dessous, un couple moteur, une boîte à six rapports et un rupteur, qui pilotent aussi le compte-tours et le son. À haute vitesse le volant est progressif, et le braquage s'adoucit quand le nez se met trop en travers de la route. Un seul réglage de conduite, pour tous (`REG`). La voiture atteint 200 km/h en 3 s et 300 en 6,5 s, plafonne à 340 et dépasse 400 au turbo ; à très haute vitesse un appui la déporte autant qu'à 200 (`pied`), et l'adhérence en plus sert à tenir la courbe. Dans le sillage d'une voiture lancée, l'air freine moins (`sillage`), pour les six pilotes. La voiture ne prend jamais un virage toute seule. En ligne droite seulement, touches lâchées, un léger rappel remet le nez dans l'axe.

Elle a une barre d'état. Frotter, percuter ou faucher du mobilier l'abîme selon la vitesse perdue (`apres`, `percute`, `mobilier`), et elle casse sur un choc de plus de 120 km/h environ droit dans un mur ; en biais, elle ripe et repart (`ripe`), ou quand la barre est vide. Les six voitures sont à égalité : même masse, même moteur, même adhérence, mêmes seuils et même barème de dégâts pour le joueur et les rivaux (`carrosserie`, `blesse`, `FATAL`). Contre le décor, les dégâts suivent l'énergie du choc (`dur_`) et le mobilier scellé (lampadaires, feux, bornes) pèse trois fois son poids. Entre pilotes, celui qui arrive avec l'élan rend bien plus qu'il ne prend (`carrosserie`), que ce soit le joueur ou un rival : à l'arrière, c'est la vitesse d'arrivée réelle qui compte et la cible prend presque tout ; flanc contre flanc, la tôle se lime tant que ça frotte. Un même accrochage ne compte qu'une fois, et il faut huit ou neuf bons coups pour sortir une voiture neuve. Juste après avoir été poussé, on tape le décor ou le trafic déséquilibré, donc plus fort. Une touche au coin arrière met la voiture en travers.

Attaques, les mêmes pour les six : le coup de volant (deux appuis rapides du côté d'un rival à portée, `coup_`), la percussion arrière, le coin arrière, et l'écrasement contre un mur (`attaques`). Un rival qui attaque se cale à la hauteur, s'écarte une demi-seconde, puis frappe ; frappé, il cherche souvent à se venger. La carrosserie a quatre zones (avant, arrière, gauche, droite) : une zone déjà enfoncée protège moins, l'avant abîmé coûte de la puissance, les côtés de l'adhérence, l'arrière du turbo, et les pièces s'ouvrent puis s'arrachent (`tole`).

Le volant au clavier est un ressort amorti : il part et revient en douceur, et rien ne ramène la voiture vers une ligne idéale. Si gauche et droite sont tenues ensemble, la dernière enfoncée gagne (`sens`), un frôlement ne tourne jamais le volant à la place du joueur, et un mur rend la main dès qu'on braque pour s'en éloigner. En carrefour non plus, la voiture ne revient pas seule dans l'axe. Un petit témoin sous le compteur montre la touche reçue et la vraie position des roues. Les points de chaque course font monter le niveau du pilote et ouvrent des peintures.

Trois épreuves, décrites en haut de `web/js/course.js` : Sprint du port, La chasse, À rebours.

### Carambolage

| Touche | Action |
|---|---|
| ← → | Diriger, y compris en vol |
| Flèches après le choc | Pousser la carcasse, tant qu'il reste de l'élan |
| Espace | Turbo s'il en reste, départ canon s'il est pressé au signal, puis ralenti après l'impact |
| E | Détonation, quand le compteur arrive à zéro |
| C | Caméra : tout le trafic, ou ma voiture |
| R | Rejouer |
| M | Son |

## Une partie de carambolage

1. Survol du carrefour, puis décompte et départ arrêté sur une route vide.
2. Turbo à attraper sur la route, tremplin sur certaines épreuves, ralenti dès le décollage.
3. Le choc. Chaque véhicule détruit fait baisser le compteur de la détonation.
4. La détonation relance la carcasse, qui se dirige encore au ralenti vers le reste du trafic ou un bonus.
5. Quand plus rien ne bouge, 5, 4, 3, 2, 1. Un nouveau choc relance le compte.
6. Le bilan remonte les rues et chiffre chaque épave, puis ajoute les bonus, le multiplicateur et la médaille.

Les quatre épreuves (Le grand saut, Contresens, Le boulevard, Poids lourd) sont décrites dans `web/js/niveaux.js` : départ, rue qui roule, gros véhicules, bonus, médailles. Une médaille ouvre la suivante.

## Organisation

- `web/` : le jeu
  - `js/main.js` : boucle de jeu, règles, chocs, interface
  - `js/niveaux.js`, `js/bonus.js`, `js/bilan.js` : épreuves et médailles, bonus à attraper, décompte des dégâts
  - `js/course.js` : pilotes rivaux, percussions, takedowns, turbo, caméra et règles des courses
  - `js/moteur.js` : le moteur de conduite de la voiture du joueur
  - `js/circuit.js`, `js/piste.js`, `js/flux.js` : décor et physique du circuit, repère de la piste, circulation
  - `js/traffic.js` : les conducteurs (distances, réflexes, freinage, embardées)
  - `js/director.js` : la caméra qui anticipe et filme les chocs du trafic
  - `js/vehicles.js` : suspension, tôle qui se plie, pièces détachables
  - `js/eclairage.js` : phares, feux arrière et lampadaires
  - `js/lumiere.js` : ciel, reflets, rayons et ombres de contact
  - `js/world.js`, `js/fx.js`, `js/audio.js`, `js/lib.js` : ville, effets, sons, matériaux
  - `assets/son/` : les bruitages, avec l'origine de chacun dans `CREDITS.md`
- `blender/` : les scripts qui fabriquent les modèles, les textures, la ville et les explosions
- `out/blend/` : les fichiers Blender, à ouvrir directement
- `dev/` : les tests automatiques (Playwright)

## Refabriquer les éléments Blender

Python 3.11, puis :

```bash
pip install -r requirements.txt
```

Chaque script de `blender/` se lance séparément, par exemple `python cars.py` depuis ce dossier. Quelques raccourcis enchaînent les étapes :

- `tout.sh` : tous les véhicules, en version détaillée et en version allégée pour le lointain
- `choc.sh` : les crash-tests simulés (avant, arrière, côté, toit) et leur transfert aux modèles, à relancer après `tout.sh` (environ 5 minutes ; `choc.sh transfert` reprend les calculs déjà faits)
- `cuire.sh` : la ville, puis le calcul de la lumière dans la rue et sur les façades
- `ciel.py 4096 20 ../out/ciel.npy` puis `ciel_encode.py ../out/ciel.npy ../web/assets/tex/ciel.webp` : le ciel et ses nuages (une demi-heure sur 4 cœurs)
- `circuit.sh` : le circuit (boulevard, quai, pont, port, vieille ville, tunnel), sa lumière et son export, environ 10 minutes ; le tracé est dans `piste.py`
- `feu.sh` : simulation puis rendu des explosions et des flammes (15 à 25 minutes sur 4 cœurs)

`roues.py` fabrique les roues (jante usinée, disque percé, étrier fixe, voile flou pour la vitesse), `arbres.py` les platanes et les palmiers, dont les branches poussent vers la lumière disponible et dont les rameaux sont rendus par Cycles, `usure.py` les réparations et les fissures de la chaussée. `tole.py` froisse la feuille de tôle qui sert de relief aux carrosseries abîmées, `bonus.py` modélise les bonus et leurs icônes, `eclats.py` fabrique les débris et les fissures du pare-brise. `interiors.py` fabrique l'intérieur des boutiques et des appartements visibles derrière les vitres. Certains scripts contiennent des chemins absolus (`/home/user/carambolage`) à adapter.

## Tests

Avec Playwright installé, depuis `dev/` :

```bash
./sw.sh
```

Les quatre épreuves sont simulées dans trois styles de jeu (sans rien toucher, correct, bon joueur), avec le score, les véhicules détruits et les explosions.

Pour contrôler l'image et le son :

- `node partie.cjs 0 p` : une partie entière photographiée étape par étape
- `node t4.cjs 390 844 q 1` : tous les écrans dans une taille donnée, avec les débordements
- `node course.cjs <épreuve> <préfixe> <secondes> [instants] [style]` : une course jouée par un robot, avec takedowns et sorties
- `node rivaux.cjs <épreuve> <secondes> <graine>` : les pilotes automatiques seuls, avec la cause de chaque sortie (`trace.cjs` donne les deux secondes qui précèdent)
- `node moteur.mjs` : le moteur de conduite seul (accélération, freinage, adhérence, dérapage), sans navigateur
- `node conduite.cjs` : les mêmes réactions en jeu, au clavier
- `node humain.cjs 60 .4 '{}' 0.22,1,2.2,1 vrai` : une course entière conduite comme une personne, avec un temps de réaction et des touches tout ou rien
- `node egal.cjs` : le joueur percute un rival puis l'inverse, dans la même position, pour vérifier que les deux subissent la même chose
- `node virages.cjs` : combien la voiture tourne quand on garde la touche enfoncée, et la vitesse d'entrée maximale de chaque virage, gaz à fond ou pied levé
- `node volant.cjs` : fluidité du volant (rotation touche tenue, retour touche lâchée, réponse en quittant un mur)
- `node volantc.cjs [0-3]`, `node humainc.cjs <0-3>` : le volant en carrefour, et des parties conduites comme une personne
- `node clavier.cjs` : vraies touches du navigateur, avec chevauchement gauche et droite
- `node attaques.cjs` : ce que vaut chaque attaque, dans les deux sens
- `node fluide.cjs`, `node camera.cjs`, `node camcrash.cjs`, `node charge.cjs` : fluidité (durée du calcul par image, temps figé par les chocs), à-coups de caméra et obstacles devant l'objectif, en course puis sur beaucoup de carambolages d'affilée ; charge de la carte graphique et shaders préparés trop tard
- `node muret.cjs`, `node traverse.cjs`, `node envers.cjs`, `node bouts.cjs` : la voiture ne colle pas aux murs ni aux rétrécissements, ne les traverse pas, casse quand il faut, et se remet dans le sens
- `node regime.cjs sortie.wav` : enregistre le son du moteur sur un parcours type
- `node derap.cjs` : un dérapage dans chaque virage
- `node lieux.cjs`, `node ecrans.cjs` : le circuit et les écrans des courses en images
- `node lumiere.cjs 300,900 so`, `node cout.cjs` : la lumière à des endroits choisis, et le temps de calcul d'une image
- `node direct.cjs` : clics et clavier réels, passage d'un mode à l'autre
- `node vues.cjs v 0,1,5` : la rue depuis des points fixes
- `node car.cjs p sedan bus` : portraits de véhicules
- `node choc.cjs k 0,1,2,3,4` : crash-tests vus de près
- `node capot.cjs c sedan` : le compartiment moteur, capot retiré
- `node etir.cjs 2` : cherche les triangles étirés après une partie
- `node detail.cjs` : répartition des triangles dans un gros carambolage
- `node boule.cjs z` : une explosion image par image
- `node feu.cjs w` : une voiture en feu
- `node chaine.cjs <graine> <rien|boum|citerne|pompe>` : la cause de chaque départ de feu et de chaque explosion
- `node poids.cjs` : nombre de triangles affichés
- `node son.cjs` : lecture et niveau de chaque bruitage

`sons.py` mixe les bruitages à partir des enregistrements d'origine, `moteur_son.py` fabrique ceux du moteur et de la boîte.

## Bibliothèques incluses

Three.js (licence MIT) et Rapier (licence Apache 2.0). Les textes sont dans `web/lib/`.

## L'image

`web/js/lumiere.js` rassemble la lumière calculée en direct :

- le ciel (`coupole`) : de vrais nuages en volume, éclairés par le soleil de la scène et rendus par Cycles (`blender/ciel.py`, puis `ciel_encode.py` qui les range dans une image légère)
- les reflets des carrosseries (`Reflets`) : la rue autour du joueur est filmée sur un cube, une face par image
- la passe `Optique`, à demi-définition : reflets de la rue sur la chaussée, ombre dans les creux, lumière qui rebondit d'une surface à l'autre, ombre fine vers le soleil, phares et lampadaires, rayons du soleil, puis recomposition guidée par la profondeur

Fluidité, dans `main.js` : `cadence` rend l'horloge régulière, `chauffe` dessine une fois tout ce qui peut apparaître avant le départ, `quality` vise 60 images par seconde et retient le réglage trouvé (`niveau`, de 0 à 7).

`web/js/eclairage.js` dessine les halos des lampes et donne à `Optique` les sources les plus utiles. L'ombre des nuages glisse sur la ville (`nuage` dans `lib.js`). Un grain très léger, l'accentuation, le contraste et les teintes sont dans la dernière passe, `fin`, de `main.js` ; le flou de vitesse n'y touche que les bords. Si l'ordinateur ne suit pas, `quality()` retire d'abord des effets et ne baisse la définition qu'en dernier (`dev/qualite.cjs` le vérifie avec des cadences simulées).

La peinture des voitures a des paillettes, une couleur qui s'assombrit sur les bords et un vernis qui reflète la rue (`uber` dans `lib.js`). Une ombre de contact ancre la caisse et chaque roue au sol (`fx.js`).

La chaussée a des plaques d'eau, un bitume lustré, des joints de bitume, des fissures et des traces de gomme (`SOL` dans `world.js`) ; elle écrit son pouvoir réfléchissant dans l'alpha de l'image. À chaque image, seul le mobilier visible ou capable de porter une ombre proche est envoyé à la carte graphique (`montreMobilier`). Quand la carte graphique ne suit pas, `quality` dans `main.js` allège par paliers : finesse, reflets des carrosseries, lissage, reflets de la chaussée, puis toute la passe.

## Le feu et la réaction en chaîne

`web/js/feu.js` : un choc froisse, fume et peut percer un réservoir, mais n'allume jamais rien. Les seules sources sont la détonation du joueur, la citerne éventrée et les pompes de la station. Ensuite la chaleur passe d'un véhicule à l'autre selon la distance de tôle à tôle, le type de véhicule et son état : tout saute au cœur d'une grosse explosion, plus loin ça prend feu, et une voiture ordinaire n'emporte sa voisine que si celle-ci fuit ou a déjà chauffé.
