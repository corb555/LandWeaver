"""Render a LandWeaver JSON render report as standalone HTML.

The server owns execution order and dependency relationships. This presenter
formats only the supplied JSON and never consults rendering configuration,
source registries, or runtime config. Optional help comes from the existing
GeoFramework documentation provider.
"""
from __future__ import annotations

from html import escape
from geo_framework.stylesheet import STYLE_COLORS
import json
from typing import Any, Mapping

REPORT_TYPE = "landweaver_render"
SCHEMA_VERSION = 1
MISSING = "missing"
MAX_DIAGRAM_NODES = 200


def _text(value: Any) -> str:
    """Escape an arbitrary source value for HTML text or attribute content."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "true" if value else "false"
    return escape(str(value), quote=True)


def _name(ref: Any) -> str:
    """Display a resource ID without its namespace when possible."""
    if not isinstance(ref, str):
        return MISSING
    return ref.split(":", 1)[-1]


def _json(value: Any) -> str:
    """Represent configuration values as escaped JSON, without interpretation."""
    return escape(json.dumps(value, indent=2, ensure_ascii=False, default=str), quote=False)


def _code(value: Any) -> str:
    """Render metadata as compact inline code."""
    return f'<code>{_text(value)}</code>'


DOCUMENTATION_CATALOG = "LandWeaverServer"


def _help_text(provider: Any, key: Any) -> str | None:
    """Look up one authoritative help key without guessing replacements.

    Args:
        provider: Existing GeoFramework documentation provider, or ``None``.
        key: Exact, fully qualified key supplied by the server report.

    Returns:
        Catalog text, or ``None`` when unavailable.
    """
    if provider is None or not isinstance(key, str) or not key.strip():
        return None
    from geo_framework.documentation_provider import HelpRef
    value = provider.get_help_text(HelpRef(DOCUMENTATION_CATALOG, key))
    return value if isinstance(value, str) and value.strip() else None


def _help_html(provider: Any, key: Any, *, heading: str = "Documentation") -> str:
    """Format a catalog entry as safe HTML using GeoFramework's RST formatter."""
    value = _help_text(provider, key)
    if value is None:
        return ""
    from geo_framework.yaml_util.help_formatting import rst_to_html
    return f'<div class="catalog-help"><h4>{_text(heading)}</h4>{rst_to_html(value)}</div>'


def _parameter_help(provider: Any, help_keys: Any) -> str:
    """Show only actual catalog descriptions for configured parameters."""
    if not isinstance(help_keys, Mapping) or provider is None:
        return ""
    rows = []
    for name, key in help_keys.items():
        value = _help_text(provider, key)
        if value is None:
            continue
        from geo_framework.yaml_util.help_formatting import rst_to_html
        rows.append(f'<tr><td>{_code(name)}</td><td>{rst_to_html(value)}</td></tr>')
    if not rows:
        return ""
    return ('<details class="parameter-help"><summary>Parameter documentation</summary>'
            '<table><thead><tr><th>Parameter</th><th>Description</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></details>')


def _parameter_block(parameters: Any, *, open_by_default: bool = False) -> str:
    """Show exact configured/normalized parameters without inferring defaults."""
    if not parameters:
        return '<span class="muted">None</span>'
    expanded = " open" if open_by_default else ""
    return (f'<details class="params"{expanded}><summary>Parameters</summary>'
            f'<pre class="json">{_json(parameters)}</pre></details>')


def _links(refs: Any) -> str:
    """Show references with their server-authored roles."""
    if not refs:
        return '<span class="muted">—</span>'
    parts = []
    for ref in refs:
        if not isinstance(ref, Mapping):
            parts.append(_code(ref))
            continue
        parts.append(f'<span class="ref">{_code(ref.get("id", MISSING))}'
                     f'<small>{_text(ref.get("role", ""))}</small></span>')
    return " ".join(parts)


def _ids(record: Mapping[str, Any], *fields: str) -> str:
    """List explicit reference IDs from a supporting-resource record."""
    values = []
    for field in fields:
        value = record.get(field)
        if isinstance(value, list):
            values.extend(value)
        elif value is not None:
            values.append(value)
    return ", ".join(_code(item) for item in dict.fromkeys(map(str, values))) or '<span class="muted">—</span>'


