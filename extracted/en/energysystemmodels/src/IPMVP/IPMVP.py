import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression
from scipy.stats import t
from sklearn.metrics import mean_squared_error
from sklearn.preprocessing import PolynomialFeatures



import numpy as np
#pip install statsmodels 
import statsmodels.api as sm

import docx
from docx.shared import Inches,RGBColor
import matplotlib.pyplot as plt

def _ajouter_figure(doc, fig, largeur=6):
    """Insere ``fig`` dans ``doc`` via un tampon PNG EN MEMOIRE.

    Avant le 2026-12-02, chaque figure etait ecrite dans le dossier COURANT
    (``conso_ref.png``, ``conso_suivi.png``, ``eco-ANTE-POST.png``,
    ``eco-POST-ANTE.png``) puis relue : lancee depuis la racine du depot, la
    suite y laissait quatre fichiers que ``.gitignore`` devait cacher. Meme
    image (memes options de ``savefig``), aucun fichier ecrit."""
    import io
    tampon = io.BytesIO()
    fig.savefig(tampon, format='png')
    tampon.seek(0)
    doc.add_picture(tampon, width=Inches(largeur))


def docx_report(y_bl,y_report,df,df_report,conformite,conformite_report,table_incertitude,table_incertitude_report,df_savings,report_prediction,bl_prediction,start_baseline_period,end_baseline_period,start_reporting_period,end_reporting_period,site="****"):
    #pip install python-docx
    
    # Créer un nouveau document
    doc = docx.Document()

    # Ajouter un titre
    doc.add_heading('Rapport de mesure et vérification', 0)

    #Ajoutez un premier chapitre à votre rapport :
    doc.add_heading("1. Contexte du projet", level=1)
    # Ajouter un paragraphe de texte
    doc.add_paragraph("Ce projet s’inscrit dans le cadre des objectifs de réduction des consommations d’énergie sur le site de "+str(site)+ ". Il vise à réduire la consommation d’énergie liée au chauffage. La solution repose sur la mise en œuvre d’un système de pilotage des vannes thermostatiques en fonction des besoins thermiques des salles .")
    #doc.add_page_break()
    doc.add_heading("2. Description de la ou des AAPE", level=1)
    doc.add_paragraph("L’AAPE (Action d’Amélioration de la Performance Energétique) consiste à réguler les températures pièce par pièce et heure par heure en fonction des plannings d’occupation et de l’occupation réelle en agissant sur des vannes connectées. L’algorithme de régulation apprend également du comportement thermique du bâtiment afin d’adapterau plus juste la mise en marche et l’arrêt du chauffage.")
    doc.add_paragraph("Comment l’AAPE agit sur les consommations ?")
    doc.add_paragraph("Cette AAPE réduit la consommation d’énergie des zones inoccupées et améliore le confort. Par rapport à un planning de chauffe traditionnel pour lequel toutes les zones d’un bâtiment sont chauffées de manière quasiment égale voire continue en journée, les températures de consignes sont ici adaptées zone par zone en fonction de leur occupation prévisionnelle, de l’occupation réelle mesurée et du comportement de la pièce. L’occupation réelle mesurée pemet de réaliser des réduits de consigne pour générer une économie au-delà du respect du planning de consigne défini initialement. ")
    doc.add_paragraph("Cette AAPE génère en moyenne une économie de 25% sur la consommation de gaz.")


    #doc.add_page_break()
    doc.add_heading("3. Option M&V choisie pour l’AAPE", level=1)
    doc.add_paragraph("L’option choisie est :")
    doc.add_paragraph("l’option B, si le gain envisagé ne concerne qu'un sous ensemble du site et non l’ensemble du site. Il apparaît plus judicieux d’isoler l’AAPE sur son périmètre et de mesurer les consommations de gaz liées au chauffage avec l’ensemble des paramètres influents.")
    doc.add_paragraph("l’option C, si le gain envisagé concerne l’ensemble du site avec un compteur général d'un fournisseur d'énergie. Sont utilisées, ici les relevés de consommation de gaz de l’ensemble du site ainsi que les mesures de l'ensemble des facteurs infulents .")

    #doc.add_page_break()
    doc.add_heading("4. Rappel de la période de référence", level=1)
    doc.add_paragraph("La période de référence est du "+str(start_baseline_period)+" au "+str(end_baseline_period))
    #tracer la consommation de la periode de référence
    fig, ax = plt.subplots()
    ax.plot(y_bl.index, y_bl.iloc[:, 0], label=y_bl.columns[0])
    ax.set_xlabel('Date')
    ax.set_ylabel(y_bl.columns[0])
    ax.legend(loc='upper right')
    _ajouter_figure(doc, fig)          # conso_ref : en memoire, plus de .png ecrit
    # Ajouter une légende ou un titre à l'image
    caption = doc.add_paragraph('Figure 1. Consommation de la période de référence')
    caption.alignment = 1  # Aligner le texte au centre
    caption.bold = True  # Mettre en gras le texte de la légende

        ############ Créer une table avec la même forme que le dataframe#################
    y_bl_describe=y_bl.describe()
    y_bl_describe.loc["sum"]=y_bl.sum()
    y_bl_describe=y_bl_describe.round(2)
    table = doc.add_table(rows=y_bl_describe.shape[0]+1, cols=y_bl_describe.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(y_bl_describe.shape[-1]):
        table.cell(0,j+1).text = str(y_bl_describe.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(y_bl_describe.shape[0]):
        table.cell(i+1,0).text = str(y_bl_describe.index[i])
        for j in range(y_bl_describe.shape[-1]):
            table.cell(i+1,j+1).text = str(y_bl_describe.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################

    #doc.add_page_break()
    doc.add_heading("5. La période de suivi", level=1)
    doc.add_paragraph("La période de suivi de ce rapport est du "+str(start_reporting_period)+" au "+str(end_reporting_period))
    
    fig, ax = plt.subplots()
    ax.plot(y_report.index, y_report.iloc[:, 0],label=y_report.columns[0])
    ax.set_xlabel('Date')
    ax.set_ylabel(y_report.columns[0])
    ax.legend(loc='upper right')

    _ajouter_figure(doc, fig)          # conso_suivi : en memoire, plus de .png ecrit
    # Ajouter une légende ou un titre à l'image
    caption = doc.add_paragraph('Figure 2. Consommation de la période de suivi')
    caption.alignment = 1  # Aligner le texte au centre
    caption.bold = True  # Mettre en gras le texte de la légende

    ############ Créer une table avec la même forme que le dataframe#################
    y_report_describe=y_report.describe()
    y_report_describe.loc["sum"]=y_report.sum()
    y_report_describe=y_report_describe.round(2)
    table = doc.add_table(rows=y_report_describe.shape[0]+1, cols=y_report_describe.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(y_report_describe.shape[-1]):
        table.cell(0,j+1).text = str(y_report_describe.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(y_report_describe.shape[0]):
        table.cell(i+1,0).text = str(y_report_describe.index[i])
        for j in range(y_report_describe.shape[-1]):
            table.cell(i+1,j+1).text = str(y_report_describe.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################
     
     
    #doc.add_page_break()
    doc.add_heading("6. Modèle de calcul des économies d'énergie", level=1)
    doc.add_heading("6.1. Modèle ANTE", level=2)
    doc.add_paragraph("Nous proposons ici d'évaluer un modèle sur la base la pèriode de référence qui sera appliqué sur la période de suivi pour le calcul des économies")

        ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=df.shape[0]+1, cols=df.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(df.shape[-1]):
        table.cell(0,j+1).text = str(df.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(df.shape[0]):
        table.cell(i+1,0).text = str(df.index[i])
        for j in range(df.shape[-1]):
            table.cell(i+1,j+1).text = str(df.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################
    doc.add_heading("6.1.1. conformité du Modèle ANTE", level=3)
    ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=conformite.shape[0]+1, cols=conformite.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(conformite.shape[-1]):
        table.cell(0,j+1).text = str(conformite.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(conformite.shape[0]):
        table.cell(i+1,0).text = str(conformite.index[i])
        for j in range(conformite.shape[-1]):
            table.cell(i+1,j+1).text = str(conformite.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################

    doc.add_heading("6.1.2. Incertitude du Modèle ANTE", level=3) 
        ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=table_incertitude.shape[0]+1, cols=table_incertitude.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(table_incertitude.shape[-1]):
        table.cell(0,j+1).text = str(table_incertitude.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(table_incertitude.shape[0]):
        table.cell(i+1,0).text = str(table_incertitude.index[i])
        for j in range(table_incertitude.shape[-1]):
            table.cell(i+1,j+1).text = str(table_incertitude.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################


  

    doc.add_heading("6.2. Modèle POST", level=2)
    doc.add_paragraph("Nous proposons ici d'évaluer un modèle sur la base la pèriode de suivi qui sera appliqué sur la période de référence dans le cas ou les données de la période de référence ne sont pas suffisantes pour établir un modèle valide")

        ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=df_report.shape[0]+1, cols=df_report.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(df_report.shape[-1]):
        table.cell(0,j+1).text = str(df_report.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(df_report.shape[0]):
        table.cell(i+1,0).text = str(df_report.index[i])
        for j in range(df_report.shape[-1]):
            table.cell(i+1,j+1).text = str(df_report.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################
    doc.add_heading("6.2.1. conformité du Modèle POST", level=3)
           ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=conformite_report.shape[0]+1, cols=conformite_report.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(conformite_report.shape[-1]):
        table.cell(0,j+1).text = str(conformite_report.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(conformite_report.shape[0]):
        table.cell(i+1,0).text = str(conformite_report.index[i])
        for j in range(conformite_report.shape[-1]):
            table.cell(i+1,j+1).text = str(conformite_report.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################

    doc.add_heading("6.2.2. Incertitude du Modèle POST", level=3)
        ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=table_incertitude_report.shape[0]+1, cols=table_incertitude_report.shape[1]+1)
    # Ajouter l'en-tête de colonne
    for j in range(table_incertitude_report.shape[-1]):
        table.cell(0,j+1).text = str(table_incertitude_report.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Index'
    # Ajouter les données du dataframe
    for i in range(table_incertitude_report.shape[0]):
        table.cell(i+1,0).text = str(table_incertitude_report.index[i])
        for j in range(table_incertitude_report.shape[-1]):
            table.cell(i+1,j+1).text = str(table_incertitude_report.iloc[i,j])
    table.style = 'Colorful List Accent 1'
    ############################################################################


    doc.add_heading("7. Calcul des économies d'énergie : option ANTE-POST et option POST-ANTE", level=1)
              ############ Créer une table avec la même forme que le dataframe#################
    table = doc.add_table(rows=df_savings.shape[0]+1, cols=df_savings.shape[1]+1)
  
  
            

    # Ajouter l'en-tête de colonne
    for j in range(df_savings.shape[-1]):
        table.cell(0,j+1).text = str(df_savings.columns[j])   # nom de colonne non texte (ex. 0) : python-docx exige str
    # Ajouter l'en-tête de ligne
    table.cell(0,0).text = 'Méthode de calcul'
    # Ajouter les données du dataframe
    for i in range(df_savings.shape[0]):
        table.cell(i+1,0).text = str(df_savings.index[i])
        for j in range(df_savings.shape[-1]):
            table.cell(i+1,j+1).text = str(df_savings.iloc[i,j])
    # Adding style to a table
    table.style = 'Colorful List Accent 1'
    ############################################################################


    #Economies ANTE-POST###############""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(y_bl.index, y_bl.iloc[:, 0],label="relevé base de référence")
    ax.plot(y_report.index, y_report.iloc[:, 0],label="relevé période de suivi")
    ax.plot(report_prediction.index, report_prediction.iloc[:, 0],label="modèle IPMVP")

    ax.set_xlabel('Date')
    ax.set_ylabel(y_bl.columns[0])
    ax.legend(loc='upper right')

    _ajouter_figure(doc, fig)          # eco-ANTE-POST : en memoire, plus de .png ecrit
    # Ajouter une légende ou un titre à l'image
    caption = doc.add_paragraph('Figure 3. Application du modèle sur la période POST')
    caption.alignment = 1  # Aligner le texte au centre
    caption.bold = True  # Mettre en gras le texte de la légende
    #########################""""

    #Economies POST-ANTE###############""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(y_bl.index, y_bl.iloc[:, 0], label='relevé base de référence')
    ax.plot(y_report.index, y_report.iloc[:, 0], label='relevé période de suivi')
    ax.plot(bl_prediction.index, bl_prediction.iloc[:, 0],label="modèle IPMVP")
    ax.set_xlabel('Date')
    ax.set_ylabel(y_bl.columns[0])
    ax.legend(loc='upper right')

    _ajouter_figure(doc, fig)          # eco-POST-ANTE : en memoire, plus de .png ecrit
    # Ajouter une légende ou un titre à l'image
    caption = doc.add_paragraph('Figure 4. Application du modèle sur la période ANTE')
    caption.alignment = 1  # Aligner le texte au centre
    caption.bold = True  # Mettre en gras le texte de la légende
    #########################""""

    #Ajoutez un deuxième chapitre à votre rapport :
    # doc.add_page_break()
    # doc.add_heading("Chapitre 2", level=1)

      # ajouter un nouveau style Equation
    # equation_style = doc.styles.add_style('Equation', docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
    # equation_style.base_style = doc.styles['Normal']
    # equation_style.font.size = docx.shared.Pt(12)
    # equation_style.font.name = 'Cambria Math'

    # ajouter un paragraphe contenant une équation avec des exposants
    # ajouter un paragraphe contenant l'équation
    # eq = doc.add_paragraph('', style='Equation')
    # eq.add_run('a').font.superscript = True
    # eq.add_run('x').font.subscript = True
    # eq.add_run('² + b = 0').font.subscript = True



    
    # Enregistrer le document
    
    # caracteres interdits dans un nom de fichier Windows (le site par defaut
    # « **** » rendait le rapport impossible a enregistrer) : remplaces par « _ »,
    # un nom deja valide est inchange
    import re
    nom_site = re.sub(r'[<>:"/\|?*]', '_', str(site))
    doc.save(nom_site+'_rapport_M&V_'+datetime.now().strftime("%Y-%m-%d %H%M%S")+'.docx')

def references():
    """Citations des regles statistiques (validees a l'appel, pas a l'import)."""
    from ThermodynamicCycles.References import cite
    return (
        cite('dodge_2008', page='493', note='regle de decision sur |t|'),
        cite('dodge_2008', page='496',
             note="regression par l'origine : n - 1 degres de liberte"),
        cite('cornillon_matzner_lober_2011', chapter='1', page='20',
             note='eq. 1.7 : intervalle de confiance d une prevision'),
    )


def creation_plynome(X,degree=1):
    if degree==1:
        X=X

    else: 
        # créer un objet PolynomialFeatures avec un degré de 2
        poly = PolynomialFeatures(degree=degree, include_bias=False)
        # transformer les données du DataFrame en un ensemble de données polynomiales de degré 2
        X_poly = poly.fit_transform(X)

        # Obtenir les noms des colonnes pour le nouveau dataframe
        # get_feature_names() supprimé en scikit-learn >=1.0 -> get_feature_names_out()
        col_names = poly.get_feature_names_out(X.columns)
        # Créer un nouveau dataframe avec les noms de colonnes
        X_poly = pd.DataFrame(X_poly, columns=col_names,index=X.index)
        # afficher les données transformées
        X=X_poly
    print("X_poly=",X)

    return X



# supp les val aber.
def drop_outliers (df,seuil_z_scores):
    """Exclut les lignes dont un z-score depasse ``seuil_z_scores`` EN VALEUR ABSOLUE.

    z = (x - moyenne) / ecart-type (ecart-type d'echantillon, pandas).
    Retourne ``(df_conserve, df_exclu)``.

    CORRIGE LE 28/09/2026 : le test portait sur le z-score SIGNE
    (``z < seuil``) ; un releve anormalement BAS (compteur bloque, mois non
    releve, z = -4,6) n'etait jamais exclu, seul un releve haut l'etait.
    Changement de comportement : a seuil egal, des releves bas sont desormais
    exclus. Le seuil par defaut de ``Mathematical_Models`` (8) est inchange.
    """
    # Select only the numeric columns
    df = df.select_dtypes(include=np.number)
    # Calculate the z-score for the numeric columns
    z_scores = ((df - df.mean()) / df.std()).abs()
    print("|z_scores| max----------------------",z_scores.max())
    # Get the location of the outliers
    outlier_location = np.argwhere((z_scores >= seuil_z_scores).values)
    #valeur à supprimer
    df_out = df[(z_scores >= seuil_z_scores).any(axis=1)]
    print(df_out.index,type(df_out.index))

    if df_out.empty or df_out.isnull().all(axis=1).any():
        pass
    else:
        print("valeurs à supprimer",df_out,outlier_location )

    # Exclure les lignes dont un |z| atteint le seuil
    df = df[(z_scores < seuil_z_scores).all(axis=1)]
    #print(df)
    return df,df_out


def agreger_avec_duree(y, X, regle, nom_duree='duree_jours'):
    """Agrege `y` et `X` a la maille `regle` et AJOUTE la duree des periodes.

    POURQUOI CETTE FONCTION EXISTE (item 42, mesure de l'it. 38)
    -------------------------------------------------------------
    Si la consommation journaliere suit ``y = a + b.x``, sommer ``n`` jours
    donne ``Sy = n.a + b.Sx``. Tant que ``n`` est CONSTANT -- un jour, sept
    jours -- la pente ``b`` est rigoureusement conservee. En maille MENSUELLE
    elle ne l'est plus : les mois font 28 a 31 jours, le terme ``n.a`` varie
    d'un point a l'autre, et une regression qui n'a qu'une constante reporte
    sur la pente ce qu'elle ne peut pas expliquer. Mesure : **-1,00 %** sur la
    pente (`test_IPMVP_differential_mesh.py`).

    Le remede est dans l'algebre elle-meme : ``n`` doit devenir une VARIABLE
    EXPLICATIVE. Le modele ajuste alors ``Sy = c + a.n + b.Sx``, ou ``a`` est
    la consommation fixe journaliere et ``b`` la sensibilite recherchee.

    Rien de tout cela ne depend d'une source bibliographique : c'est de
    l'algebre. C'est aussi pour cela que la correction peut etre prise ici,
    alors que les SEUILS de conformite, eux, attendent leur ouvrage (item 40).

    La duree est COMPTEE sur les donnees, jamais deduite du calendrier : c'est
    le nombre de points sources tombant dans chaque periode. Une serie a trous
    donne donc la duree reellement observee, ce qui est la grandeur utile.

    Parametres
    ----------
    y, X : DataFrame indexes par le temps, a la maille fine.
    regle : regle de re-echantillonnage pandas ('D', 'W', 'ME'...).
    nom_duree : nom de la colonne ajoutee a X.

    Retour
    ------
    (y_agrege, X_agrege) -- X_agrege porte `nom_duree` en derniere colonne.
    """
    y = pd.DataFrame(y)
    X = pd.DataFrame(X)
    if nom_duree in X.columns:
        raise ValueError(
            "la colonne %r existe deja dans X : choisir un autre `nom_duree`"
            % (nom_duree,))

    y_agrege = y.resample(regle).sum()
    X_agrege = X.resample(regle).sum()
    # duree COMPTEE, pas deduite : nombre de points sources par periode
    duree = y.iloc[:, [0]].resample(regle).count()
    X_agrege[nom_duree] = duree.iloc[:, 0].astype(float)
    return y_agrege, X_agrege


#: Seuils appliques par `conformite_ipmvp`. ATTENTION : ils n'ont AUCUNE source
#: detenue -- le registre du depot interdit d'attribuer un calcul a l'IPMVP, et
#: leur origine reelle (ASHRAE Guideline 14) n'est pas dans la bibliotheque
#: (item 40 de la file). Ils sont ici parce que le code les applique, pas parce
#: qu'une source les fonde.
SEUIL_R2 = 0.75
SEUIL_CV_RMSE = 0.20


def conformite_ipmvp(r2, cv_remse, stat_t, stat_t_normale95,
                     r2_brut=None, cv_remse_brut=None, t_signe=False):
    """Table de conformite. Les valeurs AFFICHEES restent `r2` et `cv_remse`.

    Statistique t : une variable est retenue si ``|t| >= stat_t_normale95``
    (test bilateral ; Dodge, *The Concise Encyclopedia of Statistics*,
    Springer, 2008, p. 493 : H0 rejetee si |t| > t_{alpha/2, n-2}). Avant le
    2026-12-23, t etait compare AVEC SON SIGNE : toute variable a effet negatif
    etait declaree non conforme (t = -180,5). ``t_signe=True`` rend ce calcul.

    ECART MESURE A L'IT. 65 (item 41). `regression_model` arrondit R2 et
    CV(RMSE) a deux decimales AVANT d'appeler cette fonction. Les seuils
    effectifs ne sont donc pas 0,75 et 0,20 mais **0,745** et **0,205** : un
    modele a R2 = 0,7451 est declare conforme alors qu'il echoue au critere
    annonce.

    Nuance que l'arrondi reserve, et qui n'est pas celle qu'on attend :
    `round(0.745, 2)` vaut **0,74**, pas 0,75 -- 0,745 n'est pas representable
    en binaire et vaut en realite 0,744999...  La borne du R2 est donc juste
    AU-DESSUS de 0,745, tandis que celle du CV(RMSE) inclut bien 0,205.

    `r2_brut` / `cv_remse_brut` : valeurs NON arrondies sur lesquelles juger.
    Fournies, elles rendent le verdict conforme au critere annonce ; absentes,
    le comportement historique est conserve tel quel.
    """
    juge_r2 = r2 if r2_brut is None else r2_brut
    juge_cv = cv_remse if cv_remse_brut is None else cv_remse_brut

    conformite=[]
    if juge_r2>=SEUIL_R2:
        conformite.append([r2,True])
    else:
        conformite.append([r2,False])
    if juge_cv<=SEUIL_CV_RMSE:
        conformite.append([cv_remse,True])
    else:
        conformite.append([cv_remse,False])

    conformite=(pd.DataFrame(conformite,index=["r2","cv_remse"],columns=["valeur","conformité IPMVP"]))
    stat_t = stat_t.rename(index={stat_t.index[0]: 'valeur'})
    stat_t_T=stat_t.T
    stat_t_T["conformité IPMVP"] = stat_t_T["valeur"].apply(lambda x: True if (x is not None and (float(x) if t_signe else abs(float(x))) >= stat_t_normale95) else False)
    
    conformite=pd.concat([conformite,stat_t_T])
    # print(conformite)

    return conformite

# stat_t=pd.DataFrame([[-0.072971,12.51099,None,None]],columns=["stat_t_const",  "stat_t_DJU",  "stat_t_x2" , "stat_t_x3"],index=["valeur"])    
# conformite_ipmvp(0.9,0.1,stat_t)
def regression_model(X_bl,y_bl,approache,imposed_intercept=None,niveau_confiance=0.8,
                     conformite_sur_valeurs_arrondies=True,
                     ddof_constante_imposee='n-p'):
    """Regression lineaire de ``y_bl`` sur ``X_bl`` et ses statistiques.

    Degres de liberte du residu : ``n - p - 1`` avec une constante estimee,
    ``n - p`` avec une constante imposee, qui n'est pas estimee (Dodge, *The
    Concise Encyclopedia of Statistics*, Springer, 2008, p. 496 : regression
    par l'origine sur 12 points, 11 degres de liberte, s2 = 1,8). Ils entrent
    dans rmse, CV(RMSE), les t de Student et les precisions.

    ``ddof_constante_imposee='n-p-1'`` rend le calcul d'avant le 2026-12-23
    (10 degres et 1,976 sur ce cas). Sans effet si ``imposed_intercept`` est
    absent.

    ``df`` garde ses valeurs arrondies ; ``df.attrs['valeurs_brutes']`` donne
    r2, rmse, cv_rmse, ddof, stat_t et serr sans arrondi (depuis le 2026-12-23).
    """
    if ddof_constante_imposee not in ('n-p', 'n-p-1'):
        raise ValueError("ddof_constante_imposee %r inconnu : 'n-p' ou 'n-p-1'"
                         % (ddof_constante_imposee,))
    #approache="ANTE-POST"
    # Modeling :
    if imposed_intercept is None:
        # Comportement historique : l'ordonnee (constante) est estimee librement.
        model = LinearRegression()
        model.fit(X_bl,y_bl)
    else:
        # Constante imposee par l'analyste (0 = regression par l'origine, ou une
        # valeur choisie). On ajuste UNIQUEMENT les pentes sur le residu
        # (y - b0), puis on fixe l'ordonnee a b0 pour que predict() = a.X + b0.
        _b0 = float(imposed_intercept)
        model = LinearRegression(fit_intercept=False)
        model.fit(X_bl, y_bl - _b0)
        model.intercept_ = np.array([_b0])
    y_pred = model.predict(X_bl) # predicted consumption
    
    n = len(y_bl) # nombre de population
    p=X_bl.shape[1] #nb variables explicatives

    # Calcul du R2
    r2 = model.score(X_bl, y_bl)
    #print('R2:', r2)

    # Affichage des coefficients et l'intercept
    coefficients = []
    for p_ in range(p):
        coefficients.append(model.coef_[0, p_])
    
    const = model.intercept_[0]



    # Calcul du RMSE
    mse = mean_squared_error(y_bl, y_pred)  # squared=True est le défaut (supprimé en sklearn >=1.4)
    if imposed_intercept is not None and ddof_constante_imposee == 'n-p':
        ddof=max(n-p,0) # constante imposee, non estimee
    else:
        ddof=max(n-p-1,0) # le degrès de liberté (comme celui d'excel)
    rmse=(mse*((n)/ddof))**0.5 #comme celui d'excel

    stat_t_normale95=t.ppf(1-0.05/2, ddof)
    print("statistique ************************************* loi normale",ddof,stat_t_normale95)
    
   
    #calcul du CV_RMSE
    cv_rmse=rmse/y_bl.mean().iloc[0]

    ######################calculs d'incertitude##################################################
    # niveau_confiance est desormais un parametre (defaut 0.8, comportement historique)
    gamma=(1-niveau_confiance)/2
    stat_t_normale=t.ppf(niveau_confiance+gamma, ddof)
    
    print("statistique t loi normale",ddof,stat_t_normale)
    precision_absolue=stat_t_normale*rmse
    precision_relative=precision_absolue/y_bl.mean().iloc[0]


    table_incertitude=pd.DataFrame({"valeurs":[gamma,niveau_confiance,stat_t_normale,rmse,precision_absolue,precision_relative]},index=["gamma","niveau_confiance","stat_t_normale","Erreur type (rmse)","precision_absolue +/-","precision_relative"]).round(2)
    print(table_incertitude)
    #############################################################################################################################################################################################################
   

    # calcul des erreurs standard...................................................
    # Calculer les erreurs types des coefficients
    # add a constant term to the input data for statsmodels
    # fit a linear regression model using statsmodels
    if imposed_intercept is None:
        X_bl_withConst = sm.add_constant(X_bl)
        model_sm = sm.OLS(y_bl, X_bl_withConst).fit()
    else:
        # Constante imposee : erreurs-types du MEME modele que celui ajuste
        # (pentes seules sur y - b0, SANS constante libre). La constante n'est
        # pas estimee : elle n'a ni erreur-type ni statistique t, et ne figure
        # donc pas dans stat_t ni dans la table de conformite.
        # CORRIGE LE 28/09/2026 : les erreurs-types venaient d'un modele a
        # constante libre (sm.add_constant) ; la pente imposee etait divisee par
        # l'erreur-type d'une autre pente (stat_t_DJU = 100 au lieu de ~65 sur
        # le cas du guide) et stat_t_const valait 0, declare non conforme.
        # CORRIGE LE 2026-12-23 : ddof est compte n - p, comme statsmodels.
        model_sm = sm.OLS(y_bl - float(imposed_intercept), X_bl).fit()
    # extract the standard errors of the coefficients from the statsmodels model
    serr = pd.DataFrame(model_sm.bse).T
    serr = serr.rename(index={0: approache})
    #serr=serr.add_prefix("SE_")

    # print the standard errors
    print("serr====================",serr)

    const_coef=(pd.DataFrame([np.concatenate(([const], coefficients))],columns=np.concatenate((['const'], X_bl.columns)).tolist()).rename(index={0: approache})).astype(float)
    print("const_coef=========================",const_coef)

    #calcul de la statistique t de chaque coef
    #stat_t=const_coef.astype(float).div(serr.astype(float))
   
    print(list(serr.columns),list(const_coef.columns))
    if imposed_intercept is None:
        stat_t=const_coef.div(serr)
    else:
        # la constante imposee n'a pas de statistique t (voir plus haut)
        stat_t=const_coef.drop(columns=['const']).div(serr)
    
    #print("stat_t===============",stat_t)

    stat_t=stat_t.add_prefix("stat_t_")

    print("stat_t===============",stat_t)
    
    # valeurs BRUTES conservees avant arrondi : voir conformite_ipmvp (item 41)
    r2_brut, cv_rmse_brut = float(r2), float(cv_rmse)
    # memes valeurs, publiees sans arrondi dans df.attrs['valeurs_brutes']
    valeurs_brutes = {"r2": r2_brut, "rmse": float(rmse), "cv_rmse": cv_rmse_brut,
                      "ddof": int(ddof), "stat_t_normale95": float(stat_t_normale95),
                      "stat_t": {k: float(v) for k, v in stat_t.iloc[0].items()},
                      "serr": {k: float(v) for k, v in serr.iloc[0].items()}}

    #arrondir
    serr=serr.round(1)
    stat_t=stat_t.round(1)
    r2=round(r2,2)
    rmse=round(rmse,1)
    cv_rmse=round(cv_rmse,2)
    ddof=round(ddof,0)
    const_coef=const_coef.round(10)

   
    

    # Modèle y_predicted_arr = modèle y avec arrondis [const,DJU,planning]:
    df=pd.DataFrame([[r2,rmse,cv_rmse,ddof]], columns=["r2","rmse","cv_rmse","ddof"], index=[approache])
  
    df=pd.merge( const_coef.add_prefix("coef_"),df, left_index=True, right_index=True)
    df=pd.merge(df, serr.add_prefix("serr_"), left_index=True, right_index=True)
    df=pd.merge(df,stat_t, left_index=True, right_index=True).T
    df.attrs["valeurs_brutes"] = valeurs_brutes

    y_pred=pd.DataFrame(y_pred)   
    y_pred = y_pred.set_index(y_bl.index)  

    if conformite_sur_valeurs_arrondies:
        conformite=conformite_ipmvp(r2,cv_rmse,stat_t,stat_t_normale95)
    else:
        conformite=conformite_ipmvp(r2,cv_rmse,stat_t,stat_t_normale95,
                                    r2_brut=r2_brut,
                                    cv_remse_brut=cv_rmse_brut)

    return model,y_pred,df,conformite,table_incertitude


def incertitude_savings(rmse, ddof, moyenne, gain_pct, duree_contrat_mois,
                        duree_reporting_mois, niveau_confiance=0.8,
                        erreur_coefficients=False, X_reference=None,
                        X_contrat=None, X_reporting=None,
                        constante_estimee=True):
    """Incertitude PROPAGEE de l'economie annoncee (protocole IPMVP).

    A partir de l'erreur-type du modele de reference (``rmse``), des degres de
    liberte (``ddof``) et de la moyenne de consommation de la periode de
    reference (``moyenne``), calcule la precision (absolue et relative) de
    l'economie annoncee, au niveau de confiance choisi, sur la duree de contrat
    ET la periode de reporting.

    Formule (identique au calcul Excel M&V) ::

        t             = student_t.ppf((1 + niveau_confiance)/2, ddof)
        prec_abs_mois = t * rmse                     # precision sur 1 mois
        gain_mensuel  = moyenne * gain_pct           # economie mensuelle attendue
        pour m mois : economie          = gain_mensuel * m
                      precision_absolue = prec_abs_mois * sqrt(m)   # propagation
                      precision_relative = precision_absolue / economie

    Ce calcul par defaut omet l'erreur d'estimation des coefficients du modele.

    ``erreur_coefficients=True`` (option) l'ajoute. Cornillon et Matzner-Lober,
    *Regression avec R*, Springer, 2011, eq. 1.7 p. 20 : la variance d'UNE
    prevision vaut sigma2.(1 + 1/n + (x - xm)2 / somme (xi - xm)2), soit
    sigma2.(1 + x'(X'X)^-1 x). Pour la SOMME de m mois ::

        precision_absolue = t * rmse * sqrt(m + s'(X'X)^-1 s)

    avec s la somme des m lignes predites, constante comprise. L'extension a
    une somme est un calcul propre a ce module, elle n'est pas lue dans
    l'ouvrage ; pour m = 1 elle redonne l'eq. 1.7.

    * ``X_reference`` : variables explicatives de la reference (n lignes),
      requises ;
    * ``X_contrat``, ``X_reporting`` : variables des mois predits, une ligne par
      mois. Absentes, chaque mois est pris aux conditions MOYENNES de la
      reference (variance minimale) et la cle ``conditions`` le dit ;
    * ``constante_estimee=False`` : modele a constante imposee.

    VALIDATION : test/Reference/test_vb15_18_28_38_corrections.py (eq. 1.7
    recalculee sur les donnees de Dodge p. 494). Aucun intervalle de prevision
    chiffre n'est publie dans l'ouvrage.

    Fonction PURE (aucun effet de bord), additive : n'altere pas le reste de la
    bibliotheque. Retourne un ``dict``.
    """
    if erreur_coefficients:
        if X_reference is None:
            raise ValueError("erreur_coefficients : X_reference (variables de "
                             "la periode de reference) est requis")

        def _lignes(X, nom):
            A = np.asarray(X, dtype=float)
            if A.ndim == 1:
                A = A.reshape(-1, 1)
            if A.ndim != 2 or not len(A) or not np.isfinite(A).all():
                raise ValueError("%s : tableau vide ou valeur manquante" % nom)
            if constante_estimee:
                A = np.column_stack([np.ones(len(A)), A])
            return A

        A_ref = _lignes(X_reference, "X_reference")
        if np.linalg.matrix_rank(A_ref) < A_ref.shape[1]:
            raise ValueError("X_reference : variables colineaires, l'erreur "
                             "sur les coefficients n'est pas definie")
        if len(A_ref) - A_ref.shape[1] != int(ddof):
            raise ValueError(
                "ddof = %s incoherent avec X_reference (%d lignes, %d "
                "coefficients estimes)" % (ddof, *A_ref.shape))
    elif not (X_reference is None and X_contrat is None
              and X_reporting is None):
        raise ValueError("X_reference, X_contrat et X_reporting ne servent "
                         "qu'avec erreur_coefficients=True")

    t_val = float(t.ppf((1 + niveau_confiance) / 2, ddof))
    prec_abs_mois = t_val * rmse
    gain_mensuel = moyenne * gain_pct

    def _row(m, X, nom):
        m = int(m)
        eco = gain_mensuel * m
        if erreur_coefficients:
            if X is None:
                somme = m * A_ref.mean(axis=0)
                conditions = "moyenne de la reference"
            else:
                A = _lignes(X, nom)
                if A.shape != (m, A_ref.shape[1]):
                    raise ValueError(
                        "%s : %d lignes et %d variables attendues"
                        % (nom, m, np.shape(X_reference)[1]
                           if np.ndim(X_reference) > 1 else 1))
                somme = A.sum(axis=0)
                conditions = nom
            # s'(X'X)^-1 s = |R^-T s|2, avec X = QR
            z = np.linalg.solve(np.linalg.qr(A_ref, mode='r').T, somme)
            pabs = prec_abs_mois * float(m + z @ z) ** 0.5
            return {
                "mois": m,
                "economie_kwh": eco,
                "precision_absolue_kwh": pabs,
                "precision_relative": (pabs / eco) if eco else None,
                "conditions": conditions,
            }
        pabs = prec_abs_mois * (m ** 0.5)
        return {
            "mois": m,
            "economie_kwh": eco,
            "precision_absolue_kwh": pabs,
            "precision_relative": (pabs / eco) if eco else None,
        }

    return {
        "niveau_confiance": niveau_confiance,
        "stat_t": t_val,
        "rmse": rmse,
        "ddof": int(ddof),
        "moyenne": moyenne,
        "gain_pct": gain_pct,
        "precision_absolue_mensuelle_kwh": prec_abs_mois,
        "contrat": _row(duree_contrat_mois, X_contrat, "X_contrat"),
        "reporting": _row(duree_reporting_mois, X_reporting, "X_reporting"),
    }


def cusum(reel, modele):
    """Somme cumulée des écarts entre consommation réelle et consommation du modèle.

    ``ecart = reel - modele`` et ``cusum`` = cumul des écarts, dans l'ordre des
    lignes (à classer par date avant l'appel). Une pente nulle dit que le site
    suit sa référence, une pente positive qu'il consomme plus, une pente
    négative qu'il consomme moins ; un changement de pente date l'événement.

    ``reel`` et ``modele`` : listes, tableaux ou séries de même longueur. Deux
    séries pandas doivent porter le même index. Retourne un ``DataFrame`` à
    quatre colonnes : ``reel``, ``modele``, ``ecart``, ``cusum``.

    SOURCE : Beggs, *Energy: Management, Supply and Conservation*,
    Butterworth-Heinemann, 2002, § 4.6, p. 67-68 (étapes iii à v).

    VALIDATION : test/Reference/test_vb151_droite_rentabilite_actions.py,
    Example 4.4 et Table 4.9, p. 68-70, gaz d'un immeuble de bureaux : modèle
    ajusté par ``regression_model`` sur 17 mois (7 744,7 + 427,16 x DJ publié),
    puis les 44 valeurs publiées à 1 kWh près, dont décembre 1990 0, février
    1991 +28 623, août 1991 +78 783 et mars 1993 -68 910 kWh. Avec les
    coefficients imprimés, arrondis, le dernier point s'écarte de 21 kWh.

    LIMITES : aucun seuil d'alarme (la source n'en donne pas) ; un modèle non
    conforme donne un CUSUM sans valeur de preuve.
    """
    if (isinstance(reel, pd.Series) and isinstance(modele, pd.Series)
            and not reel.index.equals(modele.index)):
        raise ValueError("cusum : les séries réelle et modèle n'ont pas le même index")
    try:
        y, m = (np.asarray(v, dtype=float) for v in (reel, modele))
    except (TypeError, ValueError):
        raise ValueError("cusum : valeur non numérique dans une série") from None
    if y.ndim != 1 or m.ndim != 1:
        raise ValueError("cusum : deux séries à une dimension sont attendues")
    if len(y) != len(m):
        raise ValueError("cusum : %d valeurs réelles pour %d valeurs du modèle"
                         % (len(y), len(m)))
    if not len(y):
        raise ValueError("cusum : série vide")
    if not (np.isfinite(y).all() and np.isfinite(m).all()):
        raise ValueError("cusum : valeur manquante ou infinie dans une série")
    index = next((v.index for v in (reel, modele) if isinstance(v, pd.Series)), None)
    ecart = y - m
    return pd.DataFrame({"reel": y, "modele": m, "ecart": ecart,
                         "cusum": np.cumsum(ecart)}, index=index)


def Mathematical_Models(y,X,start_baseline_period,end_baseline_period,start_reporting_period,end_reporting_period,print_report=False,seuil_z_scores=8,degree=1,site="****",imposed_intercept=None,niveau_confiance=0.8,conformite_sur_valeurs_arrondies=True,ddof_constante_imposee='n-p'):

    #remettre les données dans l'ordre
    y=pd.DataFrame(y).sort_index(axis=0, ascending=True, inplace=False, kind="quicksort")
    X=pd.DataFrame(X).sort_index(axis=0, ascending=True, inplace=False, kind="quicksort")
    y,y_out=drop_outliers(y,seuil_z_scores)
    #X,X_out=drop_outliers(X,3)
    X= X.drop(y_out.index, axis=0)

    ###################Ajouter etude des corrélations pol
    X=creation_plynome(X,degree=degree)


    #calculer de delta t
    # pandas 2.x n'autorise plus astype('timedelta64[h]') : convertir en heures
    dt = y.index.to_series().diff() / pd.Timedelta(hours=1)
    curent_delta_time=dt.median()
    print("curent_delta_time (heures)",curent_delta_time)


    # if end_reporting_period is None :
    #     end_reporting_period = df.tail(1).index.strftime("%Y/%m/%d")[0]
    #     print("the end of the reporting period is the current date",end_reporting_period)

    #le jeu de données de la periode de référence
    X_bl = X.loc[(X.index >= start_baseline_period) & (X.index <= end_baseline_period)]
    #print("X base line", X_bl.head)

    y_bl = y.loc[(y.index >= start_baseline_period) & (y.index <= end_baseline_period)]
    print("y base line", y_bl)

    # jeu de données de la periode de suivi
    X_report = X.loc[(X.index >= start_reporting_period) & (X.index <= end_reporting_period)]
    y_report = y.loc[(y.index >= start_reporting_period) & (y.index <= end_reporting_period)]

    
##########################################################################################################################""
    # # Modeling :
   

    model_bl,y_pred,df,conformite,table_incertitude=regression_model(X_bl,y_bl,"ANTE-POST",imposed_intercept=imposed_intercept,niveau_confiance=niveau_confiance,
        conformite_sur_valeurs_arrondies=conformite_sur_valeurs_arrondies,
        ddof_constante_imposee=ddof_constante_imposee)

    model_report,y_pred_report,df_report,conformite_report,table_incertitude_report=regression_model(X_report,y_report,"POST-ANTE",imposed_intercept=imposed_intercept,niveau_confiance=niveau_confiance,
        conformite_sur_valeurs_arrondies=conformite_sur_valeurs_arrondies,
        ddof_constante_imposee=ddof_constante_imposee)

    report_prediction=model_bl.predict(X_report)
    sum_report_prediction= sum(report_prediction)[0]
    bl_prediction=model_report.predict(X_bl)
    sum_bl_prediction= sum(bl_prediction)[0]

    report_prediction=pd.DataFrame(report_prediction,index=X_report.index)
    print("report_prediction",report_prediction)

    bl_prediction=pd.DataFrame(bl_prediction,index=X_bl.index)
    print("bl_prediction",bl_prediction)

    sum_bl=y_bl.sum().values[0]
    sum_report=y_report.sum().values[0]

    # Pourcentage d'economie : l'energie evitee rapportee a la consommation de
    # la situation SANS action, dans les conditions de la periode comparee.
    #   * FD X30-148:2016, par. 5.4.2 : ANTE-POST, E_evitee = anteÊpost - E_post
    #     (anteÊpost = consommation ante ajustee aux conditions post) ;
    #     par. 5.4.3 : POST-ANTE, E_evitee = postÊante - E_ante.
    #   * ISO 50006:2014 (F), par. 4.5.2 b) : variation relative
    #     = (R - B) / B x 100, « exprimee en pourcentage de la valeur de la
    #     PER » (performance energetique de reference, normalisee par. 4.5.3).
    # ANTE-POST : B = anteÊpost (prediction), R = E_post (mesure).
    # POST-ANTE : la situation sans action est la mesure E_ante (B) ; la
    #             prediction postÊante joue le role de R.
    # CORRIGE LE 28/09/2026 : la colonne ANTE-POST divisait par E_post
    # (mesure) ; une baisse exacte de 18 % y affichait ~22 %.
    savings_post=(sum_report_prediction-sum_report)/sum_report_prediction*100
    saving_ante=(-sum_bl_prediction+sum_bl)/sum_bl*100 #inversé pour avoir des éco positives

    df_savings=pd.DataFrame({"ANTE-POST":[sum_report,sum_report_prediction,savings_post],"POST-ANTE":[sum_bl,sum_bl_prediction,saving_ante]},index=["Relevé de consommation","Prédiction","pourcentage d'économie>0"]).round(2)
    
   
    if print_report==True:
        x=docx_report(y_bl,y_report,df,df_report,conformite,conformite_report,table_incertitude,table_incertitude_report,df_savings,report_prediction,bl_prediction,start_baseline_period,end_baseline_period,start_reporting_period,end_reporting_period,site=site)

    return  y_pred,df,conformite,table_incertitude,y_pred_report,df_report,conformite_report,table_incertitude_report,df_savings
   
  

