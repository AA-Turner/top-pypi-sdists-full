from enum import StrEnum


class SiteLoginCheckUpdatePlacesItem(StrEnum):
    CF7 = "cf7"
    COMMENTS = "comments"
    ELEMENTOR = "elementor"
    EVEREST = "everest"
    FLUENT = "fluent"
    FORMIDABLE = "formidable"
    FORMINATOR = "forminator"
    HAPPYFORMS = "happyforms"
    KADENCE = "kadence"
    LOGIN = "login"
    LOSTPASSWORD = "lostpassword"
    MC4WP = "mc4wp"
    METFORM = "metform"
    NINJA = "ninja"
    OTTER = "otter"
    REGISTER = "register"
    SPECTRA = "spectra"
    WPFORMS = "wpforms"

    def __str__(self) -> str:
        return str(self.value)
