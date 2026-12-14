import random as rd
import pandas as pd
import gspread as gs
import streamlit as sl
import plotly.express as px

sl.set_page_config(page_title="Sélecteur de Film 🎬", page_icon="🎬", layout="wide")

sl.markdown("""
<style>
    /* Fond principal Vert Forêt profond */
    .stApp {
        background-color: #0E1A17;
        color: #F3EFEA;
    }

    /* Cartes Bordeaux feutré avec liseré doré subtil */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #2B141A !important;
        border-radius: 14px !important;
        border: 1px solid rgba(212, 175, 55, 0.25) !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35) !important;
    }

    /* Boutons arrondis avec survol doré */
    .stButton > button {
        border-radius: 12px !important;
        font-weight: 500 !important;
        border: 1px solid rgba(212, 175, 55, 0.4) !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover {
        border-color: #D4AF37 !important;
        color: #D4AF37 !important;
        box-shadow: 0 0 12px rgba(212, 175, 55, 0.25) !important;
    }

    /* Onglets de navigation du haut */
    div[role="radiogroup"] > label {
        background-color: #2B141A !important;
        padding: 8px 18px !important;
        border-radius: 12px !important;
        border: 1px solid rgba(212, 175, 55, 0.2) !important;
        margin-right: 8px !important;
    }
</style>
""", unsafe_allow_html=True)

client = gs.service_account_from_dict(dict(sl.secrets["gcp_service_account"]))
feuille = client.open("liste de film").sheet1
import requests

@sl.cache_data(ttl=86400)
def infos_tmdb(titre_film):
    api_key = sl.secrets.get("tmdb_api_key", "")
    if not api_key:
        return None
    try:
        # 1. Recherche du film par titre
        url_search = "https://themoviedb.org"
        params = {"api_key": api_key, "query": titre_film, "language": "fr-FR"}
        res = requests.get(url_search, params=params, timeout=4).json()
        resultats = res.get("results", [])
        if not resultats:
            return None

        film_id = resultats[0]["id"]

        # 2. Récupération des détails complets (dont la durée exacte)
        url_details = f"https://themoviedb.org{film_id}"
        details = requests.get(url_details, params={"api_key": api_key, "language": "fr-FR"}, timeout=4).json()

        poster_path = details.get("poster_path")
        affiche = f"https://tmdb.org{poster_path}" if poster_path else None
        annee = details.get("release_date", "")[:4]
        note = round(details.get("vote_average", 0), 1)
        synopsis = details.get("overview", "Aucun synopsis disponible en français.")

        duree_min = details.get("runtime", 0)
        duree_txt = f"{duree_min // 60}h {duree_min % 60:02d}m" if duree_min > 0 else ""

        return {
            "affiche": affiche,
            "annee": annee,
            "note": note,
            "duree": duree_txt,
            "synopsis": synopsis
        }
    except Exception:
        return None

def afficher_fiche_cinema(titre_film, genre_csv, badge_titre=""):
    tmdb = infos_tmdb(titre_film)
    genre_affiche = genre_csv if genre_csv.strip() else "Genre non renseigné"

    if badge_titre:
        sl.markdown(f"<p style='color:#D4AF37; font-weight:bold; margin-bottom:4px;'>{badge_titre}</p>", unsafe_allow_html=True)

    if tmdb and tmdb["affiche"]:
        c_img, c_txt = sl.columns([1, 2.2])
        with c_img:
            sl.image(tmdb["affiche"], use_container_width=True)
        with c_txt:
            sl.markdown(f"### 🎬 {titre_film}")
            meta = [x for x in [tmdb["annee"], tmdb["duree"], f"⭐ {tmdb['note']}/10" if tmdb["note"] > 0 else ""] if x]
            sl.caption(f"🎭 {genre_affiche}  |  {' • '.join(meta)}")
            sl.write(tmdb["synopsis"])
    else:
        sl.markdown(f"### 🎬 {titre_film}")
        sl.caption(f"🎭 *{genre_affiche}*")

def charger_films():
    donnees = feuille.get_all_records()
    df = pd.DataFrame(donnees)
    if df.empty:
        return pd.DataFrame(columns=["films", "Angela", "Killian", "Genre"])
    df["films"] = df["films"].astype(str)
    df["Angela"] = df["Angela"].astype(str).str.strip().str.upper()
    df["Killian"] = df["Killian"].astype(str).str.strip().str.upper()
    df["Genre"] = df["Genre"].fillna("").astype(str)
    return df

