import json
import re
from typing import Any
import streamlit as st


def _slug(value: str) -> str:
    """Zet een string om naar een veilige URL-slug met kleine letters en koppeltekens."""
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    return value.strip("-")


def _resolve_goatcounter_url(goatcounter_url: str | None) -> str:
    """Haalt de GoatCounter-URL op uit argument of Streamlit Secrets en valideert deze."""
    url = goatcounter_url
    if not url:
        try:
            url = st.secrets["goatcounter"]["url"]
        except (KeyError, FileNotFoundError) as exc:
            raise ValueError(
                "GoatCounter URL ontbreekt in Streamlit Secrets ([goatcounter] url)."
            ) from exc

    url = str(url).strip().rstrip("/")
    if not url.startswith("https://"):
        raise ValueError("GoatCounter URL moet HTTPS gebruiken.")

    return url


def _build_endpoint_url(base_or_endpoint_url: str) -> str:
    """Zorgt dat /count precies één keer aan het einde van de endpoint-URL staat."""
    if base_or_endpoint_url.endswith("/count"):
        return base_or_endpoint_url
    return f"{base_or_endpoint_url}/count"


def track(
    app_name: str,
    page_name: str = "home",
    goatcounter_url: str | None = None,
    *,
    debug: bool = False,
    force: bool = False,
    extra_meta: dict[str, Any] | None = None,
) -> None:
    """
    Registreert een paginaweergave bij GoatCounter via count.js.

    Parameters
    ----------
    app_name : str
        Naam van de app (wordt geslugd in het pad).
    page_name : str
        Naam van de pagina/weergave (standaard "home").
    goatcounter_url : str | None
        Optionele override voor st.secrets["goatcounter"]["url"].
    debug : bool
        Indien True, toont een compact debug-paneel met payload en client-side meldingen.
    force : bool
        Indien True, stuurt de hit ook als hetzelfde pad in deze sessie al is geregistreerd.
    extra_meta : dict[str, Any] | None
        Optionele extra metadata voor debug-weergave (wordt niet als PII verstuurd).
    """
    resolved_url = _resolve_goatcounter_url(goatcounter_url)
    endpoint_url = _build_endpoint_url(resolved_url)

    app = _slug(app_name)
    page = _slug(page_name)

    if not app or not page:
        raise ValueError("App- en paginanaam mogen niet leeg zijn.")

    path = f"/{app}/{page}"
    title = f"{app_name} - {page_name}"
    session_key = f"_goatcounter_last_{app}"

    already_tracked = st.session_state.get(session_key) == path
    if already_tracked and not force:
        if debug:
            st.caption(f"GoatCounter debug: overgeslagen (al geteld in sessie): `{path}`")
        return

    st.session_state[session_key] = path

    debug_box_id = f"gc-debug-{_slug(session_key)}"
    payload = json.dumps({
        "endpoint": endpoint_url,
        "path": path,
        "title": title,
        "debug": debug,
        "debugBoxId": debug_box_id,
    })

    debug_html = (
        f'<div id="{debug_box_id}" style="font-family:monospace;font-size:12px;'
        f'padding:6px 8px;border:1px solid #cbd5e1;border-radius:6px;margin:4px 0;">'
        f"GoatCounter init: wacht op count.js...</div>"
        if debug
        else ""
    )

    html = f"""
    {debug_html}
    <script>
    (() => {{
        const cfg = {payload};
        const box = cfg.debug ? document.getElementById(cfg.debugBoxId) : null;

        const setStatus = (msg, isError = false) => {{
            if (!box) return;
            box.textContent = msg;
            box.style.color = isError ? "#b91c1c" : "#0f172a";
            box.style.background = isError ? "#fef2f2" : "#f8fafc";
        }};

        window.goatcounter = window.goatcounter || {{}};
        window.goatcounter.no_onload = true;

        const existing = document.querySelector('script[data-gc-loader="true"]');
        if (existing) {{
            if (window.goatcounter && typeof window.goatcounter.count === "function") {{
                window.goatcounter.count({{
                    path: cfg.path,
                    title: cfg.title,
                    event: false,
                }});
                setStatus(`GoatCounter hit verstuurd (hergebruik script): ${{cfg.path}}`);
            }} else {{
                setStatus(`GoatCounter script aanwezig, wacht op count() voor ${{cfg.path}}`);
            }}
            return;
        }}

        const script = document.createElement("script");
        script.src = "https://gc.zgo.at/count.js";
        script.async = true;
        script.dataset.gcLoader = "true";
        script.dataset.goatcounter = cfg.endpoint;

        script.onload = () => {{
            if (window.goatcounter && typeof window.goatcounter.count === "function") {{
                window.goatcounter.count({{
                    path: cfg.path,
                    title: cfg.title,
                    event: false,
                }});
                setStatus(`GoatCounter hit verstuurd: ${{cfg.endpoint}} -> ${{cfg.path}}`);
            }} else {{
                setStatus("GoatCounter geladen, maar window.goatcounter.count ontbreekt.", true);
            }}
        }};

        script.onerror = (err) => {{
            console.warn("GoatCounter count.js kon niet geladen worden (mogelijk adblocker/netwerk):", err);
            setStatus(
                `GoatCounter geblokkeerd of onbereikbaar (${{cfg.endpoint}}). Controleer adblocker/DevTools.`,
                true
            );
        }};

        window.addEventListener("error", (ev) => {{
            if (ev && typeof ev.message === "string" && ev.message.toLowerCase().includes("goatcounter")) {{
                setStatus(`GoatCounter runtime error: ${{ev.message}}`, true);
            }}
        }});

        (document.head || document.documentElement).appendChild(script);
    }})();
    </script>
    """

    st.html(html)

    if debug:
        st.caption(
            f"Debug meta — endpoint: `{endpoint_url}` | path: `{path}` | "
            f"extra: `{extra_meta or {}}`"
        )
