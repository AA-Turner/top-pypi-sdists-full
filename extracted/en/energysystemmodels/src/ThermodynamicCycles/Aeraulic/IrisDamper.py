from ThermodynamicCycles.Aeraulic._singular_base import SingularLossBase
from ThermodynamicCycles.References import cite


class Object(SingularLossBase):
    """Registre IRIS (mode simplifie).

    Loi issue du cours (forme usuelle) :
    Qv[l/s] = Kt * sqrt(delta_Pt[Pa])
    donc delta_Pt = (Qv_l_s / Kt)^2

    Si `use_kt_law` est False, le modele retombe sur une loi xi classique.

    VALIDATION (test/ThermodynamicCycles/Aeraulic/test_irisdamper_pithoud_2019.py, 07/12/2026)
    -----------------------------------------------------------------------------------------
    Pithoud, *Mecanique des fluides -- Ch. 2 Distribution de l'air*, cours BTS
    FED 2 (2019/20), p. 18 (`mfa_ch2`, relu sur l'image de la page) : registre
    IRIS 080 de STIK Industrie, position 1, abaque constructeur « IRIS 80 » :
    Kt = qv / sqrt(dPt) ~ 70 / sqrt(60) ~ 50 / sqrt(30) ~ 9,1 -- c'est la valeur
    par defaut de ``Kt``, desormais sourcee. Deux points lus : 70 l/s -> 9,037 et
    50 l/s -> 9,129 l/s/sqrt(Pa) ; avec Kt = 9,1 le modele rend 59,17 Pa pour
    60 (-1,4 %) et 30,19 Pa pour 30 (+0,6 %), ecarts de lecture de l'abaque.
    Non couvert : la table des Km de la meme page (coefficient de MESURE,
    qv = Km sqrt(dPm), pression differentielle au diaphragme, toujours superieure
    a dPt) n'est pas une perte de charge et n'est pas utilisee ici. Le mode xi
    n'a pas de cas publie (Danbon & Solliec 2000 et Huang & Kim 1996 portent sur
    des vannes papillon, Gan & Riffat 2000 sur des jonctions, Laws & Livesey 1978
    sur des grilles : sans objet ici).
    Scene PyqtSimulator « Registre iris (Pithoud 2019 IRIS 080) » (famille
    « 4 - Composants et utilites »), noeud 957.
    """

    def __init__(self):
        super().__init__()
        self.use_kt_law = True
        self.Kt = 9.1
        self.xi_manual = 2.0
        self.citations = [cite('mfa_ch2', page='18',
                               note='IRIS 080 STIK position 1 : Kt ~ 9,1 '
                                    '(70 l/s sous 60 Pa, 50 l/s sous 30 Pa).')]

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        if self.use_kt_law:
            if self.Kt is None or self.Kt <= 0:
                raise ValueError('Kt doit etre > 0 en mode use_kt_law')
            qv_l_s = qv_m3_s * 1000.0
            return (qv_l_s / self.Kt) ** 2
        return float(self.xi_manual) * 0.5 * rho * u**2
