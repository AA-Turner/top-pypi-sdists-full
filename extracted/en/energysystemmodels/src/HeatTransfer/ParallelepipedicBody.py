# -*- coding: utf-8 -*-
"""Corps parallelepipedique : six faces en convection naturelle.

Chaque face est une plaque de `PlateHeatTransfer` -- deux horizontales (face
chaude vers le haut pour le dessus, vers le bas pour le dessous) et quatre
verticales. La source, les correlations et les ecarts sont ceux de ce
module-la : Cengel & Ghajar, *Heat and Mass Transfer*, 5e ed. SI (2015), ch. 9.

CE QUE CE MODULE CONSOMMAIT SANS LE SAVOIR
-------------------------------------------
Les quatre faces verticales d'une enceinte ordinaire travaillent **sous**
Ra = 1e9 -- precisement la branche que l'it. 56 a mesuree **fausse d'un facteur
65** dans la voie historique de `PlateHeatTransfer`. Ce module en etait le seul
consommateur du depot, et il n'avait aucun moyen de demander la voie citee.

Il en a un depuis l'it. 59 : `correlation='cengel'`. Le defaut reste
`'legacy'`, comme dans `PlateHeatTransfer` -- changer un defaut sous les pieds
de l'appelant est une decision d'API, pas une correction de boucle.

`proprietes_air` permet de fournir les proprietes du fluide ambiant (Cp, beta,
k, mu, rhoref, e) ; sans lui, ce sont les valeurs par defaut -- NON CITEES -- de
`PlateHeatTransfer`.

VALIDATION (test/HeatTransfer/test_corps_parallelepipedique_cengel.py, it. 59 ;
section ajoutée le 25/12/2026, VB179)
--------------------------------------------------------------------------------
Cengel & Ghajar 2015 (``cengel_2015``), Example 9-2 p. 546-547 : plaque de
0,6 x 0,6 m à 90 °C dans une pièce à 30 °C, 115 W verticale, 128 W face chaude
vers le haut, 64,2 W vers le bas. Un cube de 0,6 m a ses six faces dans ce cas :
* ``correlation='cengel'``, propriétés de l'air de l'exemple : chaque face à
  0,5 % près de sa valeur publiée ; total 650,9 W pour 4 x 115 + 128 + 64,2 =
  652,2 W (-0,2 %) ; dessus / dessous = 0,54 / 0,27 = 2 ;
* ÉCART CONNU, NON CORRIGÉ, de la voie par défaut ``correlation='legacy'`` :
  30 394 W pour 652,2 W, facteur 46,6 (coefficient apparent 217 W/m2.K, la
  Table 1-5 p. 26 plafonnant la convection libre des gaz à 25 W/m2.K). Le
  défaut n'est pas changé : demander 'cengel' pour un calcul cité.
"""
import pandas as pd
from HeatTransfer import PlateHeatTransfer

