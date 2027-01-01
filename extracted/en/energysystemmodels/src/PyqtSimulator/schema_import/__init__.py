# -*- coding: utf-8 -*-
"""Proposer une scène à partir d'un schéma dessiné (SVG, PDF ou image).

Chaîne, la même pour les trois formats :

1. ``lecture``      : le fichier devient une image et une liste de textes placés
                      (textes du SVG ou du PDF ; à défaut, reconnaissance optique locale) ;
2. ``traces``       : formes fermées, lignes, croisements, flèches (OpenCV) ;
3. ``lecture_locale`` : textes + formes + lignes -> ``modele.Schema`` ; une forme sans
                      nom est comparée aux symboles P&ID de la librairie (``symboles``) ;
4. ``construction`` : ``Schema`` -> nœuds et liaisons de la scène.

Le résultat est une PROPOSITION : ce qui est supposé (sens d'une ligne sans flèche,
fluide non écrit, paramètre laissé au défaut du nœud) est écrit dans
``Schema.avertissements``, jamais passé sous silence. ``dialogue`` montre la lecture
et la laisse corriger avant de créer la scène.
"""