def sauvegarder_films(df):
    feuille.clear()
    feuille.update([df.columns.values.tolist()] + df.values.tolist())
    sl.toast("✅ Liste mise à jour sur Google Drive !", icon="🎬")

df = charger_films()

if "film_choisi" not in sl.session_state:
    sl.session_state.film_choisi = ""
if "film_en_attente" not in sl.session_state:
    sl.session_state.film_en_attente = False
if "utilisateur" not in sl.session_state:
    sl.session_state.utilisateur = ""

sl.title("🎬 Sélecteur de Film — Killian & Angela")
vue = sl.radio(
    "Navigation",
    ["🎲 Soirée Ciné", "⚔️ Duel Ciné", "📋 Catalogue & Genres", "➕ Ajouter un film", "📊 Statistiques"],
    horizontal=True,
    label_visibility="collapsed"
)

sl.divider()
if vue == "🎲 Soirée Ciné":
    tous_genres = set()
    for g_str in df["Genre"]:
        for g in g_str.split(";"):
            g_clean = g.strip().capitalize()
            if g_clean:
                tous_genres.add(g_clean)
    liste_genres = ["Tous les genres"] + sorted(list(tous_genres))

    with sl.container(border=True):
        col_g, col_info = sl.columns([2, 3])
        with col_g:
            genre_filtre = sl.selectbox("🎭 Filtrer par genre (optionnel)", liste_genres)
        with col_info:
            sl.write("")
            sl.write("")
            sl.caption("💡 Choisissez qui regarde ce soir pour lancer la roulette :")

        df_dispo = df.copy()
        if genre_filtre != "Tous les genres":
            df_dispo = df_dispo[df_dispo["Genre"].str.contains(genre_filtre, case=False, na=False)]

        if not sl.session_state.film_en_attente:
            c1, c2, c3 = sl.columns(3)
            with c1:
                if sl.button("👦 Killian (seul)", use_container_width=True):
                    candidats = df_dispo[df_dispo["Killian"] == "O"]["films"].tolist()
                    if not candidats:
                        sl.warning("Aucun film non vu pour Killian dans ce genre !")
                    else:
                        sl.session_state.film_choisi = rd.choice(candidats)
                        sl.session_state.utilisateur = "Killian"
                        sl.session_state.film_en_attente = True
                        sl.rerun()

            with c2:
                if sl.button("❤️ Nous deux", type="primary", use_container_width=True):
                    candidats = df_dispo[(df_dispo["Killian"] == "O") & (df_dispo["Angela"] == "O")]["films"].tolist()
                    if not candidats:
                        sl.warning("Vous avez tout regardé ensemble dans ce genre !")
                    else:
                        sl.session_state.film_choisi = rd.choice(candidats)
                        sl.session_state.utilisateur = "Nous deux"
                        sl.session_state.film_en_attente = True
                        sl.rerun()

            with c3:
                if sl.button("👧 Angela (seule)", use_container_width=True):
                    candidats = df_dispo[df_dispo["Angela"] == "O"]["films"].tolist()
                    if not candidats:
                        sl.warning("Aucun film non vu pour Angela dans ce genre !")
                    else:
                        sl.session_state.film_choisi = rd.choice(candidats)
                        sl.session_state.utilisateur = "Angela"
                        sl.session_state.film_en_attente = True
                        sl.rerun()

        if sl.session_state.film_en_attente:
            film_actuel = sl.session_state.film_choisi
            infos_film = df[df["films"] == film_actuel].iloc[0]
            genre_affiche = infos_film["Genre"] if infos_film["Genre"].strip() else "Genre non renseigné"

                        sl.write("")
            afficher_fiche_cinema(film_actuel, infos_film["Genre"], badge_titre=f"Sélection pour {sl.session_state.utilisateur}")
            sl.write("")

            b1, b2, b3 = sl.columns([2, 2, 1])
            with b1:
                if sl.button("🔄 Autre tirage", use_container_width=True):
                    if sl.session_state.utilisateur == "Killian":
                        candidats = df_dispo[df_dispo["Killian"] == "O"]["films"].tolist()
                    elif sl.session_state.utilisateur == "Angela":
                        candidats = df_dispo[df_dispo["Angela"] == "O"]["films"].tolist()
                    else:
                        candidats = df_dispo[(df_dispo["Killian"] == "O") & (df_dispo["Angela"] == "O")]["films"].tolist()

                    autres = [f for f in candidats if f != film_actuel]
                    sl.session_state.film_choisi = rd.choice(autres if autres else candidats)
                    sl.rerun()

            with b2:
                if sl.button("✅ On le regarde ! (Marquer vu)", type="primary", use_container_width=True):
                    u = sl.session_state.utilisateur
                    if u == "Killian":
                        df.loc[df["films"] == film_actuel, "Killian"] = "X"
                    elif u == "Angela":
                        df.loc[df["films"] == film_actuel, "Angela"] = "X"
                    elif u == "Nous deux":
                        df.loc[df["films"] == film_actuel, "Killian"] = "X"
                        df.loc[df["films"] == film_actuel, "Angela"] = "X"

                    sauvegarder_films(df)
                    sl.session_state.film_en_attente = False
                    sl.session_state.film_choisi = ""
                    sl.session_state.utilisateur = ""
                    sl.rerun()

            with b3:
                if sl.button("❌ Annuler", use_container_width=True):
                    sl.session_state.film_en_attente = False
                    sl.session_state.film_choisi = ""
                    sl.session_state.utilisateur = ""
                    sl.rerun()

    sl.write("")
    m1, m2, m3, m4 = sl.columns(4)
    m1.metric("❤️ À voir ensemble", len(df[(df["Killian"] == "O") & (df["Angela"] == "O")]))
    m2.metric("👦 Reste à Killian", len(df[df["Killian"] == "O"]))
    m3.metric("👧 Reste à Angela", len(df[df["Angela"] == "O"]))
    m4.metric("🎬 Total catalogue", len(df))
