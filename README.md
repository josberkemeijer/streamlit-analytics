# streamlit-analytics
bezoekersteller

Centrale GoatCounter-integratie voor Streamlit-applicaties.

## Installatie

Voeg aan requirements.txt toe:

git+https://github.com/josberkemeijer/streamlit-analytics

## Configuratie

Voeg in Streamlit Community Cloud bij
App settings -> Secrets toe:

[goatcounter]
url = "https://berkeys.goatcounter.com/count"

## Gebruik (voorbeeld)

In app.py:

from streamlit_analytics import track

track(
    app_name="marktaandeel-zv-2027",
    page_name="home"
)

## Meerdere pagina's

Gebruik per pagina een eigen page_name.

track(
    app_name="marktaandeel-zv-2027",
    page_name="analyse"
)

## generieke MYCODE

<script data-goatcounter="https://berkeys.goatcounter.com/count"
        async src="//gc.zgo.at/count.js"></script>

## Voorbeeld

7. Aansluiten op uw bestaande applicatie
Voor uw applicatie:
Marktaandeel ZV 2027Voeg bovenaan uw app.py toe:
from streamlit_analytics import track

track(
    app_name="marktaandeel-zv-2027",
    page_name="home"
)


Voor een tweede pagina, bijvoorbeeld pages/2_Analyse.py:
from streamlit_analytics import track

track(
    app_name="marktaandeel-zv-2027",
    page_name="analyse"
)


8. Installeer de centrale package in iedere app
Voeg aan de requirements.txt van iedere applicatie toe:
git+https://github.com/berkeys/streamlit-analytics.git
