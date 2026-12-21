"""[AJOUT KEVATOR] Page Stats d'une compétition : l'équipe de la semaine au-dessus des stats joueurs / équipes.

FM l'a déjà dans ce bloc (CompLeagueStatsBlock : terrain #TOTW, comp.LatestTeamOfTheWeekAwardData ; avant la reprise,
l'équipe type des médias), mais seulement si la grille est « Large » (app.GridBreakpointIsLarge) : on retire cette
condition et on ajoute un titre. Les noms des joueurs sont ceux de FM (cliquables vers leur fiche).
FM n'a pas d'équipe du mois (seulement joueur et manager du mois).

v2 (2026-12-21) : sous l'équipe de la semaine, le joueur du mois et le manager du mois côte à côte. Ce sont les
tableaux de FM du bloc d'actualité des compétitions (NewsCompetitionBlockAwardsAndTransfers : playersaward /
managersaward = comp.LatestPlayerOfTheMonthAwardData / LatestManagerOfTheMonthAwardData), recopiés sans le reste
(équipe de la semaine de ce bloc = une instance de CompLeagueStatsBlock lui-même : retirée, sinon boucle sans fin).
Même option que l'équipe de la semaine : elles touchent le même modèle (une option = refaite depuis l'original).

Usage (jeu fermé) : kevator_equipe_semaine.py appliquer | retirer | etat | si-actif [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kevator_commun as kc  # noqa: E402
from hierarchie_pyramide import typ  # noqa: E402
from club_histoire import Source, copier  # noqa: E402
from langue import texte as L  # noqa: E402

VERSION = 2
PREFIXE = "UIPickerKevatorSemaine"
MODELE = "CompLeagueStatsBlock"
TITRE = L("Équipe de la semaine", "Team of the Week")
SOURCE_TITRE = "CompetitionStatsTile_8x4"   # SIText « body-large-16px-bold » de FM
SOURCE_MOIS = "NewsCompetitionBlockAwardsAndTransfers"   # joueur / manager du mois (tableaux de FM)
GARDES_MOIS = ("PlayersAwardVisible", "ManagersAwardVisible")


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
    msg_mois = joueur_du_mois(t, parent, t.children(parent).index(bloc) + 1, modele_ve)
    return [f"équipe de la semaine au-dessus des stats, tous formats d'écran (v{VERSION})", msg_mois]


def joueur_du_mois(t, parent, index, modele_ve):
    """v2 : joueur et manager du mois de FM, côte à côte, sous l'équipe de la semaine"""
    s = Source(SOURCE_MOIS)
    racine = s.t and premier(s.t, lambda r: typ(s.t, r) == "ComponentElement")
    actif = racine and premier(s.t, lambda r: t_nom(s.t, r) == "Active", racine)
    if actif is None or any(premier(s.t, lambda r, n=n: t_nom(s.t, r) == n, actif) is None for n in GARDES_MOIS):
        return "joueur / manager du mois : éléments de FM introuvables (le jeu a changé ?)"
    bloc = kc.vide(t, modele_ve, parent, f"{PREFIXE}-mois", index)
    t.styles.style(t, bloc, {"flex-shrink": 0, "margin-bottom": 12})
    copie = copier(t, s, racine, bloc)   # composant : ses remappeurs (playersaward, managersaward) suivent
    t.sd(copie)["name"], t.sd(copie)["name_UxmlAttributeFlags"] = f"{PREFIXE}-mois-composant", 1
    t.elem(copie)["m_Classes"], t.elem(copie)["m_RuleIndex"] = [], -1
    vue = premier(t, lambda r: typ(t, r) == "SIScrollView", copie)
    actif2 = premier(t, lambda r: t.name(r) == "Active", copie)
    deplacer(t, actif2, copie, len(t.children(copie)))   # hors du défilement et de l'aiguillage « compétition finie »
    t.remove(vue)
    for k in list(t.children(actif2)):   # seulement joueur et manager du mois (pas l'équipe : boucle sans fin)
        if t.name(k) not in GARDES_MOIS:
            t.remove(k)
    for k in list(t.walk(actif2)):
        if (t.name(k) or "").startswith("HorizontalDivider"):
            t.remove(k)
    t.elem(actif2)["m_Classes"], t.elem(actif2)["m_RuleIndex"] = [], -1
    t.styles.style(t, actif2, {"flex-direction": "row", "flex-shrink": 0})
    for k in t.children(actif2):
        t.styles.style(t, k, {"flex-grow": 1, "flex-basis": 0, "margin-right": 12})
    # plus aucune instance de CompLeagueStatsBlock dans la copie : on retire aussi sa ligne m_Usings
    restants = {t.elem(x).get("m_TemplateAlias") for x in t.walk()} - {None, ""}
    t.tt["m_Usings"] = [u for u in t.tt.get("m_Usings") or [] if u.get("alias") in restants]
    return "joueur et manager du mois sous l'équipe de la semaine"


def t_nom(t, r):
    return t.name(r) or ""


OPTION = kc.Option("kevator_equipe_semaine", "équipe de la semaine", [MODELE], PREFIXE, VERSION, construire)

if __name__ == "__main__":
    sys.exit(OPTION.main(sys.argv))