# ==============================================================================
# VUE DUEL CINÉ : ÉLIMINATION FACE-À-FACE POUR TRANCHER À DEUX
# ==============================================================================
elif vue == "⚔️ Duel Ciné":
    sl.subheader("⚔️ Le Duel Ciné — Éliminez jusqu'au vainqueur")

    # Extraction des genres disponibles
    tous_genres = set()
    for g_str in df["Genre"]:
        for g in g_str.split(";"):
            g_clean = g.strip().capitalize()
            if g_clean:
                tous_genres.add(g_clean)
    liste_genres = ["Tous les genres"] + sorted(list(tous_genres))

    with sl.container(border=True):
        c_qui, c_genre, c_reset = sl.columns([2, 2, 1.2])
        with c_qui:
            qui_duel = sl.selectbox("Qui regarde ?", ["❤️ Nous deux", "👦 Killian", "👧 Angela"], key="duel_qui")
        with c_genre:
            genre_duel = sl.selectbox("Genre", liste_genres, key="duel_genre")
        with c_reset:
            sl.write("")
            sl.write("")
            if sl.button("🔄 Nouveau tournoi", use_container_width=True):
                for k in ["duel_pool", "duel_a", "duel_b", "duel_config"]:
                    if k in sl.session_state:
                        del sl.session_state[k]
                sl.rerun()

    # Réinitialise automatiquement le tournoi si vous changez de personne ou de genre
    config_actuelle = f"{qui_duel}_{genre_duel}"
    if sl.session_state.get("duel_config") != config_actuelle or "duel_pool" not in sl.session_state:
        df_d = df.copy()
        if genre_duel != "Tous les genres":
            df_d = df_d[df_d["Genre"].str.contains(genre_duel, case=False, na=False)]

        if qui_duel == "👦 Killian":
            pool = df_d[df_d["Killian"] == "O"]["films"].tolist()
        elif qui_duel == "👧 Angela":
            pool = df_d[df_d["Angela"] == "O"]["films"].tolist()
        else:
            pool = df_d[(df_d["Killian"] == "O") & (df_d["Angela"] == "O")]["films"].tolist()

        rd.shuffle(pool)
        sl.session_state.duel_config = config_actuelle
        sl.session_state.duel_pool = pool
        sl.session_state.duel_a = pool.pop() if pool else None
        sl.session_state.duel_b = pool.pop() if pool else None

    film_a = sl.session_state.duel_a
    film_b = sl.session_state.duel_b
    restants = len(sl.session_state.duel_pool)

    # Cas 1 : Aucun film disponible
    if not film_a and not film_b:
        sl.warning("Aucun film disponible avec ces critères !")

    # Cas 2 : Il ne reste plus qu'un seul film -> C'est le grand vainqueur !
    elif film_a and not film_b:
        infos_v = df[df["films"] == film_a].iloc[0]
        genre_v = infos_v["Genre"] if infos_v["Genre"].strip() else "Genre non renseigné"
              with sl.container(border=True):
          afficher_fiche_cinema(film_a, infos_v["Genre"], badge_titre="🏆 GRAND VAINQUEUR DU DUEL")


        if sl.button("✅ On le regarde ! (Marquer vu)", type="primary", use_container_width=True, key="win_btn"):
            if qui_duel == "👦 Killian":
                df.loc[df["films"] == film_a, "Killian"] = "X"
            elif qui_duel == "👧 Angela":
                df.loc[df["films"] == film_a, "Angela"] = "X"
            else:
                df.loc[df["films"] == film_a, "Killian"] = "X"
                df.loc[df["films"] == film_a, "Angela"] = "X"
            sauvegarder_films(df)
            for k in ["duel_pool", "duel_a", "duel_b", "duel_config"]:
                del sl.session_state[k]
            sl.rerun()

    # Cas 3 : Duel en cours entre Film A et Film B
    else:
        sl.caption(f"🔥 **{restants + 2} films** encore en lice dans ce tournoi")
        col_a, col_vs, col_b = sl.columns([5, 1, 5])

        # --- CARTE FILM A ---
        with col_a:
            with sl.container(border=True):
                              info_a = df[df["films"] == film_a].iloc[0]
              afficher_fiche_cinema(film_a, info_a["Genre"])
                sl.markdown(f"<p style='text-align:center; opacity:0.85;'>🎭 {g_a}</p>", unsafe_allow_html=True)
                sl.write("")
                if sl.button("❌ Éliminer ce film", key="elim_a", use_container_width=True):
                    sl.session_state.duel_a = sl.session_state.duel_pool.pop() if sl.session_state.duel_pool else None
                    # Si A est éliminé et qu'il n'y a plus de challenger, B devient le vainqueur
                    if not sl.session_state.duel_a:
                        sl.session_state.duel_a = sl.session_state.duel_b
                        sl.session_state.duel_b = None
                    sl.rerun()
                if sl.button("🍿 Choisir directement", key="pick_a", type="primary", use_container_width=True):
                    sl.session_state.duel_b = None
                    sl.session_state.duel_pool = []
                    sl.rerun()

        with col_vs:
            sl.markdown("<h2 style='text-align:center; padding-top: 60px; color: #D4AF37;'>VS</h2>", unsafe_allow_html=True)

        # --- CARTE FILM B ---
        with col_b:
            with sl.container(border=True):
              info_b = df[df["films"] == film_b].iloc[0]
              afficher_fiche_cinema(film_b, info_b["Genre"])
                sl.markdown(f"<p style='text-align:center; opacity:0.85;'>🎭 {g_b}</p>", unsafe_allow_html=True)
                sl.write("")
                if sl.button("❌ Éliminer ce film", key="elim_b", use_container_width=True):
                    sl.session_state.duel_b = sl.session_state.duel_pool.pop() if sl.session_state.duel_pool else None
                    sl.rerun()
                if sl.button("🍿 Choisir directement", key="pick_b", type="primary", use_container_width=True):
                    sl.session_state.duel_a = film_b
                    sl.session_state.duel_b = None
                    sl.session_state.duel_pool = []
                    sl.rerun()

