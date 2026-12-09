# Cryptanalyse des mots de passe — Comparaison expérimentale

Projet de laboratoire : étude expérimentale de la résistance de différents
mécanismes de stockage de mots de passe (SHA-256 nu, SHA-256 salé, bcrypt,
Argon2) face à des attaques hors ligne (dictionnaire, brute force).

⚠️ Toutes les données (mots de passe, empreintes) sont générées
artificiellement dans ce labo. Aucune attaque n'est menée contre un système
tiers ou réel.

## Structure

```
projet_crypto/
├── data/
│   ├── passwords.csv      # mots de passe en clair (labo uniquement)
│   └── hashes.csv         # empreintes correspondantes (4 mécanismes)
├── src/
│   ├── ui.py               # affichage console "graphique" (tableaux/barres colorés via `rich`)
│   ├── generate_data.py    # génère les profils de mots de passe + hashes
│   ├── cracker.py          # attaques dictionnaire / brute force
│   ├── benchmark.py        # débit brut de hachage par algorithme
│   ├── hash_properties.py  # résistance aux 3 propriétés de hachage (préimage/2nde préimage/collision)
│   ├── analyze.py          # tableaux récapitulatifs + graphiques PNG (pour le rapport LaTeX)
│   └── generate_dashboard.py  # tableau de bord HTML interactif (pour explorer les résultats)
├── results/                # résultats CSV + figures PNG (générés)
├── report/                  # rapport LaTeX
└── slides/                  # support de présentation
```

## Prérequis

- Python 3.9 ou plus récent.
- Les bibliothèques : `bcrypt`, `argon2-cffi`, `pandas`, `matplotlib`, `rich`
  (`generate_dashboard.py` et `hash_properties.py` n'ont besoin que de `rich`,
  et même `rich` est optionnel : tous les scripts fonctionnent sans elle,
  avec un affichage texte simple en secours — voir `src/ui.py`).

## Installation dans un environnement isolé (venv)

Il est recommandé d'installer les dépendances dans un environnement virtuel
dédié au projet plutôt que globalement sur la machine, pour éviter tout
conflit avec d'autres projets Python.

### Windows (PowerShell)

```powershell
cd projet_crypto                      # se placer à la racine du projet

python -m venv venv                   # 1. créer l'environnement virtuel
venv\Scripts\Activate.ps1             # 2. l'activer (invite préfixée par (venv))
```

Si l'activation est bloquée par la politique d'exécution PowerShell
(erreur *"l'exécution de scripts est désactivée sur ce système"*), autorisez-la
pour la session en cours uniquement :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
venv\Scripts\Activate.ps1
```

Puis installez les dépendances **via le `python` du venv actif** (pour être
sûr que `pip` ne les installe pas ailleurs) :

```powershell
python -m pip install --upgrade pip
python -m pip install bcrypt argon2-cffi pandas matplotlib rich
```

Vérification que tout est bien dans le venv :

```powershell
Get-Command python   # doit pointer vers ...\projet_crypto\venv\Scripts\python.exe
Get-Command pip      # doit pointer vers le même dossier venv
python -m pip list    # doit lister bcrypt, argon2-cffi, pandas, matplotlib, rich
```

### Linux / macOS (bash)

```bash
cd projet_crypto
python3 -m venv venv
source venv/bin/activate

