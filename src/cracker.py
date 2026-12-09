"""
cracker.py
Implémente :
  - une attaque par dictionnaire
  - une recherche exhaustive (brute force) sur un espace de test LIMITE
  - des mesures de débit (essais/seconde) et de taux de réussite
  - une comparaison avec/sans sel
  - une comparaison SHA-256 / bcrypt / Argon2

Tout est fait sur des données fabriquées pour le labo (data/hashes.csv),
jamais sur des systèmes tiers.

Usage:
    python3 cracker.py
"""

import csv
import hashlib
import itertools
import string
import time

import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from ui import header, table, new_progress, success, info

PH = PasswordHasher()

DICTIONARY_WORDS = [
    "password", "soleil", "football", "azerty", "motdepasse",
    "bonjour", "123456", "qwerty", "chocolat", "marseille",
    "paris2024", "iloveyou", "admin", "welcome", "dragon",
]


# ---------------------------------------------------------------------
# Génération de candidats
# ---------------------------------------------------------------------
def candidate_dictionary(mangling=True):
    """Dictionnaire + variantes simples (ajout de 0-99, majuscule initiale)."""
    for w in DICTIONARY_WORDS:
        yield w
        if mangling:
            yield w.capitalize()
            for n in range(100):
                yield w + str(n)


def candidate_bruteforce(max_length, charset=string.ascii_lowercase + string.digits):
    """Génère tous les mots possibles jusqu'à max_length (espace limité !)."""
    for length in range(1, max_length + 1):
        for tup in itertools.product(charset, repeat=length):
            yield "".join(tup)


def dictionary_size(mangling=True):
    """Nombre total de candidats produits par candidate_dictionary (pour la barre de progression)."""
    return len(DICTIONARY_WORDS) * (102 if mangling else 1)


def bruteforce_size(max_length, charset_size=36):
    """Nombre total de candidats produits par candidate_bruteforce (pour la barre de progression)."""
    return sum(charset_size ** k for k in range(1, max_length + 1))


# ---------------------------------------------------------------------
# Fonctions de vérification pour chaque mécanisme
# ---------------------------------------------------------------------
def check_sha256_no_salt(candidate, target_hash):
    return hashlib.sha256(candidate.encode()).hexdigest() == target_hash


def check_sha256_with_salt(candidate, salt, target_hash):
    return hashlib.sha256((salt + candidate).encode()).hexdigest() == target_hash


def check_bcrypt(candidate, target_hash):
    try:
        return bcrypt.checkpw(candidate.encode(), target_hash.encode())
    except ValueError:
        return False


def check_argon2(candidate, target_hash):
    try:
        PH.verify(target_hash, candidate)
        return True
    except VerifyMismatchError:
        return False
    except Exception:
        return False


# ---------------------------------------------------------------------
# Moteur d'attaque générique avec mesure de perf
# ---------------------------------------------------------------------
def run_attack(name, candidates_iter, check_fn, time_budget=30, max_tries=2_000_000,
                progress=None, total=None, refresh_every=500):
    """
    Essaie les candidats produits par candidates_iter, appelle check_fn(candidate)
    -> bool. S'arrête au succès, au budget temps ou au nb max d'essais.
    Retourne un dict de résultats (succès, nb essais, temps, essais/s).

    `progress` (optionnel) : un objet rich.Progress déjà ouvert (voir ui.py) ;
    si fourni, une tâche nommée `name` y est ajoutée et mise à jour pendant
    l'attaque, uniquement pour l'affichage — ça ne change ni le déroulement
    ni les mesures de l'attaque elle-même.
    """
    start = time.perf_counter()
    tries = 0
    found = None

    task_id = None
    if progress is not None:
        task_id = progress.add_task(name, total=total)

    for candidate in candidates_iter:
        tries += 1
        if check_fn(candidate):
            found = candidate
            break
        if task_id is not None and tries % refresh_every == 0:
            progress.update(task_id, completed=min(tries, total) if total else tries)
        if tries >= max_tries:
            break
        if time.perf_counter() - start >= time_budget:
            break

    if task_id is not None:
        progress.update(task_id, completed=total if total else tries)

    elapsed = time.perf_counter() - start
    rate = tries / elapsed if elapsed > 0 else float("inf")

    return {
        "attaque": name,
        "succes": found is not None,
        "mot_de_passe_trouve": found,
        "nb_essais": tries,
        "temps_s": round(elapsed, 4),
        "essais_par_s": round(rate, 1),
    }


# ---------------------------------------------------------------------
# Expériences
# ---------------------------------------------------------------------
def load_hashes(path="data/hashes.csv"):
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def experiment_dictionary_vs_bruteforce(rows, results_writer, progress):
    dict_total = dictionary_size()
    brute_total = bruteforce_size(4)
    for row in rows:
        profile = row["profile"]
        target = row["sha256_no_salt"]

        # Dictionnaire
        res = run_attack(
            "dictionnaire_sha256_no_salt",
            candidate_dictionary(),
            lambda c: check_sha256_no_salt(c, target),
            time_budget=10,
            progress=progress, total=dict_total,
        )
        res["profile"] = profile
        results_writer.writerow(res)

        # Brute force (limité à 4 caractères pour rester faisable en TP)
        res2 = run_attack(
            "bruteforce_sha256_no_salt_maxlen4",
            candidate_bruteforce(4),
            lambda c: check_sha256_no_salt(c, target),
            time_budget=10,
            max_tries=2_000_000,
            progress=progress, total=brute_total,
        )
        res2["profile"] = profile
        results_writer.writerow(res2)


