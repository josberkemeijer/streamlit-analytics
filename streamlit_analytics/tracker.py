
import re
import json
import streamlit as st


def _slug(value):
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    return value.strip("-")


def track(app_name, page_name="home", goatcounter_url=None):
    """
    Registreert een paginaweergave bij GoatCounter.

    app_name: unieke naam van de applicatie
    page_name: unieke naam van de pagina
    goatcounter_url: GoatCounter count endpoint
    """

    if not goatcounter_url:
        try:
            goatcounter_url = st.secrets["goatcounter"]["url"]
        except (KeyError, FileNotFoundError):
            raise ValueError(
                "GoatCounter URL ontbreekt in Streamlit Secrets."
            )

    if not goatcounter_url.startswith("https://"):
        raise ValueError("GoatCounter URL moet HTTPS gebruiken.")

    app = _slug(app_name)
    page = _slug(page_name)

    if not app or not page:
        raise ValueError("App- en paginanaam mogen niet leeg zijn.")

    path = f"/{app}/{page}"
    title = f"{app_name} - {page_name}"

    # Voorkom opnieuw tellen bij Streamlit-reruns
    session_key = f"_goatcounter_last_{app}"

    if st.session_state.get(session_key) == path:
        return

    st.session_state[session_key] = path

    config = json.dumps({
        "url": goatcounter_url,
        "path": path,
        "title": title
    })

    st.html(f"""
    <script>
    (() => {{
        const config = {config};

        function sendCount() {{
            if (window.goatcounter &&
                typeof window.goatcounter.count === "function") {{
                window.goatcounter.count({{
                    path: config.path,
                    title: config.title
                }});
            }}
        }}

        let script = document.querySelector(
            'script[data-central-goatcounter]'
        );

        if (window.goatcounter) {{
            sendCount();
        }} else if (script) {{
            script.addEventListener("load", sendCount, {{once: true}});
        }} else {{
            script = document.createElement("script");
            script.src = "https://gc.zgo.at/count.js";
            script.async = true;
            script.dataset.goatcounter = config.url;
            script.dataset.goatcounterNoOnload = "true";
            script.dataset.centralGoatcounter = "true";
            script.addEventListener("load", sendCount, {{once: true}});
            document.head.appendChild(script);
        }}
    }})();
    </script>
    """)
