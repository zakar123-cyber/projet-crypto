"""
hash_properties.py
Illustre expérimentalement les 3 propriétés de sécurité fondamentales d'une
fonction de hachage cryptographique, au-delà du simple cassage de mot de
passe déjà couvert par cracker.py :

  1. Résistance à la préimage :
     étant donné un hash H, retrouver un message m tel que hash(m) = H.
     (c'est exactement ce que fait déjà cracker.py sur des mots de passe —
     ici on la refait sur un hash tronqué pour la comparer aux 2 autres
     propriétés dans les mêmes conditions.)

  2. Résistance à la seconde préimage :
     étant donné un message m1, trouver un second message m2 != m1 tel que
     hash(m1) = hash(m2).

  3. Résistance aux collisions :
     trouver DEUX messages quelconques m1 != m2 tels que hash(m1) = hash(m2)
     (attaque des anniversaires / "birthday attack").

Problème pratique : avec SHA-256 complet (256 bits), les 3 attaques sont
infaisables en temps de TP (2^256 ou même sqrt(2^256) essais). On travaille
donc sur un SHA-256 TRONQUÉ à un petit nombre de bits (ex. 16 à 24 bits),
ce qui rend les 3 propriétés testables en quelques secondes, tout en
conservant le même comportement théorique (une fonction de hachage
tronquée à n bits se comporte, du point de vue de ces 3 propriétés, comme
une fonction de hachage "idéale" de sortie n bits).

Cela permet de vérifier expérimentalement 2 résultats théoriques :
  - préimage / seconde préimage : nombre d'essais moyen ≈ 2^n
  - collision (anniversaires)   : nombre d'essais moyen ≈ 1.2533 * sqrt(2^n)
    (beaucoup plus rapide que 2^n — c'est tout l'intérêt d'une attaque des
    anniversaires, et pourquoi la résistance aux collisions exige un hash
    deux fois plus long que la résistance à la préimage pour un niveau de
    sécurité équivalent.)

Usage:
    python3 hash_properties.py
Produit:
    results/hash_properties.csv
"""

import csv
import hashlib
import math
import random
import string
import time

from ui import header, table, new_progress, info, success

random.seed(123)

ALPHABET = string.ascii_letters + string.digits
MESSAGE_LENGTH = 12

# Tailles de hash tronqué testées (en bits). Restent petites exprès pour
# que les attaques se terminent en quelques secondes sur une machine
# ordinaire (voir le commentaire du module ci-dessus).
#
# Préimage/seconde préimage coûtent ~2^bits essais en moyenne : on reste
# <= 20 bits pour que ça tienne largement dans le budget de temps.
# Collision ne coûte que ~sqrt(2^bits) essais (anniversaires) : on peut
# monter beaucoup plus haut tout en restant instantané, ce qui illustre
# justement pourquoi la résistance aux collisions exige un hash deux fois
# plus long pour un niveau de sécurité équivalent.
BIT_SIZES_PREIMAGE = [14, 16, 18, 20]
BIT_SIZES_COLLISION = [16, 20, 24, 28]

TIME_BUDGET_S = 25
# Marge large (~7-8x le nombre d'essais moyen attendu à 20 bits) pour que
# la probabilité d'échouer "par malchance" sur une distribution géométrique
# reste négligeable (< 0.1 %), tout en gardant un temps d'exécution total
# raisonnable (quelques dizaines de secondes pour tout le script).
MAX_TRIES = 8_000_000


def random_message(length=MESSAGE_LENGTH):
    return "".join(random.choices(ALPHABET, k=length))


def truncated_hash(message: str, bits: int) -> int:
    """SHA-256 tronqué aux `bits` bits de poids fort, représenté en entier."""
    digest = hashlib.sha256(message.encode()).digest()
    full_int = int.from_bytes(digest, "big")
    return full_int >> (256 - bits)


# ---------------------------------------------------------------------
# 1. Préimage : retrouver un message dont le hash tronqué == une cible fixée
# ---------------------------------------------------------------------
def attack_preimage(bits, progress=None):
    target_msg = random_message()
    target_hash = truncated_hash(target_msg, bits)

    task_id = progress.add_task(f"Préimage ({bits} bits)", total=None) if progress else None
    start = time.perf_counter()
    tries = 0
    found = None
    while True:
        tries += 1
        candidate = random_message()
        if truncated_hash(candidate, bits) == target_hash:
            found = candidate
            break
        if task_id is not None and tries % 2000 == 0:
            progress.update(task_id, completed=tries)
        if tries >= MAX_TRIES or time.perf_counter() - start >= TIME_BUDGET_S:
            break
    elapsed = time.perf_counter() - start
    if task_id is not None:
        progress.update(task_id, completed=tries)

    return _result("preimage", bits, found is not None, tries, elapsed,
                    theorique=2 ** bits)


