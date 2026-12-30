# Stock Market Analysis and Prediction 

**[Voir le site du projet](https://dounet17.github.io/Projet-recherche-Stock-Market/)** : vue d’ensemble interactive des hypothèses testées et de leurs résultats.

##  Project Overview
"Understanding" the behavior of stock markets is essential for successful investment strategies. In a globally connected world, human socio-economic events and news drastically influence the market. 

This research project aims to systematically assess and compare various investment strategies based on a virtual budget of **10,000€**. By analyzing the **Dow Jones Industrial Average (2018-2024)**, we evaluate how different algorithms interpret market signals, filter noise, and react to human irrationality.

## Comparaison avec l’achat-conservation · 21 décembre 2026

[**Vue d’ensemble interactive du projet**](web/index.html) · [Carte des étapes](web/index.html#methode/map) · [Validation et biais](web/index.html#methode/biais)

Ouvrir `web/index.html` dans un navigateur. Ce fichier unique fonctionne hors ligne et peut se transmettre tel quel. Il réunit les 53 fiches, les résultats comparés au S&P 500 et les critères de validation. Les montants de cette comparaison sont en dollars américains. [Guide et reconstruction](web/README.md).

[Bilan imprimable en deux pages](reports/lab_2026-11/controle_2026-12-21/BILAN.pdf) · [Catalogue des 53 études](web/catalogue.html) · [Contrôles des résultats](reports/lab_2026-11/controle_2026-12-21/RESULTATS.md) · [Lecture de la base SQLite](reports/lab_2026-11/INTERFACE_HYPOTHESES.md) · [Guide hors ligne](web/README.md)

Sur 2018–2024, H51 décalée termine à 46 408,91 $ pour 10 000 $ investis. Ce solde représente un bénéfice simulé de 36 408,91 $. Le retard était prévu comme contrôle de sensibilité. Sa mise en avant suit la lecture des résultats. [Vérifier la chronologie, les ordres et les contributions de H51](web/catalogue.html#H51/h51-delay/verifications). H53 réussit historiquement sur 1972–1996. [Le prolongement H55](web/catalogue.html#H55/h55-base/1997-01/2024-12/verifications) reste non concluant à partir de 1997. Aucune étude n’a confirmé de façon indépendante un avantage sur le S&P 500.

[Toutes les hypothèses sur un même graphe](web/toutes_hypotheses.html) · [Rotation H03 et 60 000 tirages de sept titres](reports/lab_2026-11/rotation_univers/RESULTATS.md)

La sélection par performance, rentabilité et prix devance les marchés locaux dans deux études historiques sur 34 pays. Le S&P 500 et les fonds réellement négociables changent la conclusion. [Synthèse PDF](reports/lab_2026-11/SYNTHESE_PASSIVE.pdf) · [Détail des 14 études](reports/lab_2026-11/COMPARAISON_PASSIVE.md) · [Comparateur hors ligne à ouvrir dans un navigateur](web/comparaison_passive.html) · [Résultats en euros](reports/lab_2026-11/change_eur/RESULTATS.md)

##  Primary Objectives
1. **Data Collection:** Build a temporal financial dataset merging quantitative price data and qualitative news sentiment.
2. **Implementation:** Develop diverse trading strategies ranging from simple heuristics to adaptive AI models.
3. **Assessment:** Backtest these implementations within a realistic 10,000€ virtual portfolio environment.
4. **Analysis:** Explain the results, highlighting the pros, cons, and behavioral characteristics of each approach.

##  Investigated Strategies
Our backtesting engine evaluates the following approaches:
- **Baseline:** Buy and Hold strategy.
- **Heuristics (Technical Analysis):** Moving Averages, Bollinger Bands.
- **Fundamentals:** EPS (Earnings per share) and P/E ratios integration.
- **Machine Learning:** Predictive modeling using historical price action.
- **NLP Sentiment Analysis:** Evaluating financial news impact using transformer models (e.g., FinBERT).
- **Hybrid Approaches:** Combining technical indicators with sentiment scores.

##  Data Pipeline
- **Quantitative Data (Prices):** OHLCV daily data retrieved via `yfinance`.
- **Qualitative Data (News):** Financial news headlines datasets (from Kaggle/Hugging Face).

##  Tech Stack & Setup
This project is built with **Python** and is optimized for development on **Ubuntu via WSL 2** and **Visual Studio Code**.

**Core Libraries:**
- `yfinance` (Market data)
- `pandas` & `numpy` (Data manipulation)
- `scikit-learn` (Machine Learning models)
- `transformers` & `torch` (NLP Sentiment Analysis)

**Hardware Acceleration:**
Running the NLP sentiment analysis models (like FinBERT) over thousands of rows is computationally expensive on a standard CPU. It is highly recommended to run this environment on a machine equipped with a CUDA-enabled GPU (e.g., NVIDIA RTX series) to drastically reduce inference time.

### Installation
```bash
# Clone the repository
git clone [https://github.com/Dounet17/Projet-recherche-Stock-Market.git](https://github.com/Dounet17/Projet-recherche-Stock-Market.git)

# Navigate to the directory
cd Projet-recherche-Stock-Market

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt