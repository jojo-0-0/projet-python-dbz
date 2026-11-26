import pygame
import sys
import settings
from settings import LARGEUR, HAUTEUR, FPS, NOIR
#from player import Goku
from background import Starfield 

# Initialisation de Pygame
pygame.init()
ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
pygame.display.set_caption("Titre jeux")
horloge = pygame.time.Clock()

fond_etoile = Starfield(count=70)

running = True 
while running : 
     dt = horloge.tick(settings.FPS) / 1000.0

    # clavier, souris et fermeture 
     for event in pygame.event.get():
        if event.type == pygame.QUIT: 
               running = False
        if event.type == pygame.KEYDOWN:
             if event.key==pygame.K_ESCAPE :
                  running = False

     fond_etoile.update(dt)  #maj des etoiles
     #player uptade
     #ennemis uptdate
    # !!! maj de l'etat du jeu a ajouter ( deplacement, collistion...)
     
     ecran.fill(NOIR) # efface l'ecran 
     fond_etoile.draw(ecran) # et dessine l'arriere plan avec les etoiles


     pygame.display.flip() # actualisation de l'affichage 

     #horloge.tick(FPS) #limitation FPS



pygame.quit()
sys.exit()