class Object:
    """
    Classe pour calculer le transfert de chaleur d'un corps parallélépipédique rectangulaire.
    
    Paramètres:
    -----------
    L : float
        Longueur en mètres (axe X)
    W : float
        Largeur en mètres (axe Y)
    H : float
        Hauteur en mètres (axe Z)
    Ta : float
        Température ambiante en °C
    faces_config : dict
        Configuration des faces avec structure:
        {
            'top': {'Tp': float, 'isolated': bool},
            'bottom': {'Tp': float, 'isolated': bool},
            'front': {'Tp': float, 'isolated': bool},
            'back': {'Tp': float, 'isolated': bool},
            'left': {'Tp': float, 'isolated': bool},
            'right': {'Tp': float, 'isolated': bool}
        }
    """
    
    INTERFACE = {'titre': "Pertes thermiques d'un corps parallélépipédique", 'entrees': [], 'sorties': [], 'constructeur': {'L': 1.0, 'W': 0.5, 'H': 0.8, 'Ta': 20.0}, 'parametres': [{'k': 'L', 'l': 'Longueur (X)', 'u': 'm', 'defaut': 1.0}, {'k': 'W', 'l': 'Largeur (Y)', 'u': 'm', 'defaut': 0.5}, {'k': 'H', 'l': 'Hauteur (Z)', 'u': 'm', 'defaut': 0.8}, {'k': 'Ta', 'l': 'Température ambiante', 'u': '°C', 'defaut': 20.0}, {'k': 'faces_config', 'l': 'Configuration des faces (Tp, isolée)', 'u': '', 'defaut': None}, {'k': 'proprietes_air', 'l': 'Propriétés du fluide ambiant', 'u': '', 'defaut': None}], 'choix': [{'k': 'correlation', 'l': 'Corrélation des plaques', 'options': ['legacy', 'cengel'], 'defaut': 'legacy'}], 'resultats': [{'k': 'results', 'l': 'Flux thermique par face', 'u': 'W'}, {'k': 'df', 'l': 'Tableau des résultats', 'u': ''}]}

    def __init__(self, L, W, H, Ta, faces_config=None,
                 correlation='legacy', proprietes_air=None):
        self.L = L  # Longueur (X)
        self.W = W  # Largeur (Y)
        self.H = H  # Hauteur (Z)
        self.Ta = Ta
        
        # Configuration par défaut si non spécifiée
        if faces_config is None:
            default_Tp = Ta + 35
            faces_config = {
                'top': {'Tp': default_Tp, 'isolated': False},
                'bottom': {'Tp': default_Tp, 'isolated': False},
                'front': {'Tp': default_Tp, 'isolated': False},
                'back': {'Tp': default_Tp, 'isolated': False},
                'left': {'Tp': default_Tp, 'isolated': False},
                'right': {'Tp': default_Tp, 'isolated': False}
            }
        
        self.faces_config = faces_config
        #: Voie de calcul des plaques : 'legacy' (defaut) ou
        #: 'cengel'. Cf. l'en-tete de module.
        self.correlation = correlation
        #: Proprietes du fluide ambiant transmises a chaque
        #: plaque ; vide = defauts NON CITES de PlateHeatTransfer.
        self.proprietes_air = dict(proprietes_air or {})
        self.results = {}
        self.df = None
        
    FACES = ('top', 'bottom', 'front', 'back', 'left', 'right')

    def _verifier(self):
        """Refuse dimensions, faces et temperatures hors du modele (VB49)."""
        self.results, self.df = {}, None
        for nom in ('L', 'W', 'H'):
            if not getattr(self, nom) > 0:
                raise ValueError("ParallelepipedicBody : %s = %r m, dimension > 0 attendue" % (nom, getattr(self, nom)))
        for face in self.FACES:
            config = self.faces_config.get(face)
            if config is None or 'Tp' not in config or 'isolated' not in config:
                raise ValueError("ParallelepipedicBody : face %r absente ou incomplete dans faces_config "
                                 "('Tp' et 'isolated' attendus pour chacune de %s)" % (face, ", ".join(self.FACES)))
            if not config['isolated'] and config['Tp'] < self.Ta:
                raise ValueError("ParallelepipedicBody : face %r a %g degC, plus froide que l'air (%g degC) ; "
                                 "les correlations sont celles d'une face chaude" % (face, config['Tp'], self.Ta))

    def calculate(self):
        """
        Calcule le transfert de chaleur pour toutes les faces.
        """
        self._verifier()
        # Face supérieure (horizontal_up)
        if not self.faces_config['top']['isolated']:
            self.results['top'] = PlateHeatTransfer.Object(
                orientation='horizontal_up',
                Tp=self.faces_config['top']['Tp'],
                Ta=self.Ta,
                W=self.W,
                L=self.L,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['top'] = 0.0
        
        # Face inférieure (horizontal_down)
        if not self.faces_config['bottom']['isolated']:
            self.results['bottom'] = PlateHeatTransfer.Object(
                orientation='horizontal_down',
                Tp=self.faces_config['bottom']['Tp'],
                Ta=self.Ta,
                W=self.W,
                L=self.L,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['bottom'] = 0.0
        
        # Face avant (vertical, W x H)
        if not self.faces_config['front']['isolated']:
            self.results['front'] = PlateHeatTransfer.Object(
                orientation='vertical',
                Tp=self.faces_config['front']['Tp'],
                Ta=self.Ta,
                W=self.W,
                H=self.H,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['front'] = 0.0
        
        # Face arrière (vertical, W x H)
        if not self.faces_config['back']['isolated']:
            self.results['back'] = PlateHeatTransfer.Object(
                orientation='vertical',
                Tp=self.faces_config['back']['Tp'],
                Ta=self.Ta,
                W=self.W,
                H=self.H,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['back'] = 0.0
        
        # Face gauche (vertical, L x H)
        if not self.faces_config['left']['isolated']:
            self.results['left'] = PlateHeatTransfer.Object(
                orientation='vertical',
                Tp=self.faces_config['left']['Tp'],
                Ta=self.Ta,
                W=self.L,
                H=self.H,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['left'] = 0.0
        
        # Face droite (vertical, L x H)
        if not self.faces_config['right']['isolated']:
            self.results['right'] = PlateHeatTransfer.Object(
                orientation='vertical',
                Tp=self.faces_config['right']['Tp'],
                Ta=self.Ta,
                W=self.L,
                H=self.H,
                correlation=self.correlation,
                **self.proprietes_air
            ).calculate()
        else:
            self.results['right'] = 0.0
        
        # Créer le DataFrame
        self._create_dataframe()
        
        return self.results
    
    def _create_dataframe(self):
        """
        Crée un DataFrame pandas avec les résultats.
        """
        data = []
        
        for face_name, heat_transfer in self.results.items():
            face_config = self.faces_config[face_name]
            
            # Calcul de la surface
            if face_name in ['top', 'bottom']:
                surface = self.L * self.W
            elif face_name in ['front', 'back']:
                surface = self.W * self.H
            else:  # left, right
                surface = self.L * self.H
            
            data.append({
                'Face': face_name,
                'Orientation': self._get_orientation(face_name),
                'Surface (m²)': round(surface, 4),
                'Tp (°C)': face_config['Tp'],
                'Ta (°C)': self.Ta,
                'ΔT (°C)': face_config['Tp'] - self.Ta,
                'Isolated': face_config['isolated'],
                'Heat Transfer (W)': round(heat_transfer, 2),
                'Heat Flux (W/m²)': round(heat_transfer / surface, 2) if surface > 0 else 0
            })
        
        # Ajouter une ligne pour le total
        total_heat = sum(self.results.values())
        total_surface = 2 * (self.L * self.W + self.W * self.H + self.L * self.H)
        
        data.append({
            'Face': 'TOTAL',
            'Orientation': '-',
            'Surface (m²)': round(total_surface, 4),
            'Tp (°C)': '-',
            'Ta (°C)': self.Ta,
            'ΔT (°C)': '-',
            'Isolated': '-',
            'Heat Transfer (W)': round(total_heat, 2),
            'Heat Flux (W/m²)': round(total_heat / total_surface, 2) if total_surface > 0 else 0
        })
        
        self.df = pd.DataFrame(data)
    
    def _get_orientation(self, face_name):
        """
        Retourne l'orientation de la face.
        """
        orientations = {
            'top': 'Horizontal (up)',
            'bottom': 'Horizontal (down)',
            'front': 'Vertical',
            'back': 'Vertical',
            'left': 'Vertical',
            'right': 'Vertical'
        }
        return orientations.get(face_name, 'Unknown')
    
    def get_total_heat_transfer(self):
        """
        Retourne le transfert de chaleur total.
        """
        return sum(self.results.values())
    
    def print_summary(self):
        """
        Affiche un résumé des résultats.
        """
        if self.df is not None:
            print("\n" + "="*80)
            print(f"TRANSFERT DE CHALEUR - CORPS PARALLÉLÉPIPÉDIQUE")
            print("="*80)
            print(f"Dimensions: L={self.L}m x W={self.W}m x H={self.H}m")
            print(f"Température ambiante: {self.Ta}°C")
            print("="*80)
            print(self.df.to_string(index=False))
            print("="*80)
