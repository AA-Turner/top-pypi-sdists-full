
import requests
import math

import os
import sys

cwd = os.getcwd()
#print("+++--------------+++++++++=",cwd)
cwd=cwd.replace("\\", "/")
#print("+++++------------++++++++++=",cwd)

#pip install requests[security]
 
sys.path.insert(0, os.path.join( os.path.dirname(__file__), "" , ""))
config_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
#print("config path.........................",config_path)

from configparser import ConfigParser


#: Variable d'environnement lue EN PRIORITE pour la cle d'API.
ENV_API_KEY = "OPENWEATHERMAP_API_KEY"


class MissingApiKeyError(RuntimeError):
    """Aucune cle d'API OpenWeatherMap n'a ete fournie."""


def get_api_key():
    """Cle d'API OpenWeatherMap.

    Ordre de lecture (CORRIGE LE 28/09/2026 : une cle reelle etait livree dans
    le paquet, utilisee et exposee par tout installateur) :

    1. la variable d'environnement ``OPENWEATHERMAP_API_KEY`` ;
    2. l'entree ``api`` de la section ``[DonneesMeteo]`` de ``config.ini``
       (livree VIDE ; ecrasee par ``pip install --upgrade``, preferez 1.).

    Leve ``MissingApiKeyError`` si aucune des deux ne fournit de cle. La valeur
    n'est jamais imprimee.
    """
    cle = os.environ.get(ENV_API_KEY, "").strip()
    if cle:
        return cle
    config = ConfigParser()
    config.read(config_path)
    if config.has_section('DonneesMeteo'):
        cle = config['DonneesMeteo'].get('api', '').strip()
    if cle:
        return cle
    raise MissingApiKeyError(
        "Aucune cle d'API OpenWeatherMap : definissez la variable "
        f"d'environnement {ENV_API_KEY} (recommande), ou renseignez "
        f"api= dans la section [DonneesMeteo] de {config_path}. "
        "Une cle personnelle s'obtient sur https://home.openweathermap.org/api_keys."
    )

def get_location():
    config = ConfigParser()
    config.read(config_path)
    #print(config['Location']['Town'])
    return config['Location']['Town'],config['Location']['lat'],config['Location']['lon']

 
def get_weather(api_key, location,lat,lon):
    if math.isnan(float(lat)) ^ math.isnan(float(lon)) :
        url="http://api.openweathermap.org/data/2.5/weather?lat={}&lon={}&appid={}".format(lat,lon, api_key)
       # print("url=",url)
    
    else:
        # url = "http://api.openweathermap.org/data/2.5/weather?q={}&appid={}".format(location, api_key)
         url="http://api.openweathermap.org/data/2.5/weather?lat={}&lon={}&appid={}".format(lat,lon, api_key)
        # print("url_town=",url)
       
    # Le QTimer du nœud Météo pilote les nouvelles tentatives. Une boucle de
    # reconnexion ici bloquerait définitivement son worker après une coupure.
    r = requests.get(url, timeout=(5, 5))
    r.raise_for_status()
    return r.json()
 


#get_api_key()
