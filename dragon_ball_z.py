import math
import os
import random
import sys
from dataclasses import dataclass

import pygame

# =====================================================================
# 1. CONSTANTES
# =====================================================================
LARGEUR, HAUTEUR = 800, 600
FPS = 60

NOIR = (15, 20, 35)
BLANC = (240, 240, 240)
GRIS = (95, 100, 120)
ORANGE_GOKU = (255, 120, 0)
VIOLET_FREEZER = (175, 60, 210)
ROUGE = (230, 60, 60)
ROUGE_CLAIR = (255, 110, 110)
DORE = (255, 215, 0)
VERT = (80, 220, 100)
CYAN = (80, 220, 255)
JAUNE = (255, 230, 80)
BLEU_CLAIR = (140, 200, 255)

# Tailles d'affichage (le sprite est redimensionné à cette taille)
TAILLE_JOUEUR = (56, 56)
TAILLE_ENNEMI = (48, 48)

# --- Progression (phase 1 : 5 vagues/niveaux, puis boss) ---------------
DUREE_NIVEAU = 60.0            # 2 min 30 par vague (en secondes)
DUREE_TRANSITION = 3.0          # écran "NIVEAU X" (en secondes)
BONUS_VITESSE_PAR_NIVEAU = 0.5  # +50 % de la vitesse de base à chaque niveau
PV_ENNEMI_BASE = 30

# --- Joueur : tirs, ki, bonus -------------------------------------------
KI_MAX = 100
REGEN_KI = 0.05                 # ki regagné par frame
KI_PAR_ENNEMI = 4               # ki gagné par ennemi vaincu
COOLDOWN_TIR = 15               # frames entre deux Kikoha
DEGATS_KIKOHA = 12
COUT_KAMEHAMEHA = 40
DEGATS_KAMEHAMEHA = 70
COUT_GENKIDAMA = 80
DEGATS_GENKIDAMA = 90
RAYON_GENKIDAMA = 180           # rayon R de la zone de dégâts (pixels)
BOUCLIER_PAR_BONUS = 40
BOUCLIER_MAX = 80
SENZU_MAX = 3
PROBA_DROP = 0.22               # chance de bonus à chaque ennemi vaincu

# Dossier des assets, à côté de ce fichier : ./assets/
DOSSIER_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


# =====================================================================
# 2. OUTILS : IMAGES, POLICES, TEXTE
# =====================================================================
_cache_images = {}
_polices = {}


def charger_image(nom_fichier, taille=None, alpha=True):
    """Charge assets/<nom_fichier> et le redimensionne (None si absent)."""
    cle = (nom_fichier, taille, alpha)
    if cle in _cache_images:
        return _cache_images[cle]

    image = None
    chemin = os.path.join(DOSSIER_ASSETS, nom_fichier)
    if os.path.exists(chemin):
        try:
            image = pygame.image.load(chemin)
            image = image.convert_alpha() if alpha else image.convert()
            if taille:
                image = pygame.transform.smoothscale(image, taille)
        except pygame.error:
            image = None

    _cache_images[cle] = image
    return image


def charger_premiere(noms, taille=None, alpha=True):
    """Renvoie la première image existante de la liste (sinon None)."""
    for nom in noms:
        image = charger_image(nom, taille, alpha)
        if image is not None:
            return image
    return None


def candidats_niveau(base, numero):
    """Fichiers à essayer, du plus précis au plus général.

    Niveau 1 : goku.png | Niveau 3 : goku_niv3.png puis goku.png.
    """
    if numero <= 1:
        return [f"{base}.png"]
    return [f"{base}_niv{numero}.png", f"{base}.png"]


def melanger(c1, c2, t):
    """Mélange deux couleurs (t=0 -> c1, t=1 -> c2)."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def obtenir_police(taille):
    if taille not in _polices:
        _polices[taille] = pygame.font.SysFont("consolas", taille, bold=True)
    return _polices[taille]


def ecrire(ecran, texte, taille, couleur, pos, centre=False):
    surface = obtenir_police(taille).render(texte, True, couleur)
    rect = surface.get_rect(center=pos) if centre else surface.get_rect(topleft=pos)
    ecran.blit(surface, rect)
    return rect


def dessiner_barre(ecran, x, y, largeur, hauteur, ratio, couleur, texte=None):
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(ecran, (50, 25, 25), (x, y, largeur, hauteur))
    pygame.draw.rect(ecran, couleur, (x, y, int(largeur * ratio), hauteur))
    pygame.draw.rect(ecran, BLANC, (x, y, largeur, hauteur), 1)
    if texte:
        ecrire(ecran, texte, 14, BLANC, (x + largeur // 2, y + hauteur // 2), centre=True)


# =====================================================================
# 3. NIVEAUX (= VAGUES) ET FOND
# =====================================================================
@dataclass(frozen=True)
class Niveau:
    numero: int
    nom: str
    couleur_fond: tuple      # utilisée si l'image de fond est absente
    couleur_ennemi: tuple    # utilisée si le sprite ennemi est absent

    @property
    def multiplicateur_vitesse(self):
        # N1 : x1.0 | N2 : x1.5 | N3 : x2.0 | N4 : x2.5 | N5 : x3.0
        return 1.0 + BONUS_VITESSE_PAR_NIVEAU * (self.numero - 1)

    @property
    def pv_ennemi(self):
        return PV_ENNEMI_BASE + 5 * (self.numero - 1)


NIVEAUX = [
    Niveau(1, "Planète Namek",       NOIR,          VIOLET_FREEZER),
    Niveau(2, "Village Namek",       (15, 45, 35),  (230, 60, 60)),
    Niveau(3, "Vaisseau de Freezer", (40, 20, 50),  (60, 190, 90)),
    Niveau(4, "Espace",              (5, 5, 20),    (60, 160, 230)),
    Niveau(5, "Arène finale",        (60, 15, 15),  (250, 190, 40)),
]


class Fond:
    """Fond d'écran avec défilement vertical (vitesse=0 -> fixe)."""
    def __init__(self, noms, couleur, vitesse=2):
        self.image = charger_premiere(noms, (LARGEUR, HAUTEUR), alpha=False)
        self.couleur = couleur
        self.vitesse = vitesse
        self.decalage = 0

    @classmethod
    def pour_niveau(cls, niveau):
        return cls(candidats_niveau("fond", niveau.numero), niveau.couleur_fond)

    def mettre_a_jour(self):
        self.decalage = (self.decalage + self.vitesse) % HAUTEUR

    def dessiner(self, ecran):
        if self.image is None:
            ecran.fill(self.couleur)
            return
        ecran.blit(self.image, (0, self.decalage))
        ecran.blit(self.image, (0, self.decalage - HAUTEUR))


