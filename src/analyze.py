"""
analyze.py
Charge results/resultats_bruts.csv et results/benchmark_hashrate.csv,
produit des tableaux récapitulatifs et des graphiques (PNG) pour le
rapport LaTeX / la présentation.

Usage:
    python3 analyze.py
"""

import pandas as pd
import matplotlib.pyplot as plt

from ui import header, table, success

def main():
    header("Analyse — synthèse et graphiques",
           "Agrège results/resultats_bruts.csv et results/benchmark_hashrate.csv")

    df = pd.read_csv("results/resultats_bruts.csv")
    bench = pd.read_csv("results/benchmark_hashrate.csv")

    # --- Tableau récapitulatif : taux de réussite par type d'attaque ---
    summary = df.groupby("attaque").agg(
        taux_succes=("succes", "mean"),
        essais_moyen=("nb_essais", "mean"),
        essais_par_s_moyen=("essais_par_s", "mean"),
    ).round(3)
    summary.to_csv("results/synthese_par_attaque.csv")

    table(
        "Synthèse par attaque",
        ["Attaque", "Taux de succès", "Essais moyen", "Essais/s moyen"],
        [
            (idx, f"{row.taux_succes:.3f}", f"{row.essais_moyen:,.1f}",
             f"{row.essais_par_s_moyen:,.1f}")
            for idx, row in summary.iterrows()
        ],
    )

    # --- Graphique 1 : débit de hachage par algorithme (benchmark pur) ---
    plt.figure(figsize=(6, 4))
    plt.bar(bench["algorithme"], bench["hachages_par_seconde"])
    plt.yscale("log")
    plt.ylabel("Hachages / seconde (log)")
    plt.title("Débit de hachage par algorithme")
    plt.tight_layout()
    plt.savefig("results/fig_debit_hachage.png", dpi=150)
    plt.close()

    # --- Graphique 2 : taux de succès par type d'attaque ---
    plt.figure(figsize=(8, 5))
    summary["taux_succes"].plot(kind="barh")
    plt.xlabel("Taux de réussite")
    plt.title("Taux de réussite par type d'attaque")
    plt.tight_layout()
    plt.savefig("results/fig_taux_succes.png", dpi=150)
    plt.close()

    # --- Graphique 3 : essais/s par type d'attaque ---
    plt.figure(figsize=(8, 5))
    summary["essais_par_s_moyen"].plot(kind="barh")
    plt.xlabel("Essais par seconde (moyenne)")
    plt.title("Vitesse moyenne de test par type d'attaque")
    plt.tight_layout()
    plt.savefig("results/fig_essais_par_seconde.png", dpi=150)
    plt.close()

    success("Graphiques enregistrés dans results/ (fig_*.png)")
    success("Synthèse enregistrée dans results/synthese_par_attaque.csv")


if __name__ == "__main__":
    main()
