import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Olist : tableau de bord e-commerce", page_icon="🛒", layout="wide")


@st.cache_data
def charger_donnees():
    # Tables préparées par le notebook analyse_olist.ipynb
    commandes = pd.read_parquet("data/orders.parquet")
    articles = pd.read_parquet("data/items.parquet")
    return commandes, articles


def nps(notes):
    """NPS adapté à la note sur 5 : % de 5 étoiles - % de 1 à 3 étoiles."""
    notes = notes.dropna()
    if notes.empty:
        return float("nan")
    return ((notes == 5).mean() - (notes <= 3).mean()) * 100


def nombre(x):
    return f"{x:,.0f}".replace(",", " ")


commandes, articles = charger_donnees()

# ---------------------------------------------------------------- Filtres
st.sidebar.header("Filtres")
mois = sorted(commandes["month"].unique())
debut, fin = st.sidebar.select_slider(
    "Période", options=mois, value=(mois[0], mois[-1]), format_func=lambda m: pd.Timestamp(m).strftime("%m/%Y"))
etats = st.sidebar.multiselect("États du client (vide = tous)", sorted(commandes["customer_state"].unique()))

filtre = commandes["month"].between(debut, fin)
if etats:
    filtre &= commandes["customer_state"].isin(etats)
cmd = commandes[filtre]
art = articles[articles["order_id"].isin(cmd["order_id"])]

st.title("Olist : tableau de bord e-commerce")
st.caption("Commandes livrées sur la marketplace brésilienne Olist, janvier 2017 à août 2018. "
           "Montants en réais brésiliens (R$), hors frais de livraison.")

if cmd.empty:
    st.warning("Aucune commande pour ces filtres.")
    st.stop()

# ---------------------------------------------------------------- Indicateurs clés
k = st.columns(3) + st.columns(3)
k[0].metric("Chiffre d'affaires", f"{nombre(cmd['revenue'].sum())} R$")
k[1].metric("Commandes", nombre(len(cmd)))
k[2].metric("Panier moyen", f"{cmd['revenue'].mean():.0f} R$")
k[3].metric("Note moyenne", f"{cmd['review_score'].mean():.2f} / 5".replace(".", ","))
k[4].metric("NPS", f"{nps(cmd['review_score']):+.0f}")
k[5].metric("Livraisons en retard", f"{cmd['is_late'].mean() * 100:.1f} %".replace(".", ","))

mensuel = cmd.groupby("month").agg(
    ca=("revenue", "sum"), commandes=("order_id", "count"), panier=("revenue", "mean"),
    retard=("is_late", "mean"), nps=("review_score", nps)).reset_index()

ventes, categories, satisfaction, regions, paiement = st.tabs(
    ["Ventes", "Catégories", "Satisfaction", "Livraison et régions", "Paiement"])

# ---------------------------------------------------------------- Ventes
with ventes:
    fig = px.line(mensuel, x="month", y="ca", markers=True, title="Chiffre d'affaires mensuel",
                  labels={"month": "", "ca": "CA (R$)"})
    st.plotly_chart(fig, width="stretch")

    g, d = st.columns(2)
    g.plotly_chart(px.bar(mensuel, x="month", y="commandes", title="Commandes par mois",
                          labels={"month": "", "commandes": "commandes"}), width="stretch")
    d.plotly_chart(px.line(mensuel, x="month", y="panier", markers=True, title="Panier moyen par mois",
                           labels={"month": "", "panier": "R$"}), width="stretch")

    st.info("**À retenir (période complète)** : le CA est multiplié par 2,4 entre janvier-août 2017 et "
            "janvier-août 2018. Pic en novembre 2017 (Black Friday). Le panier moyen reste stable (124 à 149 R$ selon "
            "les mois) : la croissance vient du nombre de commandes.")

# ---------------------------------------------------------------- Catégories
with categories:
    critere = st.radio("Classer par", ["Chiffre d'affaires", "Nombre d'articles vendus"], horizontal=True)
    colonne = "ca" if critere == "Chiffre d'affaires" else "articles"

    par_cat = (art.merge(cmd[["order_id", "review_score"]], on="order_id")
               .groupby("category").agg(ca=("price", "sum"), articles=("price", "size"),
                                        note=("review_score", "mean")))
    top = par_cat.nlargest(10, colonne).sort_values(colonne).reset_index()
    fig = px.bar(top, x=colonne, y="category", orientation="h", color="note", range_color=(3.5, 4.5),
                 color_continuous_scale="RdYlGn", title=f"Top 10 des catégories ({critere.lower()})",
                 labels={"category": "", "ca": "CA (R$)", "articles": "articles vendus", "note": "note moyenne"})
    st.plotly_chart(fig, width="stretch")

    st.info("**À retenir** : aucune catégorie ne domine (santé-beauté en tête avec environ 9 % du CA). "
            "La couleur montre la note moyenne : certaines grosses catégories, comme le linge de maison ou "
            "les meubles, sont moins bien notées.")

