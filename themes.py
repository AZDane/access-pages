"""Shared, allowlisted appearance for admin and guest HTML shells."""

import os


THEMES = {
    "midnight": "#08152e",
    "aurora": "#081f24",
    "ember": "#261713",
    "amethyst": "#1c1530",
    "daylight": "#f1f5fa",
}
DEFAULT_THEME = "midnight"


def render_guest_provider(html: str, mode: str) -> str:
    """Render fixed provider text for the configured guest transport."""
    if mode == "local":
        provider = '<div class="powered-by">Local-only guest access</div>'
    else:
        provider = (
            '<div class="powered-by"><span>Powered by</span>'
            '<a href="https://layerv.ai" target="_blank" rel="noopener noreferrer">'
            '<img src="/static/layerv-wordmark.png" alt="LayerV"></a></div>'
        )
    return html.replace('<!-- guest-provider -->', provider, 1)


def render_theme(html: str) -> str:
    # Never interpolate an arbitrary environment value into HTML.
    theme = os.getenv("ACCESS_PAGES_THEME", DEFAULT_THEME)
    if theme not in THEMES:
        theme = DEFAULT_THEME
    return html.replace(
        '<html lang="en"',
        f'<html lang="en" data-theme="{theme}"',
        1,
    ).replace(
        '<meta name="theme-color" content="#08152e">',
        f'<meta name="theme-color" content="{THEMES[theme]}">',
        1,
    )
