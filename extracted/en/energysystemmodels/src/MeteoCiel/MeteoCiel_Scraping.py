from requests.packages import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# from bs4 import BeautifulSoup
import pandas as pd
# from datetime import datetime

import warnings

from MeteoCiel.MeteoCiel_dayScraping import MeteoCiel_dayScraping, MeteoCielAucuneDonnee
from MeteoCiel.DJU_costic import DJU_costic
import logging

logger = logging.getLogger(__name__)


class MeteoCielJoursManquantsWarning(UserWarning):
    """Des journees de la periode demandee n'ont pas pu etre recuperees."""

#############"aller chercher toutes les données historique########################
def MeteoCiel_histoScraping(code2,date_debut,date_fin,base_chauffage=18, base_refroidissement=23):
    """Historique journalier Meteociel et DJU (jour, mois, annee).

    Retourne ``(df_histo, df_day, df_month, df_year)``. Les colonnes de
    ``df_day``, ``df_month`` et ``df_year`` sont des noms simples.

    Journee manquante (CORRIGE LE 28/09/2026) : chaque jour est tente deux fois ;
    s'il echoue encore (page sans tableau, erreur reseau ou de lecture), il est
    SAUTE et consigne -- il n'arrete plus tout l'historique. La liste
    ``[(date, message), ...]`` est dans ``df_histo.attrs['jours_manquants']`` et
    un ``MeteoCielJoursManquantsWarning`` la resume. Si AUCUN jour n'est obtenu,
    ``MeteoCielAucuneDonnee`` est levee.
    """
    from tqdm import tqdm
    from datetime import datetime

    # Accumulation dans une liste puis pd.concat unique : DataFrame.append a ete
    # supprime en pandas 2.0 (et ._append est prive/deprecie). pd.concat existe
    # sur pandas <2 ET >=2 -> scraper fonctionnel quelle que soit la version.
    # Bonus : evite le cout O(n^2) de la concatenation repetee (~900 jours).
    frames=[]
    jours_manquants=[]
    date_reference=datetime(1970,1,1,1,0,0,0)
    Timestamp_debut=round((date_debut-date_reference).total_seconds())
    Timestamp_fin=round((date_fin-date_reference).total_seconds())

    #for annee2 in range(date_debut.year, date_fin.year+1):
    for current_Timestamp in tqdm(range(Timestamp_debut, Timestamp_fin,3600*24),desc='Evolution du temps de scraping'):
        current_date=datetime.fromtimestamp(current_Timestamp)
        erreur=None
        for _tentative in range(2):
            try:
                df=MeteoCiel_dayScraping(code2,current_date.year,current_date.month,current_date.day)
                erreur=None
                break
            except Exception as exc:  # reseau, page sans tableau, format inattendu
                erreur=exc
        if erreur is not None:
            jours_manquants.append((current_date, f"{type(erreur).__name__}: {erreur}"))
            continue
        if df.empty:
            jours_manquants.append((current_date, "tableau vide"))
            continue
        frames.append(df)

        #print("df_histo=====",df_histo)
    #df_histo.to_excel("fichier_meteociel_scap.xlsx", index=False)
    # Concatenation unique en preservant l'index datetime de chaque jour (comme .append)
    if not frames:
        raise MeteoCielAucuneDonnee(
            f"Meteociel : aucune journee recuperee pour la station {code2} entre "
            f"{date_debut} et {date_fin} ({len(jours_manquants)} jour(s) en echec ; "
            f"premier motif : {jours_manquants[0][1] if jours_manquants else 'periode vide'})")
    df_histo=pd.concat(frames)
    if jours_manquants:
        warnings.warn(
            f"Meteociel : {len(jours_manquants)} journee(s) sautee(s) sur la station "
            f"{code2} : " + ", ".join(str(d.date()) for d, _ in jours_manquants[:10])
            + (" ..." if len(jours_manquants) > 10 else "")
            + " -- detail dans df_histo.attrs['jours_manquants'].",
            MeteoCielJoursManquantsWarning, stacklevel=2)
    print("fin du scrapping...........")


    date='Timestamp'
    # Convert the column to numeric with errors='coerce'
    #print(df_histo)
    try:
        df_histo['Température'] = pd.to_numeric(df_histo['Température'], errors='coerce')
    except:
        logger.warning("les données de température n'ont pas été numérisées")
    print(df_histo.columns)

    try:
        df_histo = df_histo.dropna(subset=['Température'])
    except KeyError:
        logger.error("La colonne 'Température' n'existe pas dans df_histo.")

    # Identify the rows containing NaN values
    #problematic_rows = df[df['Température'].isna()]
    # Print the problematic rows
    #print(problematic_rows)

    #créer un index pour l'agregation
    #df_histo['date_only'] = df_histo[date].dt.strftime('%Y-%m-%d')
    df_histo['date_only']=df_histo.index
    df_histo['month_only']=df_histo.index
    df_histo['year_only']=df_histo.index

    df_histo['date_only'] =df_histo['date_only'].apply(lambda x: x.replace(hour=0, minute=0, second=0))
    #df_histo['month_only'] = df_histo[date].dt.strftime('%Y-%m')
    df_histo['month_only'] =df_histo['date_only'].apply(lambda x: x.replace(day=1,hour=0, minute=0, second=0))
    #df_histo['year_only'] = df_histo[date].dt.strftime('%Y')
    df_histo['year_only'] =df_histo['date_only'].apply(lambda x: x.replace(month=1,day=1,hour=0, minute=0, second=0))

    #print("df_histo.head()=====",df_histo.head())

    #calcul DJU 
    df_day=pd.DataFrame([])
    df_month=pd.DataFrame([])
    df_year=pd.DataFrame([])
    #calcul de la table jour
    if not df_histo.empty:
        df_day = df_histo.groupby('date_only').agg({'Température': ['mean','min', 'max']}) 
        df_day['DJU_Chauffage'], df_day['DJU_Rafraichissement'] = zip(*df_day.apply(
            lambda row: DJU_costic(row[('Température', 'min')], row[('Température', 'max')],base_chauffage=base_chauffage, base_refroidissement=base_refroidissement),
            axis=1
        ))

        df_day['month_only']=df_histo.groupby('date_only').agg({'month_only': ['first']})
        df_day['year_only']=df_histo.groupby('date_only').agg({'year_only': ['first']})
    
        #print(df_day.columns)

        #calcul de la table mois
        #df_month= df_day.groupby('month_only').agg({('DJU_Chauffage',''): ['sum']})
        df_month = df_day.groupby('month_only').agg({('DJU_Chauffage',''): ['sum'],('DJU_Rafraichissement',''): ['sum']})
        df_month['Température']=df_histo.groupby('month_only').agg({'Température': ['mean']})

        #print(df_month)

        #calcul de la table année
        #df_year= df_day.groupby('year_only').agg({('DJU_Chauffage',''): ['sum']})
        df_year= df_day.groupby('year_only').agg({('DJU_Chauffage',''): ['sum'],('DJU_Rafraichissement',''): ['sum']})
        df_year['Température']=df_histo.groupby('year_only').agg({'Température': ['mean']})

        #print(df_year)

        df_day.columns = [ 'Température_moyenne', 'Température_min', 'Température_max',
    'DJU_Chauffage', 'DJU_Rafraichissement', 'Month_only', 'Year_only']
        df_month.columns = ['DJU_Chauffage', 'DJU_Rafraichissement', 'Température']
        # CORRIGE LE 28/09/2026 : df_year gardait des colonnes MultiIndex
        # (('DJU_Chauffage', '', 'sum'), ...), contrairement a df_month.
        df_year.columns = ['DJU_Chauffage', 'DJU_Rafraichissement', 'Température']


   

 
    df_histo.attrs['jours_manquants'] = jours_manquants
    return df_histo,df_day, df_month, df_year
    





