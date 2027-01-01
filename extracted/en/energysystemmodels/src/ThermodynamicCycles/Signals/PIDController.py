import numpy as np
import pandas as pd


def references():
	"""Citations vérifiées de la validation."""
	from ThermodynamicCycles.References import cite
	return [cite('skogestad_2003', table='2 et 3', page='297-298', note="eq. (29)-(30)")]


class Object:
	"""Controleur PID discret generique pour signaux scalaires.

	Convention: setpoint et measurement sont en meme unite ; output est un
	signal adimensionne typiquement borne [0, 1] pour piloter une ouverture.
	i_min / i_max bornent la contribution integrale Ki.integrale (unite de
	la sortie), pas l'integrale brute.

	`reverse_action` : action INVERSE (erreur = mesure - consigne), pour un
	actionneur qui fait BAISSER la mesure quand la sortie augmente. Une vanne
	qui regle un debit en s'ouvrant demande donc l'action DIRECTE.

	SOURCE (``references()``) : S. Skogestad, « Simple analytic rules for model
	reduction and PID controller tuning », Journal of Process Control 13 (2003)
	291-309, relu sur la page : réglages éq. (29)-(30) et marges du tableau 2
	p. 297, performances du tableau 3 p. 298.

	VALIDATION (test/Reference/test_vb27_37_va115_corrections.py), action PI,
	retard 1 s, k = 1, pas 0,02 s, sans butée active. IAE(y) et TV(u) pour un
	échelon de consigne, puis de perturbation à l'entrée ; calculé / publié :
	* cas 1, e^-s, Kp 0, Ki 0,5 : 2,18 / 2,17 ; 1,09 / 1,08 ;
	  2,18 / 2,17 ; 1,09 / 1,08 ;
	* cas 2, e^-s/s, Kp 0,5, Ki 0,0625 : 3,94 / 3,92 ; 1,22 / 1,22 ;
	  16,00 / 16 ; 1,56 / 1,55 ;
	* cas 5, e^-s/(4s+1), Kp 2, Ki 0,5 : 2,18 / 2,17 ; 4,15 / 4,11 ;
	  2,00 / 2 ; 1,09 / 1,08.
	Écart dû au pas : il décroît avec lui. Marge de gain, cas 1 et 5 : stable à
	3,0 fois le gain, instable à 3,3 fois (publié 3,14, tableau 2).

	LIMITES : non validés, action dérivée, butées, anti-emballement, sens inverse.
	"""

	INTERFACE = {'titre': 'Régulateur PID', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'setpoint', 'l': 'Consigne', 'u': '', 'defaut': 0.0}, {'k': 'measurement', 'l': 'Mesure', 'u': '', 'defaut': 0.0}, {'k': 'Kp', 'l': 'Gain proportionnel', 'u': '', 'defaut': 0.02}, {'k': 'Ki', 'l': 'Gain intégral', 'u': '', 'defaut': 0.0}, {'k': 'Kd', 'l': 'Gain dérivé', 'u': '', 'defaut': 0.0}, {'k': 'dt', 'l': 'Pas de temps', 'u': 's', 'defaut': 1.0}, {'k': 'out_min', 'l': 'Sortie minimale', 'u': '', 'defaut': 0.0}, {'k': 'out_max', 'l': 'Sortie maximale', 'u': '', 'defaut': 1.0}], 'choix': [{'k': 'reverse_action', 'l': 'Action inverse', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'output', 'l': 'Sortie', 'u': ''}, {'k': 'error', 'l': 'Erreur', 'u': ''}, {'k': 'p_term', 'l': 'Terme proportionnel', 'u': ''}, {'k': 'i_term', 'l': 'Terme intégral', 'u': ''}, {'k': 'd_term', 'l': 'Terme dérivé', 'u': ''}]}

	def __init__(self):
		self.Timestamp = None

		# Entrees
		self.setpoint = 0.0
		self.measurement = 0.0

		# Reglages PID
		self.Kp = 0.02
		self.Ki = 0.0
		self.Kd = 0.0
		self.dt = 1.0
		self.reverse_action = False

		# Saturations sortie et integral
		self.out_min = 0.0
		self.out_max = 1.0
		self.i_min = -2.0
		self.i_max = 2.0
		self.bias = 0.0

		# Etats internes
		self.integral = 0.0
		self.prev_error = 0.0
		self.prev_time = None

		# Sorties
		self.error = 0.0
		self.p_term = 0.0
		self.i_term = 0.0
		self.d_term = 0.0
		self.output = 0.0

		self.df = pd.DataFrame()

	@staticmethod
	def _safe_float(value, default):
		try:
			return float(value)
		except (TypeError, ValueError):
			return float(default)

	def reset(self):
		self.integral = 0.0
		self.prev_error = 0.0
		self.prev_time = None

	def preset_output(self, u0):
		"""Demarrage sans a-coup : a erreur nulle, la sortie vaut `u0` (par
		exemple l'ouverture de la vanne au moment ou la boucle se ferme)."""
		u0 = self._safe_float(u0, 0.0)
		ki = self._safe_float(self.Ki, 0.0)
		self.reset()
		if ki != 0.0:
			self.integral = (u0 - self._safe_float(self.bias, 0.0)) / ki
		else:
			self.bias = u0
		self.output = u0

	@staticmethod
	def _en_secondes(t):
		"""Horodatage -> (secondes, nature). Un nombre est un temps en secondes ;
		datetime, pandas.Timestamp, numpy.datetime64 ou texte de date sont
		convertis. Illisible : ValueError (jamais un pas par defaut en silence)."""
		if isinstance(t, (int, float, np.integer, np.floating)) and not isinstance(t, bool):
			return float(t), "secondes"
		try:
			return pd.Timestamp(t).value / 1e9, "date"
		except (TypeError, ValueError):
			raise ValueError(
				"PIDController : Timestamp %r illisible (attendu un nombre de "
				"secondes ou une date)." % (t,)) from None

	def _resolve_dt(self):
		"""Pas d'integration (s) entre deux appels.

		Sans Timestamp (ou au premier appel) : `dt`. Sinon l'ecart REEL entre
		deux horodatages, sans plafond. Corrige le 28/09/2026 : l'ecart etait
		plafonne a 60 s et un horodatage `datetime` etait ignore au profit de
		`dt`, en silence -- un regulateur horaire integrait 60 fois trop peu.
		Meme instant rappele : 0 (la sortie est recalculee sans integrer).
		Horodatage qui recule, ou nombres et dates melanges : ValueError."""
		dt_default = max(1e-6, self._safe_float(self.dt, 1.0))
		now = self.Timestamp
		prev = self.prev_time
		if now is None or prev is None:
			if now is not None:
				self._en_secondes(now)        # illisible : leve des le 1er appel
			self.prev_time = now
			return dt_default

		s_now, nature_now = self._en_secondes(now)
		s_prev, nature_prev = self._en_secondes(prev)
		if nature_now != nature_prev:
			raise ValueError(
				"PIDController : Timestamp en %s apres un Timestamp en %s ; "
				"employer une seule convention." % (nature_now, nature_prev))
		dt = s_now - s_prev
		if dt < 0.0:
			raise ValueError(
				"PIDController : Timestamp %r anterieur au precedent %r (le temps "
				"recule) ; appeler reset() pour repartir." % (now, prev))
		self.prev_time = now
		return dt

	def calculate(self):
		dt = self._resolve_dt()

		raw_error = self._safe_float(self.setpoint, 0.0) - self._safe_float(self.measurement, 0.0)
		self.error = -raw_error if bool(getattr(self, "reverse_action", False)) else raw_error

		kp = self._safe_float(self.Kp, 0.02)
		ki = self._safe_float(self.Ki, 0.0)
		kd = self._safe_float(self.Kd, 0.0)
		out_min = self._safe_float(self.out_min, 0.0)
		out_max = self._safe_float(self.out_max, 1.0)
		if out_max < out_min:
			out_min, out_max = out_max, out_min

		i_min = self._safe_float(self.i_min, -2.0)
		i_max = self._safe_float(self.i_max, 2.0)
		if i_max < i_min:
			i_min, i_max = i_max, i_min

		self.p_term = kp * self.error
		# meme instant rappele (dt = 0) : pas de derivee ni d'integration
		self.d_term = kd * ((self.error - self.prev_error) / dt) if dt > 0 else 0.0

		# Anti-emballement (2026-09-24) : les bornes i_min / i_max portent sur la
		# CONTRIBUTION integrale Ki.integrale, dans l'unite de la SORTIE. Elles
		# portaient auparavant sur l'integrale brute (erreur x s) : avec Ki = 0,01
		# et i_max = 2, l'action integrale plafonnait a 0,02 et le regulateur ne
		# pouvait jamais annuler l'ecart statique (9 K d'ecart permanent mesure
		# sur une vanne 3 voies). S'y ajoute l'integration conditionnelle
		# ci-dessous (pas d'integration dans le sens de la saturation).
		integral_candidate = self.integral + (self.error * dt)
		i_term_candidate = ki * integral_candidate
		if i_term_candidate > i_max:
			i_term_candidate = i_max
		elif i_term_candidate < i_min:
			i_term_candidate = i_min
		if ki != 0.0:
			integral_candidate = i_term_candidate / ki
		unsat = self._safe_float(self.bias, 0.0) + self.p_term + i_term_candidate + self.d_term

		if unsat > out_max:
			self.output = out_max
			if self.error < 0.0:
				self.integral = integral_candidate
		elif unsat < out_min:
			self.output = out_min
			if self.error > 0.0:
				self.integral = integral_candidate
		else:
			self.output = unsat
			self.integral = integral_candidate

		self.i_term = ki * self.integral
		self.prev_error = self.error

		self.df = pd.DataFrame(
			{
				"PID": [
					self.Timestamp,
					self.setpoint,
					self.measurement,
					self.error,
					self.output,
					self.p_term,
					self.i_term,
					self.d_term,
				]
			},
			index=["Timestamp", "setpoint", "measurement", "error", "output", "p", "i", "d"],
		)
		return self.output