def _mermaid(graph: Mapping[str, Any], *, overview: bool) -> str:
    """Render the server dataflow, hiding intermediate states in the compact view.

    The compact view contracts only server-defined step -> buffer/surface ->
    step relationships. The full view preserves every original graph node and
    edge. Neither view reconstructs the execution order or invents operations.

    Args:
        graph: Server-provided graph nodes and edges.
        overview: Whether to show the compact execution-only projection.

    Returns:
        Mermaid flowchart source.
    """
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    if overview:
        visible = [node for node in nodes if node.get("kind") in ("step", "output")]
        visible_ids = {node.get("id") for node in visible}
        # Only data objects *produced by a step* are contracted. An ordinary
        # resource surface is never a shortcut between unrelated steps.
        intermediate_ids = {
            node.get("id") for node in nodes
            if node.get("kind") in ("buffer_state", "surface")
            and any(edge.get("to") == node.get("id")
                    and edge.get("from") in visible_ids
                    and edge.get("role") == "produces" for edge in edges)
        }
        successors: dict[str, list[str]] = {}
        for edge in edges:
            successors.setdefault(edge.get("from"), []).append(edge.get("to"))
        links = set()
        for edge in edges:
            source, target = edge.get("from"), edge.get("to")
            if source in visible_ids and target in visible_ids:
                links.add((source, target))
            elif source in visible_ids and target in intermediate_ids:
                links.update((source, destination)
                             for destination in successors.get(target, ())
                             if destination in visible_ids)
    else:
        visible = list(nodes)
        visible_ids = {node.get("id") for node in visible}
        links = {(edge.get("from"), edge.get("to")) for edge in edges
                 if edge.get("from") in visible_ids and edge.get("to") in visible_ids}
    if not visible:
        return 'flowchart TD\n    empty["No graph nodes"]'
    if len(visible) > MAX_DIAGRAM_NODES:
        return 'flowchart TD\n    large["Graph too large for preview; use resource tables"]'
    aliases = {node["id"]: f"n{index}" for index, node in enumerate(visible)}
    result = ["flowchart LR"]
    for node in visible:
        label = str(node.get("label") or node.get("id") or MISSING)
        label = label.replace("\\", "\\\\").replace("\n", " ")
        label = label.replace("&", "&amp;").replace('"', "&quot;")
        label = label.replace("<", "&lt;").replace(">", "&gt;")
        result.append(f'    {aliases[node["id"]]}["{label}"]')
    for source, target in sorted(links, key=lambda pair: (aliases[pair[0]], aliases[pair[1]])):
        result.append(f"    {aliases[source]} --> {aliases[target]}")
    return "\n".join(result)


def _step_rows(steps: list[dict], documentation_provider: Any = None) -> str:
    """Render steps as initially collapsed sections with descriptive headings.

    Args:
        steps: Server-authored execution steps in pipeline order.

    Returns:
        HTML details elements with the step name and description in the summary.
    """
    sections = []
    for step in steps:
        seq = _text(step.get("sequence", MISSING))
        name = _text(step.get("name", MISSING))
        operation = _code(step.get("operation", MISSING))
        target = _code(step.get("target_buffer"))
        desc = _text(step.get("description", MISSING))
        sections.append(f'''
        <details class="step" id="step-{seq}">
          <summary class="step-head"><strong>{name}</strong><span> – {desc}</span></summary>
          <div class="step-body">
            <div class="meta">{operation} · {_text(step.get("kind"))}
              · buffer: {target}</div>
            <div class="io-grid"><div><h4>Reads</h4>{_links(step.get("reads"))}</div>
            <div><h4>Writes</h4>{_links(step.get("writes"))}</div></div>
            {_help_html(documentation_provider, step.get("documentation_key"), heading="Operation documentation")}
            {_parameter_block(step.get("parameters"))}
            {_parameter_help(documentation_provider, step.get("parameter_help_keys"))}
          </div>
        </details>''')
    return "\n".join(sections) if sections else '<p>No enabled pipeline steps.</p>'


RESOURCE_FIELDS = {
    "surfaces": ("source_id", "input_factor_id", "required_factor_ids", "input_surface_ids",
                 "color_ramp_file_id", "modifier_ids", "file_ids"),
    "factors": ("source_ids", "required_factor_ids", "noise_profile_ids", "file_ids"),
    "modifiers": ("noise_profile_id",),
    "noise_profiles": (),
    "sources": (),
    "files": (),
}

RESOURCE_TITLES = {
    "surfaces": "Surfaces", "factors": "Factors", "modifiers": "Modifiers",
    "noise_profiles": "Noise profiles", "sources": "Raster sources", "files": "Supporting files",
}


def _resource_help(provider: Any, key: Any) -> str:
    """Keep supplementary resource documentation collapsed until requested."""
    if _help_text(provider, key) is None:
        return ""
    return (f'<details class="resource-help"><summary>Operation documentation</summary>'
            f'{_help_html(provider, key)}</details>')


def _resource_section(key: str, values: Any, documentation_provider: Any = None) -> str:
    """Render a resource inventory from the server's already selected entries."""
    title = RESOURCE_TITLES[key]
    if not values:
        return f'<section id="{key}"><h2>{title}</h2><p class="muted">None referenced.</p></section>'
    rows = []
    for item in values:
        if not isinstance(item, Mapping):
            continue
        ref_fields = _ids(item, *RESOURCE_FIELDS[key])
        extra = {}
        if key == "sources":
            extra = {"source_mode": item.get("source_mode"),
                     "producer_step": item.get("producer_step"),
                     "configured_reference": item.get("configured_reference"),
                     "spec": item.get("spec")}
        elif key == "files":
            extra = {"purpose": item.get("purpose"),
                     "configured_reference": item.get("configured_reference")}
        elif key == "factors" and item.get("categories"):
            extra = {"categories": item["categories"]}
        parameters = item.get("parameters") or extra
        rows.append(f'''<tr><td><strong>{_text(item.get("name", MISSING))}</strong>
        <div class="muted code-small">{_text(item.get("operation", ""))}</div></td>
        <td>{_text(item.get("description", ""))}
        {_resource_help(documentation_provider, item.get("documentation_key"))}</td><td>{ref_fields}</td>
        <td>{_parameter_block(parameters)}
        {_parameter_help(documentation_provider, item.get("parameter_help_keys"))}</td></tr>''')
    return f'''<section id="{key}"><h2>{title} </h2>
      <div class="table-wrap"><table><thead><tr><th>Name</th><th>Description</th>
      <th>References</th><th>Configuration</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div></section>'''


def _theme_section(theme: Any, documentation_provider: Any = None) -> str:
    """Show only theme categories included by the structural report."""
    if not isinstance(theme, Mapping) or not theme.get("used"):
        return '<section id="theme"><h2>Theme</h2><p class="muted">Not used by this render.</p></section>'
    categories = theme.get("category_factors") or []
    rows = []
    for item in categories:
        rows.append(f'''<tr><td><strong>{_text(item.get("name", MISSING))}</strong></td>
        <td>{_text(item.get("description", MISSING))}</td>
        <td>{_ids(item, "noise_profile_ids")}</td>
        <td>{_parameter_block(item.get("parameters"))}</td></tr>''')
    return f'''<section id="theme"><h2>Theme </h2>
      <p>Sources: {_ids(theme, "source_ids")} · Files: {_ids(theme, "files")}</p>
      <div class="table-wrap"><table><thead><tr><th>Category</th><th>Description</th>
      <th>Noise</th><th>Configuration</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
      {_help_html(documentation_provider, "theme_engine.ThemeEngine", heading="Theme documentation")}
      <h3>Theme settings</h3>{_parameter_block({"smoothing": theme.get("smoothing"),
                     "render_settings": theme.get("render_settings")})}</section>'''