# ---------------------------------------------------------------------
# 2. Seconde préimage : fixer m1, trouver m2 != m1 avec le même hash tronqué
# ---------------------------------------------------------------------
def attack_second_preimage(bits, progress=None):
    m1 = random_message()
    h1 = truncated_hash(m1, bits)

    task_id = progress.add_task(f"Seconde préimage ({bits} bits)", total=None) if progress else None
    start = time.perf_counter()
    tries = 0
    found = None
    while True:
        tries += 1
        m2 = random_message()
        if m2 != m1 and truncated_hash(m2, bits) == h1:
            found = m2
            break
        if task_id is not None and tries % 2000 == 0:
            progress.update(task_id, completed=tries)
        if tries >= MAX_TRIES or time.perf_counter() - start >= TIME_BUDGET_S:
            break
    elapsed = time.perf_counter() - start
    if task_id is not None:
        progress.update(task_id, completed=tries)

    return _result("seconde_preimage", bits, found is not None, tries, elapsed,
                    theorique=2 ** bits)


# ---------------------------------------------------------------------
# 3. Collision : trouver DEUX messages quelconques avec le même hash tronqué
#    (attaque des anniversaires)
# ---------------------------------------------------------------------
def attack_collision(bits, progress=None):
    seen = {}

    task_id = progress.add_task(f"Collision ({bits} bits)", total=None) if progress else None
    start = time.perf_counter()
    tries = 0
    found_pair = None
    while True:
        tries += 1
        m = random_message()
        h = truncated_hash(m, bits)
        if h in seen and seen[h] != m:
            found_pair = (seen[h], m)
            break
        seen[h] = m
        if task_id is not None and tries % 500 == 0:
            progress.update(task_id, completed=tries)
        if tries >= MAX_TRIES or time.perf_counter() - start >= TIME_BUDGET_S:
            break
    elapsed = time.perf_counter() - start
    if task_id is not None:
        progress.update(task_id, completed=tries)

    theorique = 1.2533 * math.sqrt(2 ** bits)  # borne des anniversaires
    return _result("collision", bits, found_pair is not None, tries, elapsed,
                    theorique=theorique)


def _result(propriete, bits, succes, tries, elapsed, theorique):
    rate = tries / elapsed if elapsed > 0 else float("inf")
    return {
        "propriete": propriete,
        "bits_hash": bits,
        "succes": succes,
        "nb_essais": tries,
        "nb_essais_theorique": round(theorique, 1),
        "temps_s": round(elapsed, 4),
        "essais_par_s": round(rate, 1),
    }


def main():
    header("Résistance aux 3 propriétés de hachage",
           "Préimage / seconde préimage / collision — sur SHA-256 tronqué (labo uniquement)")
    info("Préimage et seconde préimage sont testées jusqu'à 20 bits seulement : "
         "au-delà, 2^bits essais deviennent trop longs pour un TP. La collision, "
         "elle, profite du paradoxe des anniversaires (sqrt(2^bits) essais) et "
         "reste rapide même à 28 bits — c'est justement ce que l'expérience doit "
         "mettre en évidence.")

    fieldnames = ["propriete", "bits_hash", "succes", "nb_essais",
                  "nb_essais_theorique", "temps_s", "essais_par_s"]
    all_results = []

    with new_progress() as progress:
        for bits in BIT_SIZES_PREIMAGE:
            all_results.append(attack_preimage(bits, progress))
            all_results.append(attack_second_preimage(bits, progress))
        for bits in BIT_SIZES_COLLISION:
            all_results.append(attack_collision(bits, progress))

    with open("results/hash_properties.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_results)

    table(
        "Essais mesurés vs théoriques (ce run)",
        ["Propriété", "Bits", "Essais mesurés", "Essais théoriques", "Essais/s"],
        [
            (r["propriete"], r["bits_hash"], f'{r["nb_essais"]:,}',
             f'{r["nb_essais_theorique"]:,.0f}', f'{r["essais_par_s"]:,.0f}')
            for r in all_results
        ],
    )

    success("Résultats enregistrés dans results/hash_properties.csv")


if __name__ == "__main__":
    main()
