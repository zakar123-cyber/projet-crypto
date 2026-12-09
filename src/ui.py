"""
ui.py
Petites fonctions d'affichage "graphique" en console (tableaux colorés,
barres de progression, panneaux) basées sur la librairie `rich`, pour
rendre la sortie des scripts plus lisible qu'une suite de print().

Ce module est un pur confort visuel : si `rich` n'est pas installé, tout
continue de fonctionner normalement, avec un affichage texte brut en
secours (voir RICH_AVAILABLE ci-dessous). Aucun script du projet ne
dépend donc de `rich` pour produire ses résultats (CSV/PNG/HTML) —
seul le rendu dans le terminal change.
"""

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import (
        Progress, BarColumn, TextColumn, TimeElapsedColumn, MofNCompleteColumn,
    )
    RICH_AVAILABLE = True
    console = Console()
except ImportError:
    RICH_AVAILABLE = False
    console = None


def header(title, subtitle=""):
    """Titre de section bien visible (panneau coloré, ou bannière texte en secours)."""
    if RICH_AVAILABLE:
        text = f"[bold]{title}[/bold]"
        if subtitle:
            text += f"\n[dim]{subtitle}[/dim]"
        console.print(Panel(text, border_style="cyan", expand=False))
    else:
        print(f"\n=== {title} ===")
        if subtitle:
            print(subtitle)


def table(title, columns, rows):
    """
    Affiche un tableau. `columns` : liste de noms de colonnes.
    `rows` : liste de séquences de valeurs (converties en str).
    """
    if RICH_AVAILABLE:
        t = Table(title=title, show_lines=False, header_style="bold cyan")
        for col in columns:
            t.add_column(col)
        for row in rows:
            t.add_row(*[str(v) for v in row])
        console.print(t)
    else:
        print(f"\n{title}")
        print(" | ".join(columns))
        print("-" * (len(" | ".join(columns)) + 10))
        for row in rows:
            print(" | ".join(str(v) for v in row))


def new_progress():
    """
    Retourne un objet `Progress` de rich prêt à l'emploi (utiliser avec
    `with`), ou un objet de secours silencieux si rich est absent.
    """
    if RICH_AVAILABLE:
        return Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        )
    return _DummyProgress()


class _DummyProgress:
    """Secours si `rich` n'est pas installé : ne fait rien (pas de barre)."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def add_task(self, description, total=None):
        return 0

    def update(self, task_id, advance=1, **kwargs):
        pass


def success(msg):
    if RICH_AVAILABLE:
        console.print(f"[bold green]OK[/bold green]  {msg}")
    else:
        print(f"[OK] {msg}")


def info(msg):
    if RICH_AVAILABLE:
        console.print(f"[cyan]i[/cyan]  {msg}")
    else:
        print(msg)
