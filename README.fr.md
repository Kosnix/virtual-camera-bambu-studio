<p align="center"><img src="docs/logo.svg" width="140" alt="Une petite imprimante 3D avec une caméra en guise de tête"></p>

# Virtual Camera Bambu Studio

[English](README.md) · **Français**

Regarde ton impression Bambu Lab grandir en 3D, en direct, dans ton navigateur. La page rejoue le G-code tranché dans Bambu Studio au rythme de la vraie imprimante : la pièce, la tête, le filament et le plateau bougent à mesure que l'impression avance.

![La caméra virtuelle avec une impression en trois couleurs sur une Bambu Lab A1](docs/printer.jpg)

Pas de compte, pas de cloud, rien à installer à part Python : ton ordinateur parle directement à l'imprimante sur ton réseau local.

## Ce que ça fait

- **Caméra virtuelle.** Tourne autour de la pièce pendant qu'elle s'imprime, dans les couleurs de tes filaments. Les dernières secondes de plastique ressortent dans la couleur opposée, puis s'effacent en douceur.
- **Deux curseurs.** L'un avance couche par couche, l'autre dans le temps. Les deux t'indiquent à quelle heure l'impression en sera là.
- **Ton imprimante dessinée en 3D.** Les séries A1, P, X et H ont chacune leur forme et leurs mouvements : sur l'A1 le plateau coulisse, sur les modèles fermés il descend.
- **Lumière.** Allume et éteins celle de l'imprimante, la virtuelle suit.
- **Vraie caméra** à côté de la virtuelle, avec un plein écran (séries A1 et P1).
- **Supports** à masquer ou à mettre en surbrillance.
- **Types de lignes** dans des couleurs proches de celles de Bambu Studio.
- **Toutes tes couleurs.** Une impression multicolore affiche une bobine par filament.
- **D'un coup d'œil :** avancement, temps restant, heure de fin, températures, action en cours.
- **Notifications** quand une impression se termine, s'arrête, se met en pause ou signale une erreur.
- **Historique** avec la durée, le filament et le résultat.
- **Garde l'ordinateur éveillé** pendant une impression, et seulement là.

| Un modèle fermé | Types de lignes | Supports en surbrillance |
|---|---|---|
| ![Une X1 Carbon avec sa pièce à l'intérieur](docs/enclosed.jpg) | ![Vue par types de lignes](docs/line-types.jpg) | ![Supports en rose](docs/supports.jpg) |

L'interface suit la langue du système : français, anglais, espagnol, italien, russe ou chinois.

## Installer

Il te faut [Python 3.9 ou plus récent](https://www.python.org/downloads/), [Bambu Studio](https://bambulab.com/fr/download/studio) et une imprimante sur le même réseau que ton ordinateur.

**macOS et Linux :** colle cette ligne dans un terminal.

```bash
curl -fsSL https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.sh | bash
```

**Windows :** colle cette ligne dans PowerShell ou l'invite de commandes.

```bat
cmd /c "curl -fsSLo %TEMP%\vc.bat https://raw.githubusercontent.com/Kosnix/virtual-camera-bambu-studio/main/install.bat && %TEMP%\vc.bat"
```

Elle installe le programme, crée un raccourci (sur le bureau, ou dans le menu des applications sous Linux) et le lance. Pour mettre à jour, relance la même ligne : ton historique et tes réglages sont conservés.

Au premier lancement, tape le **code d'accès** de l'imprimante. Il se trouve dans les réglages réseau, sur son écran. L'imprimante est ensuite trouvée automatiquement et la page s'ouvre sur `http://localhost:8799`.

Garde ton **projet tranché ouvert dans Bambu Studio** sur le même ordinateur : c'est de là que vient le modèle 3D.

**Sans installer :** télécharge le projet et lance `python3 suivi.py` (`py suivi.py` sous Windows). Ajoute `--demo` pour rejouer ton dernier tranchage sans imprimante.

## Quelles imprimantes ?

| Imprimante | Vue 3D et informations | Vraie caméra | Imprimante dessinée |
|---|---|---|---|
| A1 | ✅ testé sur une vraie | ✅ | ✅ |
| A1 mini, A2L | devrait marcher | devrait marcher sur l'A1 mini | ✅ |
| P1P, P1S | devrait marcher | devrait marcher | ✅ |
| P2S, X1, X2D et série H2 | devrait marcher | pas sur les modèles qui utilisent un autre système vidéo | ✅ |
| P3C, H3C | devrait marcher | inconnu | simplifiée |

Les imprimantes sont dessinées d'après leurs dimensions principales et des photos : les proportions sont approximatives.

Les logiciels internes récents peuvent refuser les commandes de lumière venant d'autres programmes. La page te prévient si l'imprimante ne réagit pas.

Seule l'A1 a été essayée en vrai. Si tu as un autre modèle, [dis-nous ce que ça donne](https://github.com/Kosnix/virtual-camera-bambu-studio/issues).

Le programme est développé sur macOS. Sur Windows et Linux, des tests automatiques vérifient la connexion, la caméra et la lumière avec une imprimante simulée.

## En cas de problème

Les options ci-dessous se mettent après le programme, par exemple `python3 suivi.py --config` dans son dossier.

- **Imprimante introuvable :** lance avec `--ip 192.168.1.50`, en mettant l'adresse affichée sur l'imprimante.
- **Mauvaise imprimante ou mauvais code :** lance avec `--config`.
- **L'imprimante ne répond pas :** ferme les fenêtres Bambu Studio en trop. Elle n'accepte que quelques connexions à la fois.
- **Pas de G-code correspondant :** ouvre le projet dans Bambu Studio et tranche-le de nouveau.
- **La tête est en avance ou en retard :** règle « Avance de la tête ». L'imprimante n'envoie pas la position de sa tête, elle est donc estimée d'après le G-code.

Les variables d'environnement et le fonctionnement interne sont décrits dans le [README anglais](README.md#if-something-goes-wrong).

## Vie privée et sécurité

- Tout reste sur ton réseau local. Une fois installé, le programme ne contacte rien d'autre que ton imprimante.
- La page n'est accessible que depuis ton ordinateur, et un autre site ne peut pas envoyer de commande à travers elle.
- Le code d'accès est enregistré dans `~/.config/suivi-bambu.json`, pas dans ce dossier. Il n'est envoyé qu'à une imprimante dont le certificat Bambu Lab a été vérifié.

---

Projet indépendant, sans lien avec Bambu Lab ni approbation de sa part.
