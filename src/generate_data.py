"""
generate_data.py
Crée une base fictive de mots de passe et calcule leurs empreintes
selon plusieurs profils (longueur / complexité) et plusieurs fonctions
de hachage (SHA-256 sans sel, SHA-256 avec sel, bcrypt, Argon2).

Usage:
    python3 generate_data.py
Produit:
    data/passwords.csv  (mot de passe en clair -> profil, utile UNIQUEMENT
                          pour le labo, jamais dans un contexte réel)
    data/hashes.csv      (empreintes à "attaquer" par le cracker)
"""

import csv
import hashlib
import os
import random
import string

import bcrypt
from argon2 import PasswordHasher

from ui import header, table, new_progress, success

random.seed(42)  # reproductibilité

PH = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

# ---------------------------------------------------------------------
# 1. Profils de mots de passe (faible -> fort)
# ---------------------------------------------------------------------
DICTIONARY_WORDS = [
    "password", "soleil", "football", "azerty", "motdepasse",
    "bonjour", "123456", "qwerty", "chocolat", "marseille",
    "paris2024", "iloveyou", "admin", "welcome", "dragon",
]

def random_password(length, charset):
    return "".join(random.choice(charset) for _ in range(length))

def build_profiles(n_per_profile=20):
    profiles = {}

    # Profil 1 : faible, mots du dictionnaire (éventuellement + chiffre)
    weak = []
    for _ in range(n_per_profile):
        w = random.choice(DICTIONARY_WORDS)
        if random.random() < 0.5:
            w += str(random.randint(0, 99))
        weak.append(w)
    profiles["faible_dictionnaire"] = weak

    # Profil 2 : moyen, 6-8 car. alphanumériques, hors dictionnaire
    medium = [random_password(random.randint(6, 8),
                               string.ascii_lowercase + string.digits)
              for _ in range(n_per_profile)]
    profiles["moyen_alphanum_6_8"] = medium

    # Profil 3 : fort, 10-12 car. avec majuscules/minuscules/chiffres/symboles
    strong_charset = string.ascii_letters + string.digits + "!@#$%&*"
    strong = [random_password(random.randint(10, 12), strong_charset)
              for _ in range(n_per_profile)]
    profiles["fort_10_12_mixte"] = strong

    return profiles

# ---------------------------------------------------------------------
# 2. Fonctions de hachage
# ---------------------------------------------------------------------
def sha256_no_salt(pwd: str) -> str:
    return hashlib.sha256(pwd.encode()).hexdigest()

def sha256_with_salt(pwd: str):
    salt = os.urandom(8).hex()
    h = hashlib.sha256((salt + pwd).encode()).hexdigest()
    return salt, h

def bcrypt_hash(pwd: str) -> str:
    return bcrypt.hashpw(pwd.encode(), bcrypt.gensalt(rounds=10)).decode()

def argon2_hash(pwd: str) -> str:
    return PH.hash(pwd)

# ---------------------------------------------------------------------
# 3. Génération des fichiers
# ---------------------------------------------------------------------
def main():
    header("Génération du jeu de données",
           "Mots de passe et empreintes fictifs — labo uniquement")

    os.makedirs("data", exist_ok=True)
    profiles = build_profiles(n_per_profile=15)
    total = sum(len(v) for v in profiles.values())

    with open("data/passwords.csv", "w", newline="") as f_pwd, \
         open("data/hashes.csv", "w", newline="") as f_hash:

        pwd_writer = csv.writer(f_pwd)
        hash_writer = csv.writer(f_hash)

        pwd_writer.writerow(["password", "profile"])
        hash_writer.writerow([
            "profile", "password_ref_(labo_only)",
            "sha256_no_salt", "salt", "sha256_with_salt",
            "bcrypt", "argon2"
        ])

        with new_progress() as progress:
            task_id = progress.add_task("Calcul des empreintes (bcrypt/Argon2 sont lents)", total=total)
            for profile, pwd_list in profiles.items():
                for pwd in pwd_list:
                    pwd_writer.writerow([pwd, profile])

                    h_plain = sha256_no_salt(pwd)
                    salt, h_salted = sha256_with_salt(pwd)
                    h_bcrypt = bcrypt_hash(pwd)
                    h_argon2 = argon2_hash(pwd)

                    hash_writer.writerow([
                        profile, pwd, h_plain, salt, h_salted,
                        h_bcrypt, h_argon2
                    ])
                    progress.update(task_id, advance=1)

    table("Mots de passe générés par profil", ["Profil", "Nombre"],
          [(profile, len(pwd_list)) for profile, pwd_list in profiles.items()])

    success("Jeu de données généré dans data/passwords.csv et data/hashes.csv")

if __name__ == "__main__":
    main()
