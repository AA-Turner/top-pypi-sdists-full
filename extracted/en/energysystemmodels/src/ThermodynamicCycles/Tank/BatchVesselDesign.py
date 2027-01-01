"""BatchVesselDesign -- surface d'échange d'une cuve agitée (DESIGN).

Besoin -> matériel, pour une cuve à double enveloppe ou à serpentin :
  * film côté charge (pale plate, Chilton, Drew et Jebens 1944) ;
  * coefficient global propre puis encrassé ;
  * surface pour tenir une durée de chauffe, ou un palier de puissance donnée ;
  * surface mouillée d'une enveloppe, nombre de spires d'un serpentin.
Le comportement d'une cuve existante est dans ``BatchVessel``.

Film côté charge, Nu = h Dj/k avec Dj = diamètre de la CUVE et
Re = L^2 N rho/mu avec L = longueur de la PALE (Kern 1950 ch. 20) :
    enveloppe : Nu = 0,36 Re^(2/3) Pr^(1/3) (mu/mu_p)^0,14   (éq. 20.1 p. 718)
    serpentin : Nu = 0,87 Re^0,62  Pr^(1/3) (mu/mu_p)^0,14   (éq. 20.4 p. 722)

ÉCART ENTRE SOURCES, DÉCLARÉ. Kern imprime l'exposant 2/3 pour le serpentin,
ce qui donne j = 2 564 à Re = 160 000, alors qu'il lit 1 700 sur sa propre
figure 20.2 (p. 723). Towler & Sinnott 2022 éq. 19.70f p. 937 donnent 0,62
pour la même corrélation : j = 1 466. L'exposant 0,62 est retenu ; il reste
14 % sous la lecture de la figure par Kern.
Towler prend le diamètre de l'AGITATEUR dans Nu (p. 937), Kern celui de la
cuve : Kern est retenu, son exemple 20.1 se vérifie. Pour cette raison, les
corrélations de turbine et d'hélice de Towler (19.70b à e) ne sont PAS reprises.

DOMAINE : pale plate centrée, L > 0,3 Dj (p. 719) ; figure 20.2 tracée de
Re = 400 à 300 000. Hors domaine : refus. Écart annoncé jusqu'à 17,5 % (p. 717).

VALIDATION (test/Reference/test_kern_1950_cuve_discontinue.py, 22/12/2026)
-------------------------------------------------------------------------
Kern 1950, calculé / publié :
  Example 20.1 p. 719-720 (enveloppe) : Re 159 200 / 160 000 ; h 560 / 588
  Btu/(h.ft2.°F) (-4,8 % : lecture de figure 1 100 pour 1 061 par
  l'équation) ; UD 134,2 / 136 (-1,3 %) ; A 3,43 / 3,43 ft2 ; vapeur
  220,7 / 220 °F.
  Example 20.2 p. 723 (serpentin) : h 774 / 900 (-14 %, écart de sources
  ci-dessus) ; UD 143,7 / 147,5 (-2,6 %) ; A 3,24 / 3,16 ft2 ;
  9,85 / 9,6 spires.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.Tank.BatchVessel import _positif, _verifier_cible, conductance_charge

CITATION = cite('kern_1950', chapter='20', page='717-723')
CITATION_SERPENTIN = cite('towler_sinnott_2022', chapter='19', page='937')

#: constante et exposant de Reynolds, par surface d'échange
_PALE_PLATE = {'enveloppe': (0.36, 2.0 / 3.0), 'serpentin': (0.87, 0.62)}


def film_charge_agitee(surface, D_cuve, L_pale, N_tr_s, rho, mu, cp, k, mu_paroi=None):
    """Film côté charge d'une cuve à pale plate. Rend (h en W/m2/K, Re)."""
    if surface not in _PALE_PLATE:
        raise ValueError("surface %r inconnue (admises : enveloppe, serpentin)." % (surface,))
    for nom, v in (('D_cuve', D_cuve), ('L_pale', L_pale), ('N_tr_s', N_tr_s), ('rho', rho), ('mu', mu),
                   ('cp', cp), ('k', k)):
        _positif(nom, v)
    if not 0.3 * D_cuve < L_pale < D_cuve:
        raise ValueError("pale de %.3f m dans une cuve de %.3f m : corrélation établie pour 0,3 Dj < L < Dj "
                         "(Kern p. 719)." % (L_pale, D_cuve))
    Re = L_pale ** 2 * N_tr_s * rho / mu
    if not 400.0 <= Re <= 300000.0:
        raise ValueError("Re = %.0f hors du domaine 400 - 300 000 de la figure 20.2 de Kern (p. 718)." % Re)
    C, a = _PALE_PLATE[surface]
    correction = 1.0 if mu_paroi is None else (mu / _positif('mu_paroi', mu_paroi)) ** 0.14
    return C * Re ** a * (cp * mu / k) ** (1.0 / 3.0) * correction * k / D_cuve, Re


