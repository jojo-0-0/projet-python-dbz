# Projet Python — Dragon Ball Z (Shoot 'em up)
Desciption :   

jeu d'action de type shoot'em up développé en Python avec la bibliothèque Pygame.
Le joueur incarne Goku face aux vagues de l'armée de Freezer, avec un système d'attaques déblocables et un combat final contre un boss.

Gameplay :
    • Phase 1 Shoot ’em up : Le joueur affronte des vagues successives de l'armée de Freezer. Le joueur se deplace librement sur la map avec la souris ou touche directionnel du clavier. Le joeur dispose d'un tir de base boule d’energe (kikoha) et débloque des bonus en jeu : tirs latéraux, attaques de zone lourdes (Genkidama) et rayons perforants (Kamehameha), bouclier, objet de recuperatrion de point de vie...
    • Phase 2 : Duel de Boss final (Tour par tour) Une fois les vagues franchies, le jeu bascule sur un combat tactique contre le boss (contrôlé par l’ordi). L'état du joueur (points de vie restants, jauge d'énergie et bonus accumulés en Phase 1) est directement transféré dans ce duel, où chaque tour exige de choisir entre attaque directe, technique spéciale, défense ou gestion des ressources.




structure : 


main.py : Boucle principale du jeu, gestion des événements et de l'affichage

settings.py : parametres du jeu (dimensions de l'écran, FPS, couleurs...)

background.py : Gestion du décor 

player.py : Logique, déplacements et attaques du joueur

enemies.py : Comportement et vagues d'ennemis

boss.py : Logique et phases  boss final



MOUHAMADOUSSANE Ridwane
NASSIRI Adam
OKANDJU Jonathan
