# Olist : tableau de bord e-commerce

Projet final du cours **Gouvernance et modélisation de la donnée, IA** : un tableau de bord Streamlit qui répond à des questions business sur les données de la marketplace brésilienne Olist.

**Application en ligne :** https://issa9595-olist-streamlit-app-v1xp6t.streamlit.app

## Questions business et réponses

| Question | Réponse |
|---|---|
| Comment évolue le chiffre d'affaires ? | × 2,4 entre janv.-août 2017 et janv.-août 2018, pic au Black Friday (novembre 2017) |
| Quelles catégories rapportent le plus ? | CA bien réparti : santé-beauté (9,3 %), montres-cadeaux, linge de maison, sport, informatique |
| Les clients sont-ils satisfaits ? | Plutôt oui : 4,16 / 5 et NPS de +38, mais avec de fortes baisses à certains mois |
| Qu'est-ce qui dégrade la satisfaction ? | Les retards de livraison : NPS +45 à l'heure contre −57 en retard |
| Où sont les clients, sont-ils bien livrés ? | 38 % du CA à São Paulo (livré en 9 jours), 26 à 30 jours dans le nord |
| Comment paient-ils ? | Carte bancaire à 75 %, souvent en plusieurs fois |

## Données

- Source : [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), 9 tables CSV.
- Périmètre : **96 211 commandes livrées**, passées entre janvier 2017 et août 2018 (les mois avant et après sont presque vides).
- Le notebook `analyse_olist.ipynb` décrit le modèle de données, contrôle la qualité, prépare les données et répond aux questions.
- Le tableau de bord lit deux tables préparées par le notebook :
  - `data/orders.parquet` : une ligne par commande (CA, note, délai, retard, paiement, état du client) ;
  - `data/items.parquet` : une ligne par article (catégorie, prix).

## Structure

```
app.py                  tableau de bord Streamlit
analyse_olist.ipynb     préparation des données et analyse documentée
data/orders.parquet     table des commandes (générée par le notebook)
data/items.parquet      table des articles (générée par le notebook)
data/raw/               CSV bruts Kaggle (non versionnés)
requirements.txt        librairies pour Streamlit Cloud
```

## Lancer en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

Pour relancer le notebook : télécharger les CSV Kaggle dans `data/raw/`, installer `matplotlib` et `jupyter`, puis exécuter `analyse_olist.ipynb`.

## Déploiement sur Streamlit Cloud

1. Se connecter sur [share.streamlit.io](https://share.streamlit.io) avec son compte GitHub.
2. **Create app** → choisir ce dépôt, la branche `main` et le fichier `app.py`.
3. Dans **Advanced settings**, choisir **Python 3.11**.
4. **Deploy**.

## Choix et limites

- **Chiffre d'affaires** = prix des articles, hors frais de livraison, en réais (R$).
- **NPS adapté** : Olist ne pose pas la question NPS sur 10. On utilise la note sur 5 : 5 = promoteur, 4 = neutre, 1 à 3 = détracteur.
- **Retard** = livraison après la date promise au client.
- Une commande avec plusieurs avis reçoit la moyenne des notes, et son moyen de paiement principal est celui du plus gros montant.
- 610 produits sans catégorie sont classés `unknown`, et 2 catégories sans traduction ont été traduites à la main.