def coefficient_global(h_charge, h_milieu, R_encrassement=0.0, R_paroi=0.0):
    """U encrassé (W/m2/K) : 1/U = 1/h_charge + 1/h_milieu + Rd + Rparoi (Kern p. 720)."""
    if R_encrassement < 0.0 or R_paroi < 0.0:
        raise ValueError("résistances d'encrassement et de paroi : valeurs positives ou nulles.")
    return 1.0 / (1.0 / _positif('h_charge', h_charge) + 1.0 / _positif('h_milieu', h_milieu)
                  + R_encrassement + R_paroi)


def surface_enveloppe(D_cuve, hauteur_mouillee):
    """Virole mouillée + fond assimilé à un disque plat (Kern p. 720), en m2."""
    D, z = _positif('D_cuve', D_cuve), _positif('hauteur_mouillee', hauteur_mouillee)
    return math.pi * D * z + math.pi / 4.0 * D * D


def spires_serpentin(A, D_tube_ext, D_helice):
    """Nombre de spires (fractionnaire) pour la surface extérieure A (Kern p. 723)."""
    return _positif('A', A) / (math.pi * _positif('D_helice', D_helice) * math.pi * _positif('D_tube_ext', D_tube_ext))


def temperature_milieu_palier(Q_W, U, A, T_charge):
    """Température de milieu isotherme qui tient la charge à T_charge sous Q_W (Kern p. 720)."""
    return T_charge + Q_W / (_positif('U', U) * _positif('A', A))


def surface_pour_palier(Q_W, U, T_milieu, T_charge):
    """Surface (m2) qui transmet Q_W au palier, milieu isotherme (Kern p. 723)."""
    dT = T_milieu - T_charge
    if Q_W == 0.0 or Q_W * dT <= 0.0:
        raise ValueError("palier : la puissance %.1f W et l'écart %.2f K doivent être non nuls et de même signe."
                         % (Q_W, dT))
    return Q_W / (_positif('U', U) * dT)


def surface_pour_duree(duree_s, U, M_kg, cp_J_kgK, T_milieu, T_init, T_cible,
                       disposition='interne', C_milieu=None, C_boucle=None):
    """Surface (m2) d'une cuve agitée pour passer de T_init à T_cible en ``duree_s``.

    Inverse de Kern éq. 18.5 à 18.32. Refus si aucune surface ne suffit, quand
    le débit de milieu ou de recirculation limite la puissance.
    """
    _verifier_cible(T_milieu, T_init, T_cible)
    U = _positif('U', U)
    G = (_positif('M_kg', M_kg) * _positif('cp_J_kgK', cp_J_kgK) / _positif('duree_s', duree_s)
         * math.log((T_milieu - T_init) / (T_milieu - T_cible)))
    if disposition == 'interne' and C_milieu is None:
        return G / U
    capacites = [c for c in (C_milieu, None if disposition == 'interne' else C_boucle) if c is not None]
    if not capacites:
        return G / conductance_charge(1.0, disposition, C_milieu, C_boucle)     # lève le refus nommé
    c_min = min(capacites)

    def ecart(ntu):
        return conductance_charge(ntu * c_min, disposition, C_milieu, C_boucle) - G
    if ecart(50.0) <= 0.0:
        raise ValueError("durée de %.0f s inatteignable quelle que soit la surface : il faut %.0f W/K, le débit "
                         "le plus faible en permet au plus %.0f." % (duree_s, G, ecart(50.0) + G))
    return brentq(ecart, 1e-9, 50.0, xtol=1e-13, rtol=1e-13) * c_min / U
