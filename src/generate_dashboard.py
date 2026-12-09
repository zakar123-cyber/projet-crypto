"""
generate_dashboard.py
Génère un rapport HTML autonome (graphiques en SVG intégrés) à partir des
résultats déjà calculés par cracker.py / benchmark.py / analyze.py.

Aucune dépendance externe : seulement la bibliothèque standard Python
(csv, html, os, math). Pas besoin de matplotlib, pandas, venv ou pip install.
Le fichier produit est un simple .html à ouvrir dans un navigateur,
sans connexion internet (aucune ressource externe chargée).

Usage:
    python src/generate_dashboard.py
Produit:
    results/dashboard.html
"""

import csv
import html
import os

from ui import header, success, info

RESULTS_DIR = "results"
OUTPUT_FILE = os.path.join(RESULTS_DIR, "dashboard.html")


# ---------------------------------------------------------------------
# Lecture des CSV (sans pandas)
# ---------------------------------------------------------------------
def read_csv_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_synthese():
    """results/synthese_par_attaque.csv -> liste de dicts triés par taux_succes desc."""
    rows = read_csv_rows(os.path.join(RESULTS_DIR, "synthese_par_attaque.csv"))
    for r in rows:
        r["taux_succes"] = float(r["taux_succes"])
        r["essais_moyen"] = float(r["essais_moyen"])
        r["essais_par_s_moyen"] = float(r["essais_par_s_moyen"])
    rows.sort(key=lambda r: r["taux_succes"], reverse=True)
    return rows


def load_benchmark():
    """results/benchmark_hashrate.csv -> liste de dicts triés par débit desc."""
    rows = read_csv_rows(os.path.join(RESULTS_DIR, "benchmark_hashrate.csv"))
    for r in rows:
        r["hachages_par_seconde"] = float(r["hachages_par_seconde"])
    rows.sort(key=lambda r: r["hachages_par_seconde"], reverse=True)
    return rows


def load_hash_properties():
    """results/hash_properties.csv -> liste de dicts triés par propriété puis bits."""
    rows = read_csv_rows(os.path.join(RESULTS_DIR, "hash_properties.csv"))
    for r in rows:
        r["bits_hash"] = int(r["bits_hash"])
        r["nb_essais"] = float(r["nb_essais"])
        r["nb_essais_theorique"] = float(r["nb_essais_theorique"])
    order = {"preimage": 0, "seconde_preimage": 1, "collision": 2}
    rows.sort(key=lambda r: (order.get(r["propriete"], 9), r["bits_hash"]))
    return rows


def load_bruts_stats():
    """results/resultats_bruts.csv -> nb essais total, nb attaques, nb succès."""
    rows = read_csv_rows(os.path.join(RESULTS_DIR, "resultats_bruts.csv"))
    total = len(rows)
    succes = sum(1 for r in rows if r.get("succes") in ("True", "true", "1"))
    return {"total_attaques": total, "total_succes": succes}


# ---------------------------------------------------------------------
# Génération de barres SVG VERTICALES (catégories en abscisse, valeurs en
# ordonnée) — échelle log optionnelle sur l'axe des valeurs.
# ---------------------------------------------------------------------
def _format_tick(v):
    """Formate une valeur de graduation d'axe (pas la valeur d'une barre)."""
    if v >= 1_000_000:
        return f"{v/1_000_000:.0f}M" if v % 1_000_000 == 0 else f"{v:,.0f}".replace(",", " ")
    if v >= 1000:
        return f"{v:,.0f}".replace(",", " ")
    if v >= 1:
        return f"{v:.0f}" if v == int(v) else f"{v:.1f}"
    return f"{v:.2f}"


def _format_value(val):
    if val >= 1_000_000:
        return f"{val:,.0f}".replace(",", " ")
    elif val >= 10:
        return f"{val:,.1f}".replace(",", " ")
    else:
        return f"{val:,.2f}"