elif vue == "📋 Catalogue & Genres":
    col_s, col_f = sl.columns([3, 1.5])
    with col_s:
        recherche = sl.text_input("🔍 Rechercher un film ou un genre", placeholder="Ex: Thriller, Nolan, Fight Club...")
    with col_f:
        filtre_cat = sl.selectbox("Filtrer", ["Tous", "À voir ensemble", "Déjà vus à deux", "Genre manquant"])

    df_cat = df.copy()
    if recherche:
        masque = (
            df_cat["films"].str.contains(recherche, case=False, na=False) |
            df_cat["Genre"].str.contains(recherche, case=False, na=False)
        )
        df_cat = df_cat[masque]

    if filtre_cat == "À voir ensemble":
        df_cat = df_cat[(df_cat["Killian"] == "O") & (df_cat["Angela"] == "O")]
    elif filtre_cat == "Déjà vus à deux":
        df_cat = df_cat[(df_cat["Killian"] == "X") & (df_cat["Angela"] == "X")]
    elif filtre_cat == "Genre manquant":
        df_cat = df_cat[df_cat["Genre"].str.strip() == ""]

    sl.caption(f"**{len(df_cat)} film(s) affiché(s)** — Cochez directement les cases ou complétez les genres :")

    for idx, row in df_cat.iterrows():
        with sl.container(border=True):
            c1, c2, c3, c4 = sl.columns([3, 3, 1.2, 1.2])
            with c1:
                sl.markdown(f"#### {row['films']}")
            with c2:
                nouveau_genre = sl.text_input("Genre", value=row["Genre"], key=f"g_{idx}", label_visibility="collapsed", placeholder="Ajouter genre (ex: Action ; SF)")
            with c3:
                k_vu = sl.checkbox("👦 Killian vu", value=(row["Killian"] == "X"), key=f"k_{idx}")
            with c4:
                a_vu = sl.checkbox("👧 Angela vu", value=(row["Angela"] == "X"), key=f"a_{idx}")

            nouv_k = "X" if k_vu else "O"
            nouv_a = "X" if a_vu else "O"

            if nouv_k != row["Killian"] or nouv_a != row["Angela"] or nouveau_genre != row["Genre"]:
                df.at[idx, "Killian"] = nouv_k
                df.at[idx, "Angela"] = nouv_a
                df.at[idx, "Genre"] = nouveau_genre
                sauvegarder_films(df)
                sl.rerun()