python -m pip install --upgrade pip
python -m pip install bcrypt argon2-cffi pandas matplotlib rich
```

### Désactiver / quitter le venv

```bash
deactivate
```

(fonctionne aussi bien sous PowerShell que sous bash)

### Dans VS Code

1. `Ctrl+Shift+P` → **"Python: Select Interpreter"** → choisir
   `.\venv\Scripts\python.exe` (Windows) ou `./venv/bin/python` (Linux/macOS).
2. Ouvrir un terminal intégré (**Terminal → New Terminal**) : VS Code active
   automatiquement le venv détecté (invite préfixée par `(venv)`). Sinon,
   l'activer manuellement comme ci-dessus.

## Reproduction des expériences

```bash
cd projet_crypto               # racine du projet (contient data/, src/, results/...)
python3 src/generate_data.py       # 1. génère le jeu de données
python3 src/cracker.py             # 2. lance les attaques et mesure les perfs
python3 src/benchmark.py           # 3. mesure le débit brut par algorithme
python3 src/hash_properties.py     # 4. teste les 3 propriétés de résistance d'un hash (voir section dédiée)
python3 src/analyze.py             # 5. produit tableaux et graphiques PNG (pour le rapport)
python3 src/generate_dashboard.py  # 6. produit un dashboard HTML interactif (pour explorer)
```

Avec `rich` installé, chaque script affiche désormais sa progression sous forme
de barres colorées et ses résultats sous forme de tableaux (au lieu d'un simple
flux de texte) — c'est purement visuel, les fichiers produits (CSV/PNG/HTML)
sont identiques avec ou sans `rich`.

⚠️ **Important sur la reproductibilité** : relancer `cracker.py` seul donne un `nb_essais`
identique à chaque fois — c'est normal et volontaire (le dictionnaire est testé dans un
ordre fixe sur un mot de passe cible qui ne change pas tant que `generate_data.py` n'est
pas relancé). En revanche `temps_s` / `essais_par_s` varient légèrement à chaque exécution
(vraie mesure `time.perf_counter()`, pas une valeur figée). Si vous voyez *tout* identique
au chiffre près (y compris les temps), vérifiez que le script se termine bien sans erreur
(ne masquez pas stderr) — un import manquant (`bcrypt`/`argon2-cffi`) peut le faire échouer
silencieusement et laisser `results/resultats_bruts.csv` inchangé depuis le run précédent.
Pour obtenir un mot de passe cible (et donc un `nb_essais`) différent, relancez
`generate_data.py` avec une autre graine (voir `random.seed(...)` en haut du fichier).

Les résultats se trouvent ensuite dans `results/` :
- `resultats_bruts.csv` : détail de chaque tentative d'attaque
- `synthese_par_attaque.csv` : taux de réussite / vitesse moyenne par attaque
- `benchmark_hashrate.csv` : débit (hash/s) par algorithme
- `hash_properties.csv` : essais mesurés/théoriques pour les 3 propriétés de hachage (voir section dédiée)
- `fig_*.png` : graphiques statiques à insérer dans le rapport LaTeX / la présentation
- `dashboard.html` : tableau de bord interactif (barres SVG, survol pour voir la valeur
  exacte de chaque attaque/algorithme/propriété) — à ouvrir directement dans un navigateur,
  aucune dépendance (pas de matplotlib/pandas/venv) ni connexion internet requise

## Profils de mots de passe testés

| Profil | Description |
|---|---|
| `faible_dictionnaire` | Mots courants, éventuellement suivis d'un chiffre |
| `moyen_alphanum_6_8` | 6-8 caractères alphanumériques aléatoires |
| `fort_10_12_mixte` | 10-12 caractères, majuscules/minuscules/chiffres/symboles |

## Mécanismes comparés

| Mécanisme | Sel | Fonction | Usage typique |
|---|---|---|---|
| SHA-256 sans sel | Non | Rapide | À proscrire pour les mots de passe |
| SHA-256 avec sel | Oui | Rapide | Empêche les tables précalculées, mais reste trop rapide |
| bcrypt | Oui (intégré) | Lente, paramétrable | Standard historique |
| Argon2 | Oui (intégré) | Lente, résistante GPU/ASIC | Recommandation actuelle (OWASP) |

## Résistance aux 3 propriétés de hachage (`hash_properties.py`)

Au-delà du cassage de mot de passe (préimage sur un hash de mot de passe réel),
ce script illustre les **3 propriétés de sécurité fondamentales** d'une
fonction de hachage cryptographique, sur un **SHA-256 tronqué** (seuls les
premiers bits du hash sont conservés) pour que les 3 attaques restent
réalisables en quelques secondes :

| Propriété | Définition | Coût théorique (hash de `n` bits) |
|---|---|---|
| Résistance à la préimage | Retrouver un message `m` tel que `hash(m) = H`, `H` étant donné | `≈ 2^n` essais en moyenne |
| Résistance à la seconde préimage | Étant donné `m1`, trouver `m2 ≠ m1` tel que `hash(m1) = hash(m2)` | `≈ 2^n` essais en moyenne |
| Résistance aux collisions | Trouver **deux** messages quelconques `m1 ≠ m2` tels que `hash(m1) = hash(m2)` (paradoxe des anniversaires) | `≈ 1.2533 × √(2^n)` essais |

Le script teste la préimage et la seconde préimage jusqu'à 20 bits (au-delà,
`2^n` essais devient trop long pour un TP), et la collision jusqu'à 28 bits
(elle reste rapide grâce au `√` de la formule) — ce qui permet de **vérifier
expérimentalement** que casser une collision est très largement plus rapide
que casser une préimage à taille de hash égale, et donc pourquoi un hash
cryptographique doit être deux fois plus long pour offrir le même niveau de
sécurité face aux collisions que face à la préimage.

Résultats dans `results/hash_properties.csv` (essais mesurés vs théoriques
par propriété et par taille de hash), visualisés dans `results/dashboard.html`.

**Important** : seule la résistance à la préimage est testée sur de *vrais*
mots de passe (via `cracker.py`, sur SHA-256/bcrypt/Argon2 complets). La
seconde préimage et la collision ne sont illustrées que sur un hash
volontairement affaibli (tronqué) — ce n'est pas réalisable sur SHA-256
complet en temps de TP, et c'est justement ce qui en fait un algorithme sûr.

## Limites expérimentales (à mentionner dans le rapport)

- La recherche exhaustive est bornée à 4 caractères pour rester faisable en
  temps de TP ; l'extrapolation au-delà doit être faite par calcul (nombre
  de combinaisons / débit mesuré), pas par exécution réelle.
- Les benchmarks sont menés sur une seule machine : les valeurs absolues
  (essais/s) dépendent du matériel, mais les rapports relatifs entre
  algorithmes restent représentatifs.
- bcrypt et Argon2 sont volontairement testés avec moins de candidats
  (mangling désactivé) car leur coût par hachage est très supérieur à SHA-256.

## Challenge final

Le dossier `challenge/` (à créer) accueillera le jeu d'empreintes fourni par
l'enseignant. Réutiliser `cracker.py` en adaptant la fonction de vérification
au format des empreintes fournies.