_STYLE = r"""
/* Palette values are injected from GeoFramework's single STYLE_COLORS mapping. */
:root{color-scheme:dark;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;
 --ink:__TEXT__;--muted:__TEXT_MUTED__;--line:__BORDER__;--line-subtle:__BORDER_SUBTLE__;
 --bg:__BG__;--panel:__PANEL_BG__;--panel-subtle:__PANEL_SUBTLE__;--control:__CONTROL_BG__;
 --accent:__ACCENT_TEXT__;--accent-fill:__ACCENT__;--accent-hover:__ACCENT_HOVER__;
 --hover:__HOVER_BG__;--hero:__HERO_BG__;--hero-border:__HERO_BORDER__;
 --button-border:__BUTTON_BORDER__;--ink-strong:__ACCENT_TEXT__}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.5}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
header{padding:29px max(28px,5vw);background:var(--hero);border-bottom:1px solid var(--hero-border);color:var(--ink-strong)}
header p{margin:4px 0 0;color:var(--muted)}header h1{margin:0;font-size:27px;letter-spacing:-.5px}
.layout{display:grid;grid-template-columns:190px minmax(0,1fr);gap:28px;max-width:1500px;margin:auto;padding:26px 26px 70px}
nav{position:sticky;top:16px;height:max-content;padding:16px 14px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
nav a{display:block;padding:6px 9px;font-size:13px;border-radius:6px}nav a:hover{background:var(--hover)}
main{min-width:0}section{margin:0 0 30px;padding:24px;background:var(--panel);border:1px solid var(--line);border-radius:12px}
h2{margin:0 0 16px;font-size:21px;letter-spacing:-.35px}h3{margin:0 0 6px;font-size:16px}
h4{margin:0 0 7px;font-size:12px;text-transform:uppercase;color:var(--muted);letter-spacing:.6px}
.muted,.meta{color:var(--muted)}.meta,.code-small{font-size:12px}.description{margin:10px 0 14px}
.count{font-size:13px;color:var(--muted);font-weight:400;margin-left:5px}
.step{border-top:1px solid var(--line);margin:0;padding:0}.step:first-child{border-top:0}
.step-head{display:list-item;list-style:disclosure-closed inside;cursor:pointer;padding:15px 8px;font-size:14px;color:var(--ink);font-weight:400;overflow-wrap:anywhere}
.step[open]>.step-head{list-style-type:disclosure-open}.step-head strong{font-weight:650;color:var(--ink-strong)}.step-head span{color:var(--muted)}
.step-body{padding:0 14px 15px 24px}.io-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:12px 0}
.ref{display:inline-flex;align-items:center;gap:4px;padding:2px 6px;background:var(--panel-subtle);border:1px solid var(--line-subtle);border-radius:6px;margin:0 4px 5px 0;flex-wrap:wrap}
.ref small{font-size:10px;color:var(--muted)}
code,.json{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}code{font-size:11px;overflow-wrap:anywhere}
details{margin-top:10px}summary{cursor:pointer;color:var(--accent);font-size:12px;font-weight:600}
pre.json{padding:12px;background:var(--control);border:1px solid var(--line-subtle);border-radius:8px;font-size:12px;overflow:auto;max-height:360px}
.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:12px 11px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.4px;background:var(--panel-subtle)}
td:nth-child(1){min-width:130px}td:nth-child(3){min-width:160px}
.diagram{overflow:auto;max-height:620px;min-height:80px;border:1px solid var(--line);border-radius:8px;padding:15px;background:var(--control)}
.diagram .mermaid{font-size:10px}.diagram pre{white-space:pre-wrap;font-size:11px}
.catalog-help{padding:10px 13px;margin:12px 0;border-left:3px solid var(--accent-fill);background:var(--panel-subtle);border-radius:5px;font-size:13px}
.catalog-help h4{margin:0 0 8px}.catalog-help p{margin:5px 0}.catalog-help ul,.catalog-help ol{padding-left:20px}
.parameter-help td:first-child{min-width:115px}.parameter-help td p{margin:0 0 7px}
.resource-help{margin-top:8px}.resource-help .catalog-help{margin-top:8px}
.note{font-size:13px;color:var(--muted)}footer{text-align:center;padding:20px;color:var(--muted);font-size:12px}
@media(max-width:850px){.layout{display:block;padding:14px}nav{position:static;margin-bottom:14px;display:flex;flex-wrap:wrap;gap:0 6px}nav a{padding:4px 6px}section{padding:17px}.io-grid{grid-template-columns:1fr}}
"""

