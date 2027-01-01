from .StraightPipe import Object as StraightPipe
from .EdgedBend import Object as EdgedBend
from .TeeJunction import Object as TeeJunction
from .IrisDamper import Object as IrisDamper
from .BladeDamper import Object as BladeDamper
from .Obstruction import Object as Obstruction
from .Filter import Object as Filter
from .Balancing import BranchState, required_register_losses, xi_from_added_loss, kt_from_flow_and_dp

# ⚠️ `FanSystemEffect` n'est VOLONTAIREMENT pas re-exporte ici (story 80-7).
# Un effet de systeme degrade la performance du VENTILATEUR ; ce n'est pas
# une resistance de reseau et il ne s'additionne pas aux pertes de gaines
# (2021 SI, ch.21, p.21.12). Le tenir hors de la liste des composants de
# reseau evite qu'un parcours generique l'y compte deux fois. Il s'importe
# explicitement :
#     from ThermodynamicCycles.Aeraulic import FanSystemEffect

__all__ = [
	'StraightPipe',
	'EdgedBend',
	'TeeJunction',
	'IrisDamper',
	'BladeDamper',
	'Obstruction',
	'Filter',
	'BranchState',
	'required_register_losses',
	'xi_from_added_loss',
	'kt_from_flow_and_dp',
]
