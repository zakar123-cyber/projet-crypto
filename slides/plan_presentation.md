# Plan de présentation (10-12 slides, ~10 min)

1. **Titre** — Sujet, nom, cours, date
2. **Problématique** — Comment mesurer la résistance du stockage de mots de passe ?
3. **Contexte / Modèle** — hachage, sel, attaque hors ligne (schéma)
4. **Objectifs** — liste courte reprenant le sujet
5. **Méthodologie** — pipeline : génération → attaque → mesure → analyse (schéma de l'architecture)
6. **Jeu de données** — 3 profils de mots de passe, 4 mécanismes de hachage
7. **Dictionnaire vs Brute force** — graphique essais/s + taux de succès
8. **Impact du sel** — graphique comparatif, explication rainbow tables
9. **SHA-256 vs bcrypt vs Argon2** — graphique débit (log), explication du "slow hashing"
10. **Recommandations** — synthèse actionnable (ex: Argon2 + sel + politique de longueur)
11. **Challenge final** — résultats obtenus sur le jeu fourni par l'enseignant
12. **Conclusion + Démo vidéo** — lien/QR code vers la vidéo de 2 min

Astuce : réutiliser directement les PNG de `results/` (fig_debit_hachage.png,
fig_taux_succes.png, fig_essais_par_seconde.png) pour les slides 7-9.