def svg_vbar_chart(title, labels, values, unit="", log_scale=False, color="#5b8def"):
    import math

    n = len(labels)
    bar_w, gap = 70, 36
    top_pad = 60                 # espace pour le titre
    left_pad = 70                # espace pour l'axe des ordonnées (valeurs) à gauche
    right_pad = 20
    value_label_h = 20           # espace pour la valeur exacte au-dessus de chaque barre
    plot_h = 340                 # hauteur utile du tracé (axe des ordonnées)
    bottom_label_h = 130         # espace pour les étiquettes de catégories inclinées, en bas

    width = left_pad + right_pad + n * (bar_w + gap)
    height = top_pad + value_label_h + plot_h + bottom_label_h

    plot_top = top_pad + value_label_h
    plot_bottom = plot_top + plot_h

    # --- échelle de l'axe des ordonnées (valeurs) ---
    if log_scale:
        safe_values = [v if v > 0 else 0.01 for v in values]
        logs = [math.log10(v) for v in safe_values]
        vmin, vmax = min(logs), max(logs)
        if vmax == vmin:
            vmax = vmin + 1
        lo_dec, hi_dec = math.floor(vmin), math.ceil(vmax)

        def scale(v):
            lv = math.log10(v if v > 0 else 0.01)
            return (lv - lo_dec) / (hi_dec - lo_dec)

        tick_values = [10 ** d for d in range(lo_dec, hi_dec + 1)]
    else:
        raw_max = max(values) if values else 1
        raw_max = raw_max if raw_max > 0 else 1
        magnitude = 10 ** math.floor(math.log10(raw_max)) if raw_max > 0 else 1
        vmax = math.ceil(raw_max / magnitude) * magnitude

        def scale(v):
            return v / vmax

        n_ticks = 5
        tick_values = [vmax * i / n_ticks for i in range(n_ticks + 1)]

    plot_right = width - right_pad

    # --- axe des ordonnées : grille horizontale + graduations à gauche ---
    axis_elems = [
        f'<line x1="{left_pad}" y1="{plot_top}" x2="{left_pad}" '
        f'y2="{plot_bottom}" class="axis-line" />',
        f'<line x1="{left_pad}" y1="{plot_bottom}" x2="{plot_right}" '
        f'y2="{plot_bottom}" class="axis-line" />',
    ]
    for tv in tick_values:
        y = plot_bottom - scale(tv) * plot_h
        axis_elems.append(
            f'<line x1="{left_pad}" y1="{y:.1f}" x2="{plot_right}" '
            f'y2="{y:.1f}" class="axis-gridline" />'
        )
        axis_elems.append(
            f'<text x="{left_pad - 10}" y="{y + 4:.1f}" text-anchor="end" '
            f'class="axis-tick">{_format_tick(tv)}</text>'
        )
    if unit:
        axis_elems.append(
            f'<text x="{left_pad - 50}" y="{(plot_top + plot_bottom)/2:.1f}" '
            f'text-anchor="middle" class="axis-unit" '
            f'transform="rotate(-90 {left_pad - 50} {(plot_top + plot_bottom)/2:.1f})">'
            f'{html.escape(unit)}</text>'
        )

    # --- barres + étiquettes de catégories en abscisse ---
    bars = []
    for i, (label, val) in enumerate(zip(labels, values)):
        x = left_pad + i * (bar_w + gap) + gap / 2
        h = max(scale(val) * plot_h, 2)
        y = plot_bottom - h
        label_esc = html.escape(str(label))
        val_txt = _format_value(val)
        label_x = x + bar_w / 2
        label_y = plot_bottom + 14
        bars.append(f'''
    <rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}"
          rx="6" fill="{color}" class="bar">
      <title>{label_esc}: {val_txt} {unit}</title>
    </rect>
    <text x="{x + bar_w/2:.1f}" y="{y - 8:.1f}" text-anchor="middle"
          class="bar-value">{val_txt}</text>
    <text x="{label_x:.1f}" y="{label_y:.1f}" text-anchor="end"
          class="bar-label" transform="rotate(-35 {label_x:.1f} {label_y:.1f})">
      {label_esc}
    </text>''')

    scale_note = " (échelle logarithmique)" if log_scale else ""
    svg = f'''
<div class="chart-card">
  <h3>{html.escape(title)}{scale_note}</h3>
  <svg viewBox="0 0 {width} {height}" width="100%" style="max-width:{width}px">
    {"".join(axis_elems)}
    {"".join(bars)}
  </svg>
  <p class="chart-caption">Axe des ordonnées (vertical, à gauche) :
  {html.escape(unit) if unit else "proportion"}
  {"— échelle log, chaque graduation = x10" if log_scale else ""} ·
  axe des abscisses (horizontal, en bas) : type d'attaque/algorithme ·
  valeur exacte affichée au-dessus de chaque barre.</p>
</div>'''
    return svg


# ---------------------------------------------------------------------
# Construction de la page HTML
# ---------------------------------------------------------------------
PROPRIETE_LABELS = {
    "preimage": "Préimage",
    "seconde_preimage": "Seconde préimage",
    "collision": "Collision",
}