# ---------------------------------------------------------------- Satisfaction
with satisfaction:
    g, d = st.columns(2)
    notes = cmd["review_score"].round().value_counts().sort_index().reset_index()
    g.plotly_chart(px.bar(notes, x="review_score", y="count", title="Répartition des notes",
                          labels={"review_score": "note /5", "count": "commandes"}), width="stretch")

    a_temps = cmd.groupby("is_late").agg(note=("review_score", "mean"), nps=("review_score", nps)).reset_index()
    a_temps["livraison"] = a_temps["is_late"].map({False: "à temps", True: "en retard"})
    d.plotly_chart(px.bar(a_temps, x="livraison", y="nps", color="livraison", text_auto=".0f",
                          color_discrete_map={"à temps": "seagreen", "en retard": "firebrick"},
                          title="NPS selon le respect de la date de livraison",
                          labels={"livraison": "", "nps": "NPS"}).update_layout(showlegend=False),
                   width="stretch")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=mensuel["month"], y=mensuel["retard"] * 100, name="% livraisons en retard",
                         marker_color="lightgray"))
    fig.add_trace(go.Scatter(x=mensuel["month"], y=mensuel["nps"], name="NPS", mode="lines+markers",
                             line_color="firebrick"), secondary_y=True)
    fig.update_layout(title="Quand les retards augmentent, le NPS chute")
    fig.update_yaxes(title_text="% en retard", secondary_y=False)
    fig.update_yaxes(title_text="NPS", secondary_y=True, tickformat=".0f")
    st.plotly_chart(fig, width="stretch")

    st.info("**À retenir** : une commande livrée à temps obtient un NPS de +45, une commande en retard −57. "
            "Les chutes du NPS (novembre 2017, février-mars 2018) correspondent aux pics de retards. "
            "La satisfaction dépend d'abord du respect de la date de livraison.")
    st.caption("NPS adapté : Olist ne pose pas la question NPS sur 10. 5 étoiles = promoteur, 4 = neutre, "
               "1 à 3 = détracteur. NPS = % promoteurs − % détracteurs.")

# ---------------------------------------------------------------- Livraison et régions
with regions:
    par_etat = cmd.groupby("customer_state").agg(
        commandes=("order_id", "count"), ca=("revenue", "sum"), delai=("delivery_days", "mean"),
        retard=("is_late", "mean"), note=("review_score", "mean")).reset_index()

    g, d = st.columns(2)
    g.plotly_chart(px.bar(par_etat.nlargest(10, "ca").sort_values("ca"), x="ca", y="customer_state",
                          orientation="h", title="CA par état (top 10)",
                          labels={"customer_state": "", "ca": "CA (R$)"}), width="stretch")
    d.plotly_chart(px.bar(par_etat.sort_values("delai"), x="customer_state", y="delai", color="note",
                          color_continuous_scale="RdYlGn", title="Délai de livraison moyen par état",
                          labels={"customer_state": "", "delai": "jours", "note": "note moyenne"}),
                   width="stretch")

    st.dataframe(
        par_etat.sort_values("ca", ascending=False).assign(retard=par_etat["retard"] * 100),
        hide_index=True,
        column_config={
            "customer_state": "État", "commandes": "Commandes",
            "ca": st.column_config.NumberColumn("CA (R$)", format="%.0f"),
            "delai": st.column_config.NumberColumn("Délai moyen (j)", format="%.1f"),
            "retard": st.column_config.NumberColumn("% en retard", format="%.1f"),
            "note": st.column_config.NumberColumn("Note moyenne", format="%.2f"),
        })

    st.info("**À retenir** : São Paulo (SP) fait 38 % du CA et est livré en moins de 9 jours. "
            "Les états du nord (RR, AP, AM) attendent 26 à 30 jours en moyenne, trois fois plus.")

# ---------------------------------------------------------------- Paiement
with paiement:
    g, d = st.columns(2)
    types = cmd["payment_type"].value_counts().reset_index()
    g.plotly_chart(px.pie(types, names="payment_type", values="count", hole=0.5,
                          title="Moyen de paiement principal"), width="stretch")

    carte = cmd[(cmd["payment_type"] == "credit_card") & cmd["payment_installments"].between(1, 10)]
    par_mensualites = carte.groupby("payment_installments").agg(panier=("revenue", "mean")).reset_index()
    d.plotly_chart(px.bar(par_mensualites, x="payment_installments", y="panier",
                          title="Panier moyen selon le nombre de mensualités (carte)",
                          labels={"payment_installments": "mensualités", "panier": "panier moyen (R$)"}),
                   width="stretch")

    st.info("**À retenir** : 75 % des commandes sont payées par carte, 20 % par boleto. Le paiement en plusieurs "
            "fois est courant et va avec des paniers plus élevés (83 R$ en 1 fois, 183 R$ en 6 fois).")

with st.expander("Méthodologie et sources"):
    st.markdown("""
- **Source** : [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle).
- **Périmètre** : commandes livrées, passées entre janvier 2017 et août 2018 (les mois avant et après sont presque vides).
- **Chiffre d'affaires** : somme du prix des articles, hors frais de livraison.
- **Retard** : livraison après la date promise au client.
- **Préparation des données** : voir le notebook `analyse_olist.ipynb`.
""")
