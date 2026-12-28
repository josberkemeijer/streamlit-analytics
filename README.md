# streamlit-analytics
bezoekersteller

Centrale GoatCounter-integratie voor Streamlit-applicaties.

## Installatie

Voeg aan requirements.txt toe:

git+https://github.com/USERNAME/streamlit-analytics.git

## Configuratie

Voeg in Streamlit Community Cloud bij
App settings -> Secrets toe:

[goatcounter]
url = "https://MIJNNAAM.goatcounter.com/count"

## Gebruik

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