# =====================================================================
# 4. CLASSE MÈRE : ENTITE
# =====================================================================
class Entite:
    """Base de tout ce qui s'affiche : position flottante, rect, hitbox, PV."""
    def __init__(self, x, y, taille, pv, vitesse, couleur, image_fichier=None):
        largeur, hauteur = taille
        self.x = float(x)
        self.y = float(y)
        self.pv = pv
        self.pv_max = pv
        self.vitesse = vitesse
        self.couleur = couleur
        self.actif = True
        self.rect = pygame.Rect(int(x), int(y), largeur, hauteur)
        # image_fichier : None, un nom de fichier, ou une liste de candidats
        if image_fichier is None:
            self.image = None
        else:
            noms = [image_fichier] if isinstance(image_fichier, str) else image_fichier
            self.image = charger_premiere(noms, taille)

    @property
    def hitbox(self):
        """Zone de collision plus petite que le sprite (plus équitable)."""
        return self.rect.inflate(-self.rect.width * 0.3, -self.rect.height * 0.3)

    def mettre_a_jour_rect(self):
        self.rect.x = int(self.x)
        self.rect.y = int(self.y)

    def subir_degats(self, degats):
        self.pv -= degats
        if self.pv <= 0:
            self.pv = 0
            self.actif = False

    def deplacer(self):
        """Méthode polymorphe redéfinie dans les sous-classes."""
        pass

    def dessiner(self, ecran):
        if self.image is not None:
            ecran.blit(self.image, self.rect)
        else:
            self.dessiner_forme(ecran)

    def dessiner_forme(self, ecran):
        """Forme géométrique de secours (sans sprite). Surchargée par type."""
        pygame.draw.rect(ecran, self.couleur, self.rect)


# =====================================================================
# 5. PROJECTILES (POLYMORPHISME : chaque tir gère son propre impact)
# =====================================================================
class ExplosionZone:
    """Zone de dégâts circulaire (Genkidama).

    Algorithme AoE : au moment de l'explosion, on compare la distance
    euclidienne entre le centre de l'explosion et le centre de chaque ennemi.
    Si distance <= rayon R, l'ennemi subit les dégâts.
    """
    DUREE = 24  # frames d'animation

    def __init__(self, centre, rayon, degats, ennemis):
        self.centre = centre
        self.rayon = rayon
        self.age = 0
        self.actif = True
        for ennemi in ennemis:
            distance = math.hypot(ennemi.rect.centerx - centre[0],
                                  ennemi.rect.centery - centre[1])
            if distance <= rayon:
                ennemi.subir_degats(degats)

    def mettre_a_jour(self):
        self.age += 1
        if self.age >= self.DUREE:
            self.actif = False

    def dessiner(self, ecran):
        progres = self.age / self.DUREE
        r = int(self.rayon * (0.4 + 0.6 * progres))
        surface = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        alpha = int(170 * (1 - progres))
        pygame.draw.circle(surface, (*BLEU_CLAIR, alpha), (r, r), r)
        pygame.draw.circle(surface, (255, 255, 255, alpha), (r, r), r, 4)
        ecran.blit(surface, (self.centre[0] - r, self.centre[1] - r))


class Projectile(Entite):
    IMAGE = None
    traverse = False  # True : le tir n'est pas détruit au premier impact

    def __init__(self, cx, cy, vx, vy, taille, degats, couleur):
        super().__init__(cx - taille[0] / 2, cy - taille[1] / 2, taille, 1, 0,
                         couleur, self.IMAGE)
        self.vx = vx
        self.vy = vy
        self.degats = degats

    def deplacer(self):
        self.x += self.vx
        self.y += self.vy
        self.mettre_a_jour_rect()
        if (self.rect.bottom < -160 or self.rect.top > HAUTEUR
                or self.rect.right < 0 or self.rect.left > LARGEUR):
            self.actif = False

    def mettre_a_jour(self, jeu):
        """Appelée chaque frame (les sous-classes peuvent exploser, etc.)."""
        self.deplacer()

    def sur_impact(self, ennemi, jeu):
        """Comportement à l'impact. Par défaut : dégâts puis disparition."""
        ennemi.subir_degats(self.degats)
        self.actif = False

    def dessiner_forme(self, ecran):
        pygame.draw.ellipse(ecran, self.couleur, self.rect)


class Kikoha(Projectile):
    """Boule d'énergie de base (vx != 0 pour les tirs latéraux)."""
    IMAGE = "kikoha.png"

    def __init__(self, cx, cy, degats, vx=0):
        super().__init__(cx, cy, vx, -11, (12, 22), degats, JAUNE)


class Kamehameha(Projectile):
    """Rayon perforant : traverse les ennemis, chacun n'est touché qu'une fois."""
    IMAGE = "kamehameha.png"
    traverse = True

    def __init__(self, cx, cy, degats):
        super().__init__(cx, cy, 0, -16, (44, 140), degats, CYAN)
        self.deja_touches = set()

    def sur_impact(self, ennemi, jeu):
        if id(ennemi) not in self.deja_touches:
            self.deja_touches.add(id(ennemi))
            ennemi.subir_degats(self.degats)
        # pas de self.actif = False : le rayon continue sa route

    def dessiner_forme(self, ecran):
        pygame.draw.rect(ecran, self.couleur, self.rect, border_radius=18)
        pygame.draw.rect(ecran, BLANC, self.rect.inflate(-24, -30), border_radius=10)


