"""[AJOUT KEVATOR] Page Stats d'une compétition : l'équipe de la semaine au-dessus des stats joueurs / équipes.

FM l'a déjà dans ce bloc (CompLeagueStatsBlock : terrain #TOTW, comp.LatestTeamOfTheWeekAwardData ; avant la reprise,
l'équipe type des médias), mais seulement si la grille est « Large » (app.GridBreakpointIsLarge) : on retire cette
condition et on ajoute un titre. Les noms des joueurs sont ceux de FM (cliquables vers leur fiche).
FM n'a pas d'équipe du mois (seulement joueur et manager du mois).

Usage (jeu fermé) : kevator_equipe_semaine.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from club_histoire import Source  # noqa: E402
from langue import texte as L  # noqa: E402

VERSION = 1
PREFIXE = "UIPickerKevatorSemaine"
MODELE = "CompLeagueStatsBlock"
TITRE = L("Équipe de la semaine", "Team of the Week")
SOURCE_TITRE = "CompetitionStatsTile_8x4"   # SIText « body-large-16px-bold » de FM


def premier(t, pred, racine=None):
    return next((r for r in t.walk(racine) if pred(r)), None)


def deplacer(t, r, parent, index):
    ancien = t.parent[r]
    t.elem(ancien)["m_Children"] = [k for k in t.elem(ancien)["m_Children"] if k["rid"] != r]
    t.elem(parent)["m_Children"].insert(index, {"rid": r})
    t.elem(r)["m_Parent"] = {"rid": parent}
    t.parent[r] = parent


def construire(modele, t):
    grand = premier(t, lambda r: t.name(r) == "IsLarge" and typ(t, r) == "SIVisible")
    terrain = grand and premier(t, lambda r: t.name(r) == "TeamOfTheWeekPitchVisible", grand)
    s = Source(SOURCE_TITRE)
    txt = s.t and premier(s.t, lambda r: typ(s.t, r) == "SIText" and "body-large-16px-bold" in (
        s.t.elem(r).get("m_Classes") or []))
    if None in (grand, terrain, txt):
        return ["équipe de la semaine : éléments de FM introuvables (le jeu a changé ?)"]
    parent = t.parent[grand]
    i = t.children(parent).index(grand)
    modele_ve = premier(t, lambda r: typ(t, r) == "VisualElement", terrain)   # VisualElement simple (pas un SIVisible)
    bloc = kc.vide(t, modele_ve, parent, f"{PREFIXE}-v{VERSION}", i)
    t.styles.style(t, bloc, {"flex-shrink": 0, "margin-bottom": 12})
    titre = t.clone(txt, bloc, None, src=s.t)
    sd = t.sd(titre)
    sd["text"], sd["text_UxmlAttributeFlags"], sd["DebugDisplay"] = TITRE, 1, TITRE
    if isinstance(sd.get("TextBinding"), dict):
        sd["TextBinding"]["m_kind"] = 0
        sd["TextBinding"]["m_direct"]["Path"]["m_path"] = ""
    t.styles.style(t, titre, {"margin-bottom": 4})
    deplacer(t, terrain, bloc, 1)
    t.remove(grand)
    return [f"équipe de la semaine au-dessus des stats, tous formats d'écran (v{VERSION})"]


OPTION = kc.Option("kevator_equipe_semaine", "équipe de la semaine", [MODELE], PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
