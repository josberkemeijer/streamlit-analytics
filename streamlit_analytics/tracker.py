import json
import re
import urllib.error
import urllib.request
from typing import Any

import streamlit as st


def _slug(value: str) -> str:
    """Zet een string om naar een veilige URL-slug met kleine letters en koppeltekens."""
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    return value.strip("-")


def _get_config(
    goatcounter_url: str | None = None,
    api_token: str | None = None,
) -> tuple[str | None, str | None]:
    """Haalt URL en optioneel API-token op uit argumenten of Streamlit Secrets."""
    secrets: dict[str, Any] = {}
    try:
        secrets = dict(st.secrets["goatcounter"])
    except (KeyError, FileNotFoundError):
        secrets = {}

    raw_url = goatcounter_url if goatcounter_url is not None else secrets.get("url")
    raw_token = api_token if api_token is not None else secrets.get("token")

    if not raw_url:
        return None, None

    url = str(raw_url).strip().rstrip("/")
    for suffix in ("/api/v0/count", "/count"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]

    if not url.startswith("https://"):
        return None, None

    token = str(raw_token).strip() if raw_token else None
    return url, token or None


def _render_client_fallback(
    base_url: str,
    path: str,
    title: str,
    debug: bool,
) -> None:
    """Fallback via count.js (met allow_frame voor Streamlit-iframes)."""
    endpoint = f"{base_url}/count"
    settings = json.dumps({"allow_frame": True, "path": path, "title": title})
    endpoint_json = json.dumps(endpoint)

    html = f"""
    <script
      data-goatcounter={endpoint_json}
      data-goatcounter-settings='{settings}'
      async
      src="https://gc.zgo.at/count.js">
    </script>
    """
    st.html(html)
    if debug:
        st.caption(f"GoatCounter fallback (count.js) geladen voor `{endpoint}` -> `{path}`")


def track(
    app_name: str,
    page_name: str = "home",
    goatcounter_url: str | None = None,
    *,
    api_token: str | None = None,
    debug: bool = False,
    force: bool = False,
    extra_meta: dict[str, Any] | None = None,
) -> bool:
    """
    Registreert een paginaweergave bij GoatCounter.
    Gebruikt server-side /api/v0/count als een token aanwezig is, anders count.js.
    """
    base_url, token = _get_config(goatcounter_url, api_token)
    if not base_url:
        if debug:
            st.warning("GoatCounter URL ontbreekt of is ongeldig; tracking overgeslagen.")
        return False

    app = _slug(app_name)
    page = _slug(page_name)
    if not app or not page:
        if debug:
            st.warning("App- of paginanaam is leeg; tracking overgeslagen.")
        return False

    path = f"/{app}/{page}"
    title = f"{app_name} - {page_name}"
    session_key = f"_goatcounter_last_{app}"

    if st.session_state.get(session_key) == path and not force:
        if debug:
            st.caption(f"GoatCounter: al geteld in deze sessie ({path}).")
        return True

    st.session_state[session_key] = path

    if not token:
        _render_client_fallback(base_url, path, title, debug)
        return True

    endpoint = f"{base_url}/api/v0/count"
    payload = {
        "no_sessions": True,
        "hits": [{"path": path, "title": title, "event": False}],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            ok = 200 <= resp.status < 300
            if debug:
                st.caption(f"GoatCounter OK — HTTP {resp.status} | path: `{path}`")
            return ok
    except urllib.error.HTTPError as exc:
        if debug:
            st.warning(f"GoatCounter HTTP {exc.code}; terugval op count.js.")
        _render_client_fallback(base_url, path, title, debug)
        return False
    except Exception as exc:
        if debug:
            st.warning(f"GoatCounter fout ({exc}); terugval op count.js.")
        _render_client_fallback(base_url, path, title, debug)
        return False
