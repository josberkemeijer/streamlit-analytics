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
) -> tuple[str, str]:
    """Haalt de basis-URL en het API-token op uit argumenten of Streamlit Secrets."""
    secrets = {}
    try:
        secrets = st.secrets["goatcounter"]
    except (KeyError, FileNotFoundError):
        secrets = {}

    url = goatcounter_url or secrets.get("url")
    token = api_token or secrets.get("token")

    if not url:
        raise ValueError("GoatCounter 'url' ontbreekt in Streamlit Secrets ([goatcounter]).")
    if not token:
        raise ValueError("GoatCounter 'token' ontbreekt in Streamlit Secrets ([goatcounter]).")

    url = str(url).strip().rstrip("/")
    # Zorg dat een eventuele '/count' of '/api/v0/count' achteraan wordt weggehaald
    for suffix in ("/api/v0/count", "/count"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]

    if not url.startswith("https://"):
        raise ValueError("GoatCounter URL moet HTTPS gebruiken.")

    return url, str(token).strip()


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
    Registreert server-side een paginaweergave bij GoatCounter via /api/v0/count.
    Retourneert True als de hit is geaccepteerd (HTTP 200/202), anders False.
    """
    base_url, token = _get_config(goatcounter_url, api_token)

    app = _slug(app_name)
    page = _slug(page_name)
    if not app or not page:
        raise ValueError("App- en paginanaam mogen niet leeg zijn.")

    path = f"/{app}/{page}"
    title = f"{app_name} - {page_name}"
    session_key = f"_goatcounter_last_{app}"

    if st.session_state.get(session_key) == path and not force:
        if debug:
            st.caption(f"GoatCounter: al geteld in deze sessie ({path}).")
        return True

    endpoint = f"{base_url}/api/v0/count"
    payload = {
        "no_sessions": True,
        "hits": [
            {
                "path": path,
                "title": title,
                "event": False,
            }
        ],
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
            status = resp.status
            ok = 200 <= status < 300
            if ok:
                st.session_state[session_key] = path
            if debug:
                st.caption(f"GoatCounter OK — HTTP {status} | path: `{path}`")
            return ok
    except urllib.error.HTTPError as exc:
        if debug:
            body = exc.read().decode("utf-8", errors="ignore")[:200]
            st.warning(f"GoatCounter HTTP {exc.code}: {body}")
        else:
            print(f"[goatcounter] HTTP {exc.code} voor {path}")
        return False
    except Exception as exc:
        if debug:
            st.warning(f"GoatCounter fout: {exc}")
        else:
            print(f"[goatcounter] Fout voor {path}: {exc}")
        return False
