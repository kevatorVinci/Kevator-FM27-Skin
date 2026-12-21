"""[AJOUT KEVATOR] Boîte à outils commune aux options Kevator (outils\\kevator\\).

Chaque option : une liste de modèles de FM, une fonction construire(modèle, t) qui travaille sur l'ORIGINAL du modèle
(sauvegarde de l'app, backups\\), un préfixe de noms (toutes nos pièces s'appellent PREFIXE…) et un marqueur
backups\\<option>.actif. appliquer = refait depuis l'original ; retirer = modèle d'origine ; etat = ce qui est posé.
Écriture : même mécanisme que les scripts de l'app (sauvegarde_originaux.write_bundle : empreinte notée, l'app reconnaît
le fichier comme le sien).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commun"))
import chemins  # noqa: E402,F401
import sauvegarde_originaux as backup  # noqa: E402
import notes_au_lieu_des_libelles as nb  # noqa: E402
import hierarchie_pyramide as hp  # noqa: E402
from club_page_bas import original  # noqa: E402
import arbre as sm  # noqa: E402
import elements  # noqa: E402,F401  (propriétés de position : top, right, bottom, position)

for _k, _v in {"left": (131089, 3), "top": (131104, 3), "right": (131103, 3), "bottom": (131080, 3),
               "position": (131102, 7), "opacity": (458767, 2), "width": (131105, 3), "height": (131087, 3),
               "border-radius": (262147, 3), "color": (65536, 4), "padding": (262151, 3),
               "flex-direction": (131083, 7), "margin-right": (131092, 3), "margin-left": (131091, 3),
               "align-items": (131073, 7), "justify-content": (131088, 7), "align-self": (131074, 7)}.items():
    sm.PROPRIETES.setdefault(_k, _v)

CENT = {"unit": 2, "value": 100.0}
REMPLIR = {"position": "absolute", "left": 0, "top": 0, "right": 0, "bottom": 0}


class Option:
    def __init__(self, nom, titre, modeles, prefixe, version, construire):
        self.nom, self.titre, self.modeles, self.prefixe = nom, titre, list(modeles), prefixe
        self.version, self.construire = version, construire
        self.marker = os.path.join(backup.BACKUP_DIR, f"{nom}.actif")
        self.marque = f"{prefixe}-v{version}"

    def marques(self, t):
        return [r for r in t.walk() if (t.name(r) or "").startswith(self.prefixe)]

    def a_jour(self, t):
        return any(t.name(r) == self.marque for r in self.marques(t))

    def appliquer(self):
        actuels = {m: hp.ouvrir(m) for m in self.modeles}
        manque = [m for m, o in actuels.items() if o is None]
        if manque:
            print(f"{self.titre} : modèles introuvables ({', '.join(manque)}), rien fait")
            return 1
        if all(self.a_jour(o[3]) for o in actuels.values()):
            print(f"{self.titre} : déjà appliqué (v{self.version})")
        else:
            travail = {m: hp.ouvrir(m, depart_original=True) for m in self.modeles}
            if any(self.marques(o[3]) for o in travail.values()):
                print(f"{self.titre} : pas de sauvegarde d'origine propre, rien fait")
                return 1
            msgs = []
            for m, o in travail.items():
                msgs += self.construire(m, o[3])
            for x in msgs:
                print(f"{self.titre} : {x}")
            if any("introuvable" in x for x in msgs):
                print(f"{self.titre} : rien enregistré")
                return 1
            for bundle, obj, tt, t in travail.values():
                t.finish()
                t.styles.save()
                obj.save_typetree(tt)
                nb._dirty.add(bundle)
            nb.save_all()
        if not nb.DRY_RUN:
            with open(self.marker, "w", encoding="utf-8") as f:
                json.dump({"actif": True, "version": self.version}, f)
        return 0

    def retirer(self):
        if os.path.exists(self.marker) and not nb.DRY_RUN:
            os.remove(self.marker)
        fait = False
        for m in self.modeles:
            o = hp.ouvrir(m)
            if o is None or not self.marques(o[3]):
                continue
            bundle, obj, tt, t = o
            orig = original(bundle, obj)
            if orig is None:
                print(f"{m} : pas de sauvegarde d'origine, rien fait (vérifier les fichiers du jeu dans Steam)")
                continue
            obj.save_typetree(orig)
            sheet = original(bundle, obj, orig["inlineSheet"]["m_PathID"])
            if sheet is not None:
                t.styles.sh, t.styles.changed = sheet, True
                t.styles.save()
            nb._dirty.add(bundle)
            fait = True
            print(f"{m} : remis d'origine")
        if fait:
            nb.save_all()
        else:
            print(f"{self.titre} : rien à retirer")
        return 0

    def etat(self):
        for m in self.modeles:
            o = hp.ouvrir(m)
            if o is None:
                print(f"  {m} : introuvable")
                continue
            noms = sorted({o[3].name(r) for r in self.marques(o[3]) if o[3].name(r).startswith(self.marque)})
            ok = self.a_jour(o[3])
            print(f"  {m} : " + (f"activé (v{self.version})" if ok else
                                 "ancienne version" if self.marques(o[3]) else "d'origine"))
        return 0

    def main(self, argv):
        cmd = argv[1] if len(argv) > 1 else "etat"
        if cmd == "appliquer":
            return self.appliquer()
        if cmd == "retirer":
            return self.retirer()
        if cmd == "si-actif":
            return self.appliquer() if os.path.exists(self.marker) else 0
        return self.etat()


# ---------- pièces communes ----------
def vide(t, modele, parent, nom, index=None, classes=()):
    """VisualElement sans style ni enfant, copié (superficiellement) d'un VisualElement du modèle"""
    r = t.clone_shallow(modele, parent, index)
    t.elem(r)["m_Classes"] = list(classes)
    t.elem(r)["m_RuleIndex"] = -1
    t.sd(r)["name"], t.sd(r)["name_UxmlAttributeFlags"] = nom, 1
    return r


def sans_souris(t, r):
    t.sd(r)["pickingMode"], t.sd(r)["pickingMode_UxmlAttributeFlags"] = 1, 1   # Ignore : les clics passent