elif vue == "➕ Ajouter un film":
    with sl.container(border=True):
        sl.subheader("➕ Ajouter un film à la liste")
        with sl.form("form_ajout_film", clear_on_submit=True):
            nom_film = sl.text_input("Nom du film *")
            genres_choisis = sl.multiselect(
                "Genres",
                ["Action", "Aventure", "Comédie", "Crime", "Drame", "Enfant", "Fantasy", "Film à énigme", "Guerre", "Horreur", "Musical", "Noir", "Policier", "Romance", "SF", "Thriller", "Western"]
            )
            c1, c2 = sl.columns(2)
            with c1:
                killian_deja_vu = sl.checkbox("👦 Killian l'a déjà vu")
            with c2:
                angela_deja_vu = sl.checkbox("👧 Angela l'a déjà vu")

            if sl.form_submit_button("Ajouter le film", type="primary"):
                if nom_film.strip():
                    genre_str = " ; ".join(genres_choisis)
                    nouvelle_ligne = pd.DataFrame([{
                        "films": nom_film.strip(),
                        "Angela": "X" if angela_deja_vu else "O",
                        "Killian": "X" if killian_deja_vu else "O",
                        "Genre": genre_str
                    }])
                    df_maj = pd.concat([df, nouvelle_ligne], ignore_index=True)
                    sauvegarder_films(df_maj)
                    sl.success(f"« {nom_film} » a été ajouté à la liste !")
                else:
                    sl.error("Veuillez entrer le nom du film.")

elif vue == "📊 Statistiques":
    killian_vu = len(df[df["Killian"] == "X"])
    angela_vu = len(df[df["Angela"] == "X"])
    vus_ensemble = len(df[(df["Killian"] == "X") & (df["Angela"] == "X")])

    c1, c2, c3 = sl.columns(3)
    c1.metric("👦 Films vus par Killian", killian_vu)
    c2.metric("👧 Films vus par Angela", angela_vu)
    c3.metric("❤️ Vus par tous les deux", vus_ensemble)

    sl.divider()

    g1, g2 = sl.columns(2)
    with g1:
        graph = pd.DataFrame({
            "Personne": ["Killian", "Angela"],
            "Films vus": [killian_vu, angela_vu]
        })
        fig = px.bar(
            graph, x="Personne", y="Films vus", title="Comparatif des films vus",
            color="Personne", color_discrete_sequence=["#38BDF8", "#F472B6"]
        )
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="white")
        sl.plotly_chart(fig, use_container_width=True)

    with g2:
        compteur_genres = {}
        for g_str in df["Genre"]:
            for g in g_str.split(";"):
                g_clean = g.strip().capitalize()
                if g_clean:
                    compteur_genres[g_clean] = compteur_genres.get(g_clean, 0) + 1
        if compteur_genres:
            df_g = pd.DataFrame(list(compteur_genres.items()), columns=["Genre", "Nombre"]).sort_values(by="Nombre", ascending=False).head(8)
            fig2 = px.bar(df_g, x="Genre", y="Nombre", title="Top genres de votre liste", color_discrete_sequence=["#FF4B4B"])
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="white")
            sl.plotly_chart(fig2, use_container_width=True)

    sl.link_button("📄 Ouvrir le fichier Google Sheets d'origine", "https://google.com")