def build_html():
    synthese = load_synthese()
    bench = load_benchmark()
    hash_props = load_hash_properties()
    stats = load_bruts_stats()

    if not synthese and not bench and not hash_props:
        return None

    charts_html = ""

    if synthese:
        labels = [r["attaque"] for r in synthese]
        charts_html += svg_vbar_chart(
            "Taux de réussite par type d'attaque",
            labels, [r["taux_succes"] for r in synthese],
            unit="", color="#4caf7d",
        )
        charts_html += svg_vbar_chart(
            "Vitesse moyenne de test (essais / seconde)",
            labels, [r["essais_par_s_moyen"] for r in synthese],
            unit="essais/s", log_scale=True, color="#5b8def",
        )
        charts_html += svg_vbar_chart(
            "Nombre moyen d'essais avant arrêt",
            labels, [r["essais_moyen"] for r in synthese],
            unit="essais", log_scale=True, color="#e3a008",
        )

    if bench:
        charts_html += svg_vbar_chart(
            "Débit brut de hachage par algorithme",
            [r["algorithme"] for r in bench],
            [r["hachages_par_seconde"] for r in bench],
            unit="hash/s", log_scale=True, color="#d9534f",
        )

    if hash_props:
        by_prop = {}
        for r in hash_props:
            by_prop.setdefault(r["propriete"], []).append(r)

        prop_colors = {"preimage": "#5b8def", "seconde_preimage": "#9a6bd6",
                       "collision": "#e3792c"}
        for prop, rows_p in by_prop.items():
            labels = [f'{r["bits_hash"]} bits' for r in rows_p]
            # une barre "mesuré" et une barre "théorique" par taille de hash,
            # affichées côte à côte en doublant les labels
            interleaved_labels, interleaved_values = [], []
            for r in rows_p:
                interleaved_labels.append(f'{r["bits_hash"]}b mesuré')
                interleaved_values.append(r["nb_essais"])
                interleaved_labels.append(f'{r["bits_hash"]}b théorique')
                interleaved_values.append(r["nb_essais_theorique"])
            charts_html += svg_vbar_chart(
                f'Résistance — {PROPRIETE_LABELS.get(prop, prop)} '
                f'(nombre d\'essais, mesuré vs théorique)',
                interleaved_labels, interleaved_values,
                unit="essais", log_scale=True,
                color=prop_colors.get(prop, "#5b8def"),
            )

    summary_cards = f'''
    <div class="stat-card"><div class="stat-num">{stats["total_attaques"]}</div><div class="stat-label">tentatives d'attaque enregistrées</div></div>
    <div class="stat-card"><div class="stat-num">{stats["total_succes"]}</div><div class="stat-label">attaques réussies</div></div>
    ''' if stats["total_attaques"] else ""

    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard — Cryptanalyse des mots de passe</title>
<style>
  :root {{
    --bg: #0f1117; --card: #171a23; --text: #e8e9ed; --muted: #9aa0ac;
    --border: #262a35;
  }}
  @media (prefers-color-scheme: light) {{
    :root {{ --bg: #f6f7fb; --card: #ffffff; --text: #1a1d27; --muted: #5a6072; --border: #e3e5ec; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    background: var(--bg); color: var(--text); margin: 0; padding: 32px 20px 60px;
    font-family: -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
  }}
  h1 {{ font-size: 1.6rem; margin-bottom: 4px; }}
  .subtitle {{ color: var(--muted); margin-top: 0; margin-bottom: 28px; }}
  .stats-row {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 28px; }}
  .stat-card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 22px; min-width: 180px;
  }}
  .stat-num {{ font-size: 1.8rem; font-weight: 700; }}
  .stat-label {{ color: var(--muted); font-size: 0.85rem; }}
  .chart-card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px 24px 28px; margin-bottom: 22px;
  }}
  .chart-card h3 {{ margin-top: 0; font-size: 1.05rem; font-weight: 600; }}
  .bar {{ transition: opacity 0.15s; }}
  .bar:hover {{ opacity: 0.75; }}
  .bar-label {{ font-size: 12px; fill: var(--text); font-family: inherit; }}
  .bar-value {{ font-size: 12px; fill: var(--muted); font-family: inherit; }}
  .axis-line {{ stroke: var(--muted); stroke-width: 1; }}
  .axis-gridline {{ stroke: var(--border); stroke-width: 1; }}
  .axis-tick {{ font-size: 11px; fill: var(--muted); font-family: inherit; }}
  .axis-unit {{ font-size: 11px; fill: var(--muted); font-family: inherit; }}
  .chart-caption {{ color: var(--muted); font-size: 0.78rem; margin: 10px 0 0; }}
  .footer-note {{ color: var(--muted); font-size: 0.8rem; margin-top: 30px; }}
</style>
</head>
<body>
  <h1>Cryptanalyse des mots de passe — Dashboard</h1>
  <p class="subtitle">Résultats expérimentaux calculés localement (données de laboratoire, aucun système tiers).</p>

  <div class="stats-row">
    {summary_cards}
  </div>

  {charts_html}

  <p class="footer-note">
    Généré par src/generate_dashboard.py à partir de results/*.csv — survolez une barre pour
    voir la valeur exacte. Ce fichier est autonome (SVG inline, aucun script externe)
    et peut être ouvert hors ligne.
  </p>
</body>
</html>'''


def main():
    header("Dashboard HTML", "Aucune dépendance externe — SVG inline, hors ligne")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    page = build_html()
    if page is None:
        info("Aucun résultat trouvé dans results/. Lancez d'abord cracker.py, "
             "benchmark.py puis analyze.py.")
        return
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(page)
    success(f"Dashboard généré : {OUTPUT_FILE}")
    info("Ouvrez ce fichier directement dans un navigateur (double-clic).")


if __name__ == "__main__":
    main()