class Genkidama(Projectile):
    """Boule lente : explose à l'impact ou en haut de l'écran (zone circulaire)."""
    IMAGE = "genkidama.png"
    Y_EXPLOSION = 200

    def __init__(self, cx, cy, degats):
        super().__init__(cx, cy, 0, -3.5, (70, 70), degats, BLEU_CLAIR)

    def exploser(self, jeu):
        if self.actif:
            self.actif = False
            jeu.explosions.append(
                ExplosionZone(self.rect.center, RAYON_GENKIDAMA, self.degats, jeu.ennemis))

    def mettre_a_jour(self, jeu):
        self.deplacer()
        if self.rect.centery <= self.Y_EXPLOSION:
            self.exploser(jeu)

    def sur_impact(self, ennemi, jeu):
        self.exploser(jeu)

    def dessiner_forme(self, ecran):
        pygame.draw.circle(ecran, self.couleur, self.rect.center, self.rect.width // 2)
        pygame.draw.circle(ecran, BLANC, self.rect.center, self.rect.width // 4)


# =====================================================================
# 6. JOUEUR : SON GOKU
# =====================================================================
class Joueur(Entite):
    def __init__(self, nom, pv, vitesse, attaque, defense, couleur, prefixe_image):
        super().__init__(LARGEUR // 2 - TAILLE_JOUEUR[0] // 2, HAUTEUR - 80,
                         TAILLE_JOUEUR, pv, vitesse, couleur,
                         candidats_niveau(prefixe_image, 1))
        self.nom = nom
        self.attaque = attaque          # multiplicateur de dégâts
        self.defense = defense
        self.prefixe_image = prefixe_image
        self.couleur_base = couleur
        self.niveau_actuel = 1
        # --- Ressources transférées à la phase 2 (duel) ---
        self.ki = 20.0
        self.bouclier = 0
        self.senzus = 0
        # --- Attaques débloquées en jeu ---
        self.tirs_lateraux = False
        self.kamehameha = False
        self.genkidama = False
        # --- Divers ---
        self.cooldown_tir = 0
        self.cooldown_special = 0
        self.mode_souris = False

    # ---- apparence ----------------------------------------------------
    def changer_apparence(self, numero_niveau):
        """Sprite du niveau (goku_niv2.png...). Sans image : teinte dorée."""
        self.niveau_actuel = numero_niveau
        self.image = charger_premiere(
            candidats_niveau(self.prefixe_image, numero_niveau), self.rect.size)
        self.couleur = melanger(self.couleur_base, DORE, 0.2 * (numero_niveau - 1))

    def dessiner(self, ecran):
        super().dessiner(ecran)
        if self.bouclier > 0:
            pygame.draw.circle(ecran, CYAN, self.rect.center, 42, 2)

    def dessiner_forme(self, ecran):
        pygame.draw.rect(ecran, self.couleur, self.rect, border_radius=6)
        pygame.draw.circle(ecran, (255, 220, 180), (self.rect.centerx, self.rect.top + 12), 10)

    # ---- déplacement : clavier (flèches / ZQSD) ou souris ---------------
    def gerer_deplacement(self, touches, souris):
        dx = int(touches[pygame.K_RIGHT] or touches[pygame.K_d]) \
            - int(touches[pygame.K_LEFT] or touches[pygame.K_q])
        dy = int(touches[pygame.K_DOWN] or touches[pygame.K_s]) \
            - int(touches[pygame.K_UP] or touches[pygame.K_z])

        if dx or dy:
            # Le clavier reprend la main ; on normalise pour que la diagonale
            # ne soit pas plus rapide
            self.mode_souris = False
            v = pygame.math.Vector2(dx, dy).normalize() * self.vitesse
            self.x += v.x
            self.y += v.y
        elif self.mode_souris:
            # Mode souris : on rejoint le curseur à vitesse limitée
            vers = pygame.math.Vector2(souris[0] - self.rect.centerx,
                                       souris[1] - self.rect.centery)
            vmax = self.vitesse * 1.6
            if vers.length() > vmax:
                vers.scale_to_length(vmax)
            self.x += vers.x
            self.y += vers.y

        # Maintien dans les bordures (le haut est réservé au HUD)
        self.x = max(0, min(LARGEUR - self.rect.width, self.x))
        self.y = max(50, min(HAUTEUR - self.rect.height, self.y))
        self.mettre_a_jour_rect()

    def mettre_a_jour_timers(self):
        self.cooldown_tir = max(0, self.cooldown_tir - 1)
        self.cooldown_special = max(0, self.cooldown_special - 1)
        self.gagner_ki(REGEN_KI)

    # ---- ressources -----------------------------------------------------
    def gagner_ki(self, quantite):
        self.ki = min(KI_MAX, self.ki + quantite)

    def utiliser_senzu(self):
        """Haricot Senzu : rend 50 % des PV max. Renvoie un message d'erreur sinon."""
        if self.senzus <= 0:
            return "Aucun Haricot Senzu"
        if self.pv >= self.pv_max:
            return "PV déjà au maximum"
        self.senzus -= 1
        self.pv = min(self.pv_max, self.pv + self.pv_max // 2)
        return None

    def subir_degats(self, degats):
        """Défense -> puis le bouclier absorbe -> le reste retire des PV."""
        degats = max(5, degats - self.defense)
        absorbe = min(self.bouclier, degats)
        self.bouclier -= absorbe
        reste = degats - absorbe
        if reste > 0:
            super().subir_degats(reste)

    # ---- attaques -------------------------------------------------------
    def tirer(self, jeu):
        """Kikoha de base (+ 2 tirs en diagonale si les tirs latéraux sont débloqués)."""
        if self.cooldown_tir > 0:
            return
        self.cooldown_tir = COOLDOWN_TIR
        cx, haut = self.rect.centerx, self.rect.top
        degats = DEGATS_KIKOHA * self.attaque
        jeu.projectiles.append(Kikoha(cx, haut, degats))
        if self.tirs_lateraux:
            for vx in (-4, 4):
                jeu.projectiles.append(Kikoha(cx, haut + 10, degats * 0.7, vx))

    def lancer_kamehameha(self, jeu):
        if not self.kamehameha:
            return "Kamehameha pas encore débloqué"
        if self.ki < COUT_KAMEHAMEHA:
            return "Ki insuffisant"
        if self.cooldown_special > 0:
            return None
        self.ki -= COUT_KAMEHAMEHA
        self.cooldown_special = 30
        jeu.projectiles.append(
            Kamehameha(self.rect.centerx, self.rect.top - 70, DEGATS_KAMEHAMEHA * self.attaque))
        return None

    def lancer_genkidama(self, jeu):
        if not self.genkidama:
            return "Genkidama pas encore débloquée"
        if self.ki < COUT_GENKIDAMA:
            return "Ki insuffisant"
        if self.cooldown_special > 0:
            return None
        self.ki -= COUT_GENKIDAMA
        self.cooldown_special = 60
        jeu.projectiles.append(
            Genkidama(self.rect.centerx, self.rect.top - 40, DEGATS_GENKIDAMA * self.attaque))
        return None


class Goku(Joueur):
    def __init__(self):
        super().__init__("Son Goku", pv=150, vitesse=6, attaque=1.0, defense=4,
                         couleur=ORANGE_GOKU, prefixe_image="goku")


# =====================================================================
# 7. ENNEMIS (la trajectoire est dans deplacer() : polymorphisme)
# =====================================================================
class Ennemi(Entite):
    def __init__(self, x, y, pv, vitesse, degats_contact, couleur, image_fichier=None):
        super().__init__(x, y, TAILLE_ENNEMI, pv, vitesse, couleur, image_fichier)
        self.degats_contact = degats_contact

    def dessiner_forme(self, ecran):
        r = self.rect
        pygame.draw.polygon(ecran, self.couleur,
                            [(r.left, r.top), (r.right, r.top), (r.centerx, r.bottom)])


class EnnemiLineaire(Ennemi):
    """Soldat de Freezer : descente en ligne droite."""
    VITESSE_BASE = 3

    def __init__(self, x, y, niveau):
        super().__init__(x, y, pv=niveau.pv_ennemi,
                         vitesse=self.VITESSE_BASE * niveau.multiplicateur_vitesse,
                         degats_contact=25, couleur=niveau.couleur_ennemi,
                         image_fichier=candidats_niveau("ennemi", niveau.numero))

    def deplacer(self):
        self.y += self.vitesse
        self.mettre_a_jour_rect()
        if self.rect.top > HAUTEUR:
            self.actif = False


class EnnemiSinus(Ennemi):
    """Descente en zigzag sinusoïdal (apparaît à partir du niveau 3)."""
    AMPLITUDE = 70

    def __init__(self, x, y, niveau):
        super().__init__(x, y, pv=niveau.pv_ennemi,
                         vitesse=EnnemiLineaire.VITESSE_BASE * niveau.multiplicateur_vitesse,
                         degats_contact=25,
                         couleur=melanger(niveau.couleur_ennemi, BLANC, 0.35),
                         image_fichier=candidats_niveau("ennemi_sinus", niveau.numero)
                         + candidats_niveau("ennemi", niveau.numero))
        marge = self.AMPLITUDE
        self.x0 = min(max(x, marge), LARGEUR - TAILLE_ENNEMI[0] - marge)
        self.phase = random.uniform(0, math.tau)

    def deplacer(self):
        self.y += self.vitesse
        self.x = self.x0 + self.AMPLITUDE * math.sin(self.y * 0.03 + self.phase)
        self.mettre_a_jour_rect()
        if self.rect.top > HAUTEUR:
            self.actif = False


# =====================================================================
# 8. BONUS LARGUÉS (appliquer() est polymorphe)
# =====================================================================
class Bonus(Entite):
    LETTRE = "?"
    COULEUR = BLANC
    IMAGE = None

    def __init__(self, cx, cy):
        super().__init__(cx - 15, cy - 15, (30, 30), 1, 2, self.COULEUR, self.IMAGE)

    def deplacer(self):
        self.y += self.vitesse
        self.mettre_a_jour_rect()
        if self.rect.top > HAUTEUR:
            self.actif = False

    def appliquer(self, joueur):
        """Applique l'effet au joueur et renvoie le message à afficher."""
        raise NotImplementedError

    @staticmethod
    def debloquer(joueur, attribut, message):
        """Débloque une attaque ; si elle l'est déjà, le bonus recharge du ki."""
        if not getattr(joueur, attribut):
            setattr(joueur, attribut, True)
            return message
        joueur.gagner_ki(25)
        return "Ki +25"

    def dessiner_forme(self, ecran):
        pygame.draw.circle(ecran, self.couleur, self.rect.center, 15)
        pygame.draw.circle(ecran, BLANC, self.rect.center, 15, 2)
        ecrire(ecran, self.LETTRE, 18, NOIR, self.rect.center, centre=True)


class BonusSenzu(Bonus):
    LETTRE, COULEUR, IMAGE = "S", VERT, "bonus_senzu.png"

    def appliquer(self, joueur):
        if joueur.senzus >= SENZU_MAX:
            return "Senzu au maximum"
        joueur.senzus += 1
        return "Haricot Senzu récupéré (touche V)"


class BonusBouclier(Bonus):
    LETTRE, COULEUR, IMAGE = "B", CYAN, "bonus_bouclier.png"

    def appliquer(self, joueur):
        joueur.bouclier = min(BOUCLIER_MAX, joueur.bouclier + BOUCLIER_PAR_BONUS)
        return "Bouclier d'énergie !"


class BonusTirsLateraux(Bonus):
    LETTRE, COULEUR, IMAGE = "L", ORANGE_GOKU, "bonus_lateral.png"

    def appliquer(self, joueur):
        return self.debloquer(joueur, "tirs_lateraux", "Tirs latéraux débloqués !")


class BonusKamehameha(Bonus):
    LETTRE, COULEUR, IMAGE = "K", BLEU_CLAIR, "bonus_kamehameha.png"

    def appliquer(self, joueur):
        return self.debloquer(joueur, "kamehameha", "Kamehameha débloqué ! (X / clic droit)")


class BonusGenkidama(Bonus):
    LETTRE, COULEUR, IMAGE = "G", ROUGE_CLAIR, "bonus_genkidama.png"

    def appliquer(self, joueur):
        return self.debloquer(joueur, "genkidama", "Genkidama débloquée ! (touche C)")


# (type de bonus, poids de tirage)
TABLE_BONUS = [(BonusSenzu, 2.5), (BonusBouclier, 2), (BonusTirsLateraux, 2),
               (BonusKamehameha, 2), (BonusGenkidama, 1.5)]


def creer_bonus_aleatoire(cx, cy):
    types, poids = zip(*TABLE_BONUS)
    return random.choices(types, weights=poids)[0](cx, cy)


# =====================================================================
# 9. PHASE 2 : DUEL DE BOSS AU TOUR PAR TOUR
# =====================================================================
class Boss(Entite):
    """Freezer, contrôlé par l'ordinateur (IA dans choisir_action)."""
    PV = 350

    def __init__(self):
        super().__init__(560, 70, (150, 150), self.PV, 0, (235, 235, 245), ["freezer.png"])
        self.ki = 0
        self.en_defense = False

    def dessiner_forme(self, ecran):
        r = self.rect
        pygame.draw.rect(ecran, self.couleur, r.inflate(-30, 0), border_radius=14)
        pygame.draw.circle(ecran, VIOLET_FREEZER, (r.centerx, r.top + 35), 38)
        pygame.draw.circle(ecran, ROUGE, (r.centerx - 14, r.top + 32), 6)
        pygame.draw.circle(ecran, ROUGE, (r.centerx + 14, r.top + 32), 6)

    def choisir_action(self):
        """IA : accumule du ki puis frappe fort. Renvoie (type, nom, dégâts)."""
        if self.ki >= 80:
            self.ki -= 80
            return "attaque", "la Death Ball", 55
        if self.ki >= 40 and random.random() < 0.6:
            self.ki -= 40
            return "attaque", "le Rayon mortel", 30
        if self.pv < self.pv_max * 0.35 and random.random() < 0.3:
            return "garde", "", 0
        self.ki += 15
        return "attaque", "un coup de queue", random.randint(14, 22)


class Duel:
    """État de la phase 2. Reçoit directement l'objet Joueur de la phase 1 :
    PV restants, ki, bouclier, Senzus et attaques débloquées sont donc
    conservés sans aucune copie."""

    def __init__(self, joueur):
        self.joueur = joueur
        self.boss = Boss()
        self.tour = "JOUEUR"          # "JOUEUR", "BOSS" ou "FIN"
        self.delai = 70               # frames d'attente (le temps de lire)
        self.menu = "PRINCIPAL"       # "PRINCIPAL", "SPECIAL", "RESSOURCES"
        self.index = 0
        self.messages = ["Freezer apparaît !", "Duel final : choisis ton action."]
        self.defense_joueur = False
        self.resultat_prevu = None
        self.resultat = None          # "VICTOIRE" ou "GAME_OVER" une fois terminé

    def ajouter(self, texte):
        self.messages.append(texte)
        self.messages = self.messages[-5:]

    # ---- menus ----------------------------------------------------------
    def options(self):
        """Liste de (libellé, action, raison_d_indisponibilité ou None)."""
        j = self.joueur
        if self.menu == "PRINCIPAL":
            return [("Attaque directe", "attaque", None),
                    ("Technique spéciale >", "menu_special", None),
                    ("Défense", "defense", None),
                    ("Ressources >", "menu_ressources", None)]
        if self.menu == "SPECIAL":
            kame = None if j.kamehameha and j.ki >= COUT_KAMEHAMEHA else \
                ("verrouillé" if not j.kamehameha else "ki insuffisant")
            geni = None if j.genkidama and j.ki >= COUT_GENKIDAMA else \
                ("verrouillée" if not j.genkidama else "ki insuffisant")
            return [(f"Kamehameha (ki {COUT_KAMEHAMEHA})", "kamehameha", kame),
                    (f"Genkidama (ki {COUT_GENKIDAMA})", "genkidama", geni),
                    ("Retour", "retour", None)]
        senzu = "aucun Senzu" if j.senzus <= 0 else ("PV déjà au maximum" if j.pv >= j.pv_max else None)
        return [(f"Haricot Senzu (x{j.senzus})", "senzu", senzu),
                ("Concentrer le ki (+35)", "concentrer", None),
                ("Retour", "retour", None)]

    def gerer_touche(self, touche):
        if self.tour != "JOUEUR" or self.delai > 0:
            return
        options = self.options()
        if touche in (pygame.K_UP, pygame.K_z):
            self.index = (self.index - 1) % len(options)
        elif touche in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % len(options)
        elif touche in (pygame.K_RETURN, pygame.K_SPACE):
            self.valider(options[self.index])
        elif touche in (pygame.K_ESCAPE, pygame.K_BACKSPACE) and self.menu != "PRINCIPAL":
            self.menu, self.index = "PRINCIPAL", 0

    def valider(self, option):
        _, action, indisponible = option
        if indisponible:
            self.ajouter(f"Impossible : {indisponible}")
            return
        if action == "menu_special":
            self.menu, self.index = "SPECIAL", 0
        elif action == "menu_ressources":
            self.menu, self.index = "RESSOURCES", 0
        elif action == "retour":
            self.menu, self.index = "PRINCIPAL", 0
        else:
            self.executer(action)

    # ---- tour du joueur -------------------------------------------------
    def executer(self, action):
        j, b = self.joueur, self.boss
        # Si Freezer s'est mis en garde, nos dégâts sont réduits de moitié
        facteur = 0.5 if b.en_defense else 1.0

        def frapper(base):
            return int(base * j.attaque * random.uniform(0.9, 1.1) * facteur)

        if action == "attaque":
            degats = frapper(25)
            b.subir_degats(degats)
            j.gagner_ki(12)
            self.ajouter(f"Goku frappe Freezer : -{degats} PV")
        elif action == "kamehameha":
            j.ki -= COUT_KAMEHAMEHA
            degats = frapper(70)
            b.subir_degats(degats)
            self.ajouter(f"KAMEHAMEHA ! -{degats} PV")
        elif action == "genkidama":
            j.ki -= COUT_GENKIDAMA
            degats = frapper(140)
            b.subir_degats(degats)
            self.ajouter(f"GENKIDAMA ! -{degats} PV")
        elif action == "defense":
            self.defense_joueur = True
            j.gagner_ki(15)
            self.ajouter("Goku se met en garde (+15 ki)")
        elif action == "senzu":
            j.senzus -= 1
            j.pv = min(j.pv_max, j.pv + int(j.pv_max * 0.6))
            self.ajouter("Goku mange un Haricot Senzu : PV restaurés")
        elif action == "concentrer":
            j.gagner_ki(35)
            self.ajouter("Goku concentre son ki (+35)")

        b.en_defense = False
        self.menu, self.index = "PRINCIPAL", 0
        if b.pv <= 0:
            self.tour, self.resultat_prevu, self.delai = "FIN", "VICTOIRE", 90
        else:
            self.tour, self.delai = "BOSS", 70

    # ---- tour du boss ---------------------------------------------------
    def tour_boss(self):
        j, b = self.joueur, self.boss
        genre, nom, degats = b.choisir_action()
        if genre == "garde":
            b.en_defense = True
            self.ajouter("Freezer se met en garde (tes dégâts seront réduits)")
        else:
            degats = int(degats * random.uniform(0.9, 1.1))
            if self.defense_joueur:
                degats = int(degats * 0.4)
            pv_avant, bouclier_avant = j.pv, j.bouclier
            j.subir_degats(degats)  # défense du joueur puis bouclier puis PV
            texte = f"Freezer utilise {nom} : -{pv_avant - j.pv} PV"
            if bouclier_avant > j.bouclier:
                texte += f" (bouclier -{bouclier_avant - j.bouclier})"
            self.ajouter(texte)
        self.defense_joueur = False
        if j.pv <= 0:
            self.tour, self.resultat_prevu, self.delai = "FIN", "GAME_OVER", 90
        else:
            self.tour, self.delai = "JOUEUR", 30

    def mettre_a_jour(self):
        if self.delai > 0:
            self.delai -= 1
            return
        if self.tour == "BOSS":
            self.tour_boss()
        elif self.tour == "FIN":
            self.resultat = self.resultat_prevu

    # ---- affichage ------------------------------------------------------
    def dessiner(self, ecran):
        j, b = self.joueur, self.boss
        b.dessiner(ecran)

        zone = pygame.Rect(110, 240, 110, 110)
        image = charger_premiere(candidats_niveau(j.prefixe_image, j.niveau_actuel), zone.size)
        if image is not None:
            ecran.blit(image, zone)
        else:
            pygame.draw.rect(ecran, j.couleur, zone, border_radius=8)
            pygame.draw.circle(ecran, (255, 220, 180), (zone.centerx, zone.top + 24), 20)
        if j.bouclier > 0:
            pygame.draw.circle(ecran, CYAN, zone.center, 70, 3)

        # Barres du joueur (gauche) et du boss (droite)
        ecrire(ecran, j.nom, 18, ORANGE_GOKU, (20, 12))
        dessiner_barre(ecran, 20, 34, 300, 20, j.pv / j.pv_max, VERT, f"PV {j.pv}/{j.pv_max}")
        dessiner_barre(ecran, 20, 58, 300, 12, j.ki / KI_MAX, CYAN, f"Ki {int(j.ki)}")
        ecrire(ecran, f"Bouclier {int(j.bouclier)}   Senzu x{j.senzus}", 16, BLANC, (20, 76))
        ecrire(ecran, "Freezer", 18, VIOLET_FREEZER, (480, 12))
        dessiner_barre(ecran, 480, 34, 300, 20, b.pv / b.pv_max, ROUGE, f"PV {b.pv}/{b.pv_max}")
        dessiner_barre(ecran, 480, 58, 300, 12, b.ki / KI_MAX, VIOLET_FREEZER, f"Ki {b.ki}")
        if b.en_defense:
            ecrire(ecran, "En garde", 16, JAUNE, (480, 76))

        # Panneau du bas : journal à gauche, menu à droite
        pygame.draw.rect(ecran, (10, 12, 25), (0, 410, LARGEUR, 190))
        pygame.draw.rect(ecran, BLANC, (0, 410, LARGEUR, 190), 2)
        for i, ligne in enumerate(self.messages):
            ecrire(ecran, ligne, 17, BLANC, (20, 425 + i * 28))

        pygame.draw.line(ecran, GRIS, (455, 420), (455, 590), 2)
        if self.tour == "JOUEUR" and self.delai == 0:
            titres = {"PRINCIPAL": "Que fais-tu ?", "SPECIAL": "Technique spéciale",
                      "RESSOURCES": "Ressources"}
            ecrire(ecran, titres[self.menu], 20, DORE, (475, 425))
            for i, (libelle, _, indisponible) in enumerate(self.options()):
                couleur = GRIS if indisponible else BLANC
                prefixe = "> " if i == self.index else "  "
                ecrire(ecran, prefixe + libelle, 19, DORE if i == self.index and not indisponible else couleur,
                       (475, 460 + i * 32))
            ecrire(ecran, "Haut/Bas + ENTREE", 14, GRIS, (475, 575))
        else:
            ecrire(ecran, "...", 30, GRIS, (475, 470))


# =====================================================================
# 10. MOTEUR PRINCIPAL ET GESTION DES ÉTATS
# =====================================================================
class Jeu:
    def __init__(self):
        pygame.init()
        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
        pygame.display.set_caption("Dragon Ball Z - L'armée de Freezer")
        self.horloge = pygame.time.Clock()

        # Bandeau semi-transparent derrière le HUD
        self.bandeau = pygame.Surface((LARGEUR, 46), pygame.SRCALPHA)
        self.bandeau.fill((0, 0, 0, 150))

        self.en_cours = True
        # États : "MENU", "SHMUP", "TRANSITION", "BOSS", "GAME_OVER", "VICTOIRE"
        self.etat = "MENU"
        self.joueur = None
        self.duel = None
        self.projectiles, self.ennemis = [], []
        self.bonus, self.explosions = [], []
        self.compteur_spawn = 0
        self.vaincus = 0
        self.flash = ("", 0)          # (texte, frames restantes)

        self.index_niveau = 0
        self.niveau = NIVEAUX[0]
        self.temps_niveau = 0.0
        self.temps_transition = 0.0
        self.fond = Fond.pour_niveau(self.niveau)

    # ------------------------------------------------------------------
    # Gestion des niveaux et des phases
    # ------------------------------------------------------------------
    def appliquer_niveau(self, index):
        self.index_niveau = index
        self.niveau = NIVEAUX[index]
        self.fond = Fond.pour_niveau(self.niveau)
        if self.joueur is not None:
            self.joueur.changer_apparence(self.niveau.numero)
        self.projectiles, self.ennemis = [], []
        self.bonus, self.explosions = [], []
        self.compteur_spawn = 0
        self.temps_niveau = 0.0

    def passer_niveau_suivant(self):
        if self.index_niveau + 1 >= len(NIVEAUX):
            self.demarrer_duel()
        else:
            self.appliquer_niveau(self.index_niveau + 1)
            self.temps_transition = 0.0
            self.etat = "TRANSITION"

    def demarrer_duel(self):
        """Transition Phase 1 -> Phase 2 : on passe l'objet Joueur tel quel."""
        self.duel = Duel(self.joueur)
        self.fond = Fond(["fond_boss.png"], (50, 10, 25), vitesse=0)
        self.etat = "BOSS"

    def retour_menu(self):
        self.joueur = None
        self.duel = None
        self.vaincus = 0
        self.appliquer_niveau(0)
        self.etat = "MENU"

    def demarrer_partie(self):
        self.joueur = Goku()
        self.duel = None
        self.vaincus = 0
        self.appliquer_niveau(0)
        self.etat = "SHMUP"

    # ------------------------------------------------------------------
    # Actions du joueur (avec messages d'erreur éventuels)
    # ------------------------------------------------------------------
    def message_flash(self, texte):
        if texte:
            self.flash = (texte, 120)

    def gerer_evenements(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.en_cours = False
            elif event.type == pygame.MOUSEMOTION and self.etat == "SHMUP":
                self.joueur.mode_souris = True
            elif event.type == pygame.MOUSEBUTTONDOWN and self.etat == "SHMUP":
                if event.button == 3:
                    self.message_flash(self.joueur.lancer_kamehameha(self))
                elif event.button == 2:
                    self.message_flash(self.joueur.lancer_genkidama(self))
            elif event.type == pygame.KEYDOWN:
                if self.etat == "MENU":
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.demarrer_partie()
                elif self.etat == "SHMUP":
                    if event.key == pygame.K_x:
                        self.message_flash(self.joueur.lancer_kamehameha(self))
                    elif event.key == pygame.K_c:
                        self.message_flash(self.joueur.lancer_genkidama(self))
                    elif event.key == pygame.K_v:
                        self.message_flash(self.joueur.utiliser_senzu())
                elif self.etat == "BOSS":
                    self.duel.gerer_touche(event.key)
                elif self.etat in ("GAME_OVER", "VICTOIRE") and event.key == pygame.K_r:
                    self.retour_menu()

    # ------------------------------------------------------------------
    # Mises à jour (dt = secondes écoulées depuis la dernière frame)
    # ------------------------------------------------------------------
    def actualiser_shmup(self, dt):
        joueur = self.joueur
        touches = pygame.key.get_pressed()
        joueur.gerer_deplacement(touches, pygame.mouse.get_pos())
        joueur.mettre_a_jour_timers()
        if touches[pygame.K_SPACE] or pygame.mouse.get_pressed()[0]:
            joueur.tirer(self)

        # Chronomètre de la vague : à 2 min 30, on passe à la suivante
        self.temps_niveau += dt
        if self.temps_niveau >= DUREE_NIVEAU:
            self.passer_niveau_suivant()
            return

        # Apparition d'un ennemi toutes les 50 frames
        self.compteur_spawn += 1
        if self.compteur_spawn >= 50:
            self.compteur_spawn = 0
            x = random.randint(0, LARGEUR - TAILLE_ENNEMI[0])
            if self.niveau.numero >= 3 and random.random() < 0.4:
                self.ennemis.append(EnnemiSinus(x, -TAILLE_ENNEMI[1], self.niveau))
            else:
                self.ennemis.append(EnnemiLineaire(x, -TAILLE_ENNEMI[1], self.niveau))

        # Déplacements
        for p in self.projectiles:
            p.mettre_a_jour(self)
        for e in self.ennemis:
            e.deplacer()
        for b in self.bonus:
            b.deplacer()
        for ex in self.explosions:
            ex.mettre_a_jour()

        self.resoudre_collisions()
        self.traiter_ennemis_vaincus()

        # Nettoyage
        self.projectiles = [p for p in self.projectiles if p.actif]
        self.ennemis = [e for e in self.ennemis if e.actif]
        self.bonus = [b for b in self.bonus if b.actif]
        self.explosions = [ex for ex in self.explosions if ex.actif]

        if not joueur.actif:
            self.etat = "GAME_OVER"
        if self.flash[1] > 0:
            self.flash = (self.flash[0], self.flash[1] - 1)

    def resoudre_collisions(self):
        # Tirs -> ennemis : chaque tir décide de son sort via sur_impact()
        for p in self.projectiles:
            for e in self.ennemis:
                if not p.actif:
                    break
                if e.actif and p.hitbox.colliderect(e.hitbox):
                    p.sur_impact(e, self)

        # Ennemis -> joueur
        for e in self.ennemis:
            if e.actif and e.hitbox.colliderect(self.joueur.hitbox):
                e.actif = False
                self.joueur.subir_degats(e.degats_contact)

        # Bonus -> joueur
        for b in self.bonus:
            if b.actif and b.hitbox.colliderect(self.joueur.hitbox):
                b.actif = False
                self.message_flash(b.appliquer(self.joueur))

    def traiter_ennemis_vaincus(self):
        """Un ennemi 'inactif' avec 0 PV a été tué (et pas juste sorti de l'écran)."""
        for e in self.ennemis:
            if not e.actif and e.pv <= 0:
                self.vaincus += 1
                self.joueur.gagner_ki(KI_PAR_ENNEMI)
                if random.random() < PROBA_DROP:
                    self.bonus.append(creer_bonus_aleatoire(*e.rect.center))

    def actualiser_transition(self, dt):
        self.temps_transition += dt
        if self.temps_transition >= DUREE_TRANSITION:
            self.etat = "SHMUP"

    def actualiser_boss(self):
        self.duel.mettre_a_jour()
        if self.duel.resultat == "VICTOIRE":
            self.etat = "VICTOIRE"
        elif self.duel.resultat == "GAME_OVER":
            self.etat = "GAME_OVER"

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------
    def dessiner_hud(self):
        j = self.joueur
        self.ecran.blit(self.bandeau, (0, 0))
        dessiner_barre(self.ecran, 15, 7, 200, 16, j.pv / j.pv_max, VERT, f"PV {j.pv}/{j.pv_max}")
        dessiner_barre(self.ecran, 15, 27, 200, 11, j.ki / KI_MAX, CYAN)

        restant = max(0, DUREE_NIVEAU - self.temps_niveau)
        minutes, secondes = divmod(math.ceil(restant), 60)
        ecrire(self.ecran, f"Niveau {self.niveau.numero}/{len(NIVEAUX)}  {minutes:02d}:{secondes:02d}",
               20, BLANC, (235, 5))
        ecrire(self.ecran, f"Senzu x{j.senzus}  Bouclier {int(j.bouclier)}", 16, BLANC, (235, 27))
        for i, (lettre, actif, couleur) in enumerate([("L", j.tirs_lateraux, ORANGE_GOKU),
                                                       ("K", j.kamehameha, BLEU_CLAIR),
                                                       ("G", j.genkidama, ROUGE_CLAIR)]):
            ecrire(self.ecran, f"[{lettre}]", 20, couleur if actif else GRIS,
                   (LARGEUR - 120 + i * 38, 12))

    def dessiner(self):
        self.fond.dessiner(self.ecran)

        if self.etat == "MENU":
            ecrire(self.ecran, "DRAGON BALL Z", 48, DORE, (LARGEUR // 2, 120), centre=True)
            ecrire(self.ecran, "L'armée de Freezer", 26, VIOLET_FREEZER, (LARGEUR // 2, 170), centre=True)
            ecrire(self.ecran, "[ENTRÉE] Jouer avec Son Goku", 24, ORANGE_GOKU, (LARGEUR // 2, 250), centre=True)
            lignes = ["Déplacement : souris ou flèches / ZQSD",
                      "Kikoha : ESPACE ou clic gauche",
                      "Kamehameha : X ou clic droit   |   Genkidama : C",
                      "Haricot Senzu : V",
                      "Bonus : L latéraux  K Kamehameha  G Genkidama  B bouclier  S Senzu"]
            for i, ligne in enumerate(lignes):
                ecrire(self.ecran, ligne, 18, BLANC, (LARGEUR // 2, 330 + i * 30), centre=True)

        elif self.etat == "SHMUP":
            for b in self.bonus:
                b.dessiner(self.ecran)
            for e in self.ennemis:
                e.dessiner(self.ecran)
            for p in self.projectiles:
                p.dessiner(self.ecran)
            for ex in self.explosions:
                ex.dessiner(self.ecran)
            self.joueur.dessiner(self.ecran)
            self.dessiner_hud()
            if self.flash[1] > 0:
                ecrire(self.ecran, self.flash[0], 22, DORE, (LARGEUR // 2, 75), centre=True)

        elif self.etat == "TRANSITION":
            self.joueur.dessiner(self.ecran)
            self.dessiner_hud()
            voile = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
            voile.fill((0, 0, 0, 120))
            self.ecran.blit(voile, (0, 0))
            bonus = round((self.niveau.multiplicateur_vitesse - 1) * 100)
            ecrire(self.ecran, f"NIVEAU {self.niveau.numero}", 48, DORE, (LARGEUR // 2, 240), centre=True)
            ecrire(self.ecran, self.niveau.nom, 22, BLANC, (LARGEUR // 2, 300), centre=True)
            ecrire(self.ecran, f"Vitesse des ennemis : +{bonus} %", 22, ROUGE, (LARGEUR // 2, 340), centre=True)

        elif self.etat == "BOSS":
            self.duel.dessiner(self.ecran)

        elif self.etat == "GAME_OVER":
            ecrire(self.ecran, "GAME OVER", 48, ROUGE, (LARGEUR // 2, 240), centre=True)
            if self.duel is not None:
                detail = "Freezer t'a vaincu au duel final"
            else:
                detail = f"Niveau atteint : {self.niveau.numero}/{len(NIVEAUX)}  |  Ennemis vaincus : {self.vaincus}"
            ecrire(self.ecran, detail, 22, BLANC, (LARGEUR // 2, 310), centre=True)
            ecrire(self.ecran, "Appuyez sur [R] pour rejouer", 22, BLANC, (LARGEUR // 2, 350), centre=True)

        elif self.etat == "VICTOIRE":
            ecrire(self.ecran, "VICTOIRE !", 48, DORE, (LARGEUR // 2, 240), centre=True)
            ecrire(self.ecran, "Freezer est vaincu, Namek est sauvée", 24, VERT, (LARGEUR // 2, 310), centre=True)
            ecrire(self.ecran, "Appuyez sur [R] pour rejouer", 22, BLANC, (LARGEUR // 2, 350), centre=True)

        pygame.display.flip()

    # ------------------------------------------------------------------
    # Boucle principale
    # ------------------------------------------------------------------
    def boucle_principale(self):
        while self.en_cours:
            dt = min(self.horloge.tick(FPS) / 1000.0, 0.1)
            self.gerer_evenements()
            self.fond.mettre_a_jour()
            if self.etat == "SHMUP":
                self.actualiser_shmup(dt)
            elif self.etat == "TRANSITION":
                self.actualiser_transition(dt)
            elif self.etat == "BOSS":
                self.actualiser_boss()
            self.dessiner()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Jeu().boucle_principale()