def experiment_salt_impact(rows, results_writer, progress):
    """
    Montre l'effet du sel : on compare la vitesse d'une attaque par
    dictionnaire sur un hash sans sel vs avec sel (même mot de passe),
    et on illustre pourquoi une table précalculée (type rainbow table)
    ne fonctionne plus avec un sel aléatoire par utilisateur.
    """
    dict_total = dictionary_size()
    for row in rows:
        profile = row["profile"]
        target_plain = row["sha256_no_salt"]
        target_salted = row["sha256_with_salt"]
        salt = row["salt"]

        res_plain = run_attack(
            "dictionnaire_sans_sel",
            candidate_dictionary(),
            lambda c: check_sha256_no_salt(c, target_plain),
            time_budget=10,
            progress=progress, total=dict_total,
        )
        res_plain["profile"] = profile
        results_writer.writerow(res_plain)

        res_salted = run_attack(
            "dictionnaire_avec_sel",
            candidate_dictionary(),
            lambda c: check_sha256_with_salt(c, salt, target_salted),
            time_budget=10,
            progress=progress, total=dict_total,
        )
        res_salted["profile"] = profile
        results_writer.writerow(res_salted)


def experiment_hash_functions(rows, results_writer, progress, n_samples=5):
    """
    Compare le coût d'une attaque par dictionnaire sur SHA-256, bcrypt
    et Argon2 pour un même sous-ensemble de mots de passe faibles.
    bcrypt/argon2 étant volontairement lents, on limite le budget temps.
    """
    weak_rows = [r for r in rows if r["profile"] == "faible_dictionnaire"][:n_samples]
    dict_total = dictionary_size()
    dict_total_no_mangling = dictionary_size(mangling=False)

    for row in weak_rows:
        profile = row["profile"]

        res_sha = run_attack(
            "dictionnaire_sha256",
            candidate_dictionary(),
            lambda c: check_sha256_no_salt(c, row["sha256_no_salt"]),
            time_budget=10,
            progress=progress, total=dict_total,
        )
        res_sha["profile"] = profile
        results_writer.writerow(res_sha)

        res_bcrypt = run_attack(
            "dictionnaire_bcrypt",
            candidate_dictionary(mangling=False),  # moins de candidats: bcrypt est lent
            lambda c: check_bcrypt(c, row["bcrypt"]),
            time_budget=15,
            progress=progress, total=dict_total_no_mangling,
        )
        res_bcrypt["profile"] = profile
        results_writer.writerow(res_bcrypt)

        res_argon2 = run_attack(
            "dictionnaire_argon2",
            candidate_dictionary(mangling=False),
            lambda c: check_argon2(c, row["argon2"]),
            time_budget=15,
            progress=progress, total=dict_total_no_mangling,
        )
        res_argon2["profile"] = profile
        results_writer.writerow(res_argon2)


# ---------------------------------------------------------------------
def main():
    header("Cracker — attaques par dictionnaire / brute force",
           "Toutes les attaques portent sur des données de laboratoire (data/hashes.csv)")

    rows = load_hashes()

    fieldnames = ["attaque", "profile", "succes", "mot_de_passe_trouve",
                  "nb_essais", "temps_s", "essais_par_s"]

    all_results = []

    with open("results/resultats_bruts.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        class _RecordingWriter:
            """Écrit dans le CSV tout en gardant une copie en mémoire pour le tableau final."""
            def writerow(self, row):
                writer.writerow(row)
                all_results.append(row)

        rec_writer = _RecordingWriter()

        with new_progress() as progress:
            info("Expérience 1 : dictionnaire vs brute force")
            experiment_dictionary_vs_bruteforce(rows, rec_writer, progress)

            info("Expérience 2 : impact du sel")
            experiment_salt_impact(rows, rec_writer, progress)

            info("Expérience 3 : SHA-256 vs bcrypt vs Argon2")
            experiment_hash_functions(rows, rec_writer, progress)

    # --- tableau récapitulatif coloré (succès / échec par attaque) ---
    agg = {}
    for r in all_results:
        a = r["attaque"]
        agg.setdefault(a, {"total": 0, "succes": 0})
        agg[a]["total"] += 1
        agg[a]["succes"] += 1 if r["succes"] else 0

    table_rows = [
        (name, f'{d["succes"]}/{d["total"]}',
         f'{100 * d["succes"] / d["total"]:.0f} %')
        for name, d in agg.items()
    ]
    table("Taux de réussite par attaque (ce run)",
          ["Attaque", "Succès / Total", "Taux"], table_rows)

    success(f"{len(all_results)} tentatives enregistrées dans results/resultats_bruts.csv")


if __name__ == "__main__":
    main()
