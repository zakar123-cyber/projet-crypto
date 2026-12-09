"""
benchmark.py
Mesure le débit brut (hash/seconde) de SHA-256, bcrypt et Argon2,
indépendamment de toute attaque, pour illustrer pourquoi les fonctions
"lentes" protègent mieux les mots de passe stockés.

Usage:
    python3 benchmark.py
"""

import csv
import hashlib
import time

import bcrypt
from argon2 import PasswordHasher

from ui import header, table, new_progress, success

PH = PasswordHasher()


def bench_sha256(n=200_000, progress=None):
    task_id = progress.add_task("SHA-256", total=n) if progress else None
    start = time.perf_counter()
    for i in range(n):
        hashlib.sha256(f"test{i}".encode()).hexdigest()
        if task_id is not None and i % 5000 == 0:
            progress.update(task_id, completed=i)
    if task_id is not None:
        progress.update(task_id, completed=n)
    elapsed = time.perf_counter() - start
    return n / elapsed


def bench_bcrypt(n=20, rounds=10, progress=None):
    task_id = progress.add_task("bcrypt", total=n) if progress else None
    start = time.perf_counter()
    for i in range(n):
        bcrypt.hashpw(f"test{i}".encode(), bcrypt.gensalt(rounds=rounds))
        if task_id is not None:
            progress.update(task_id, completed=i + 1)
    elapsed = time.perf_counter() - start
    return n / elapsed


def bench_argon2(n=20, progress=None):
    task_id = progress.add_task("Argon2", total=n) if progress else None
    start = time.perf_counter()
    for i in range(n):
        PH.hash(f"test{i}")
        if task_id is not None:
            progress.update(task_id, completed=i + 1)
    elapsed = time.perf_counter() - start
    return n / elapsed


def main():
    header("Benchmark — débit brut de hachage",
           "Mesure indépendante de toute attaque : combien de hachages par seconde par algorithme")

    results = []
    with new_progress() as progress:
        rate_sha = bench_sha256(progress=progress)
        results.append(("SHA-256", rate_sha))

        rate_bcrypt = bench_bcrypt(progress=progress)
        results.append(("bcrypt (cost=10)", rate_bcrypt))

        rate_argon2 = bench_argon2(progress=progress)
        results.append(("Argon2 (defaults)", rate_argon2))

    with open("results/benchmark_hashrate.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["algorithme", "hachages_par_seconde"])
        writer.writerows(results)

    table("Débit mesuré", ["Algorithme", "Hachages / seconde"],
          [(algo, f"{rate:,.2f}") for algo, rate in results])

    success("Résultats enregistrés dans results/benchmark_hashrate.csv")


if __name__ == "__main__":
    main()