# Keep this mapping explicit: report colors must come from GeoFramework,
# not from a separate HTML palette or the browser's light/dark preference.
_STYLE_TOKENS = {
    "__TEXT__": "text", "__TEXT_MUTED__": "text_muted", "__BORDER__": "border",
    "__BORDER_SUBTLE__": "border_subtle", "__BG__": "bg",
    "__PANEL_BG__": "panel_bg", "__PANEL_SUBTLE__": "panel_subtle",
    "__CONTROL_BG__": "control_bg", "__ACCENT_TEXT__": "accent_text",
    "__ACCENT__": "accent", "__ACCENT_HOVER__": "accent_hover",
    "__HOVER_BG__": "hover_bg", "__HERO_BG__": "hero_bg",
    "__HERO_BORDER__": "hero_border", "__BUTTON_BORDER__": "button_border",
}
for _token, _style_key in _STYLE_TOKENS.items():
    _STYLE = _STYLE.replace(_token, STYLE_COLORS[_style_key])



def generate_render_html(report_json: Mapping[str, Any], documentation_provider: Any = None) -> str:
    """Generate a self-contained readable render report from server JSON.

    Args:
        report_json: The v1 ``landweaver_render`` report received from the server.
        documentation_provider: Optional GeoFramework catalog lookup for Step 7.

    Returns:
        Complete HTML document, including a Mermaid-enhanced graph and a full
        readable textual fallback.

    Raises:
        TypeError: If the report is not a mapping.
        ValueError: If the report is not a supported v1 structural report or
            the version is unsupported.
    """
    if not isinstance(report_json, Mapping):
        raise TypeError("Render report must be a mapping.")
    if report_json.get("schema_version") != SCHEMA_VERSION or report_json.get("report_type") != REPORT_TYPE:
        raise ValueError("Expected LandWeaver render structural report version 1.")

    metadata = report_json.get("metadata") or {}
    steps = report_json.get("steps") or []
    graph = report_json.get("graph") or {}
    name = _text(metadata.get("config_file", MISSING))
    # The Overview section will be added when a top-level render description
    # is included in the structural JSON. Counts already appear elsewhere.
    nav = [('diagram', 'Pipeline diagram'), ('steps', 'Execution steps'),
           ('theme', 'Theme'), *((key, title) for key, title in RESOURCE_TITLES.items())]
    nav_html = "".join(f'<a href="#{key}">{title}</a>' for key, title in nav)
    brief_diagram = escape(_mermaid(graph, overview=True), quote=False)
    detail_diagram = escape(_mermaid(graph, overview=False), quote=False)
    resource_html = "".join(_resource_section(key, report_json.get(key, []), documentation_provider)
                            for key in RESOURCE_FIELDS)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LandWeaver Render Report — {name}</title><style>{_STYLE}</style></head>
<body><header><h1>LandWeaver Render Report</h1><p>{name} · Structural report v{SCHEMA_VERSION}</p></header>
<div class="layout"><nav aria-label="Report contents">{nav_html}</nav><main>
<section id="diagram"><h2>Pipeline diagram</h2>
<div class="diagram"><pre class="mermaid">{brief_diagram}</pre></div>
<details><summary>Show full dependency graph</summary>
<div class="diagram"><pre class="mermaid">{detail_diagram}</pre></div></details>
</section>
<section id="steps"><h2>Execution steps</h2>
{_step_rows(steps, documentation_provider)}</section>
{_theme_section(report_json.get('theme'), documentation_provider)}
{resource_html}
</main></div>
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
  mermaid.initialize({{startOnLoad:true,securityLevel:'strict',theme:'base',themeVariables:{{
    darkMode:true,
    fontSize:'10px',
    background:'{STYLE_COLORS["bg"]}',
    primaryColor:'{STYLE_COLORS["panel_subtle"]}',
    primaryTextColor:'{STYLE_COLORS["text"]}',
    primaryBorderColor:'{STYLE_COLORS["border_light"]}',
    lineColor:'{STYLE_COLORS["text_muted"]}',
    secondaryColor:'{STYLE_COLORS["panel_bg"]}',
    tertiaryColor:'{STYLE_COLORS["control_bg"]}'
  }},flowchart:{{useMaxWidth:false,nodeSpacing:12,rankSpacing:20,padding:5,diagramPadding:5}}}});
</script>
</body></html>'''
