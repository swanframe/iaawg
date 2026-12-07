import json
import uuid
from datetime import datetime


# ─────────────────────────────────────────────────────────────────────────────
# Colour utilities
# ─────────────────────────────────────────────────────────────────────────────

def _hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _darken(hex_color, pct=0.25):
    r, g, b = _hex_to_rgb(hex_color)
    return "#{:02x}{:02x}{:02x}".format(
        max(0, int(r * (1 - pct))),
        max(0, int(g * (1 - pct))),
        max(0, int(b * (1 - pct))),
    )


def _lighten(hex_color, pct=0.88):
    r, g, b = _hex_to_rgb(hex_color)
    return "#{:02x}{:02x}{:02x}".format(
        min(255, int(r + (255 - r) * pct)),
        min(255, int(g + (255 - g) * pct)),
        min(255, int(b + (255 - b) * pct)),
    )


def _disp(name):
    """Brand name for display: keep the brand's own capitals ("SonicWall", "eMudhra"),
    capitalize only a name typed all lowercase ("aryaka" -> "Aryaka")."""
    name = (name or "").strip()
    return name if any(c.isupper() for c in name) else name.capitalize()


def _why_header(brand, intro, size_px=30, weight="700", gap=12, text_px=15, max_width=0):
    """
    Heading "Mengapa <Brand> Indonesia?" plus an optional intro line (the home
    prompt's why_intro). The intro used to be closing_statement, which the closing
    CTA shows again, so the same sentence appeared twice on the home page.
    """
    elements = [_heading(f"Mengapa {brand} Indonesia?", tag="h2", align="center",
                         color="#0F172A", size_px=size_px, weight=weight)]
    if intro:
        width = f"max-width:{max_width}px;margin:0 auto;" if max_width else ""
        elements += [_spacer(gap), _text(
            f"<p style='text-align:center;font-size:{text_px}px;color:#64748B;"
            f"line-height:1.7;{width}'>{intro}</p>",
            color="#64748B", size_px=text_px)]
    return elements


def _email_local(data_or_name):
    """Local part of the brand email (<slug>@ilogoindonesia.com), from the brand slug."""
    if isinstance(data_or_name, dict):
        name = data_or_name.get("_brand_slug") or data_or_name.get("_brand_name", "brand")
    else:
        name = data_or_name or "brand"
    return name.lower()


# ─────────────────────────────────────────────────────────────────────────────
# Elementor node primitives
# ─────────────────────────────────────────────────────────────────────────────

def _id():
    return uuid.uuid4().hex[:8]


def _section(settings, columns):
    return {"id": _id(), "elType": "section",
            "settings": settings, "elements": columns, "isInner": False}


def _column(width_pct, elements, extra_settings=None):
    s = {
        "_column_size": width_pct,
        "column_width": {"unit": "%", "size": width_pct},
    }
    if extra_settings:
        s.update(extra_settings)
    return {"id": _id(), "elType": "column", "settings": s, "elements": elements}


def _widget(wtype, settings):
    return {"id": _id(), "elType": "widget", "widgetType": wtype, "settings": settings}


def _heading(text, tag="h2", align="center", color="#1A1A2E",
             size_px=36, weight="700"):
    return _widget("heading", {
        "title": text,
        "header_size": tag,
        "align": align,
        "title_color": color,
        "typography_font_size": {"unit": "px", "size": size_px},
        "typography_font_weight": weight,
    })


def _text(html, color="#555555", size_px=16):
    return _widget("text-editor", {
        "editor": html,
        "text_color": color,
        "typography_font_size": {"unit": "px", "size": size_px},
    })


def _button(label, align="center", bg="#1E7E34", text_color="#FFFFFF",
            size_px=16, pad_v=14, pad_h=36, url=""):
    settings = {
        "text": label,
        "align": align,
        "background_color": bg,
        "button_text_color": text_color,
        "border_radius": {"unit": "px", "top": "6", "right": "6",
                          "bottom": "6", "left": "6", "isLinked": True},
        "typography_font_size": {"unit": "px", "size": size_px},
        "typography_font_weight": "600",
        "padding": {"unit": "px", "top": str(pad_v), "right": str(pad_h),
                    "bottom": str(pad_v), "left": str(pad_h), "isLinked": False},
    }
    if url:
        settings["link"] = {"url": url, "is_external": False, "nofollow": False}
    return _widget("button", settings)


def _image(url, alt="", height_px=360, border_radius=8, fit="cover"):
    """
    fit="contain" shows the whole image inside the fixed height (no crop). Use it for
    the brand's own banners and product images: they often carry text, which the
    default "cover" crop cuts off, and a fixed height keeps cards and columns aligned.
    height_px=None drops the fixed height (the image keeps its own aspect ratio).
    """
    settings = {
        "image": {"url": url, "alt": alt},
        "image_size": "full",
        "width": {"unit": "%", "size": 100},
        "border_radius": {"unit": "px", "top": str(border_radius),
                          "right": str(border_radius), "bottom": str(border_radius),
                          "left": str(border_radius), "isLinked": True},
    }
    if height_px:
        settings["height"] = {"unit": "px", "size": height_px}
        # Elementor's control is "object-fit"; without it a fixed height stretches the
        # image. "object_fit" is kept so pages built before this fix keep their data shape.
        settings["object-fit"] = fit
        settings["object_fit"] = fit
    return _widget("image", settings)


def _spacer(h=24):
    return _widget("spacer", {"space": {"unit": "px", "size": h}})


def _divider(color="#E2E8F0"):
    return _widget("divider", {"color": color, "gap": {"unit": "px", "size": 0}})


def _cf7_style_widget(pc):
    """
    Menyuntikkan CSS styling untuk Contact Form 7 langsung ke dalam Elementor JSON.

    Cara kerja: disimpan sebagai text-editor widget di dalam _elementor_data
    (post meta), bukan di post_content, sehingga <style> tag TIDAK disaring
    oleh wp_kses WordPress dan dirender apa adanya di halaman.

    Keuntungan vs plugin terpisah:
      - Zero plugin tambahan
      - Warna submit button & focus ring otomatis mengikuti primary_color brand
      - Aktif hanya di halaman contact (scoped, tidak global)
    """
    css = (
        "<style>"
        ".wpcf7-form label{"
        "display:block;font-size:12px;font-weight:600;"
        "color:#64748B;text-transform:uppercase;"
        "letter-spacing:.05em;margin-bottom:6px;}"
        ".wpcf7-form input[type=text],"
        ".wpcf7-form input[type=email],"
        ".wpcf7-form textarea{"
        "width:100%;background:#F8FAFC;border:1px solid #E2E8F0;"
        "border-radius:10px;padding:12px 16px;font-size:14px;"
        "color:#0F172A;transition:border-color .2s,box-shadow .2s;"
        "margin-bottom:18px;box-sizing:border-box;}"
        ".wpcf7-form input[type=text]:focus,"
        ".wpcf7-form input[type=email]:focus,"
        ".wpcf7-form textarea:focus{"
        "outline:none;"
        f"border-color:{pc};"
        "box-shadow:0 0 0 3px rgba(0,0,0,0.08);}"
        ".wpcf7-form textarea{resize:none;min-height:110px;}"
        ".wpcf7-form input[type=submit]{"
        f"width:100%;background:{pc};color:#FFFFFF;border:none;"
        "border-radius:10px;padding:14px 0;font-size:14px;"
        "font-weight:600;cursor:pointer;transition:opacity .2s;}"
        ".wpcf7-form input[type=submit]:hover{opacity:.88;}"
        ".wpcf7-response-output{"
        "border-radius:8px;padding:10px 16px;"
        "font-size:13px;margin-top:8px;}"
        "</style>"
    )
    return _widget("text-editor", {"editor": css})


# Elementor's own "eicon" font is loaded only in the editor, not on the public page,
# so eicon icons showed as empty circles and list items without checkmarks (pilot,
# 2026-12-07). Font Awesome 5 (bundled with Elementor Free) is loaded wherever an
# icon uses it, so every eicon is mapped to its Font Awesome counterpart.
_EICON_TO_FA = {
    "eicon-check":          ("fas fa-check", "fa-solid"),
    "eicon-check-circle":   ("fas fa-check-circle", "fa-solid"),
    "eicon-check-circle-o": ("far fa-check-circle", "fa-regular"),
    "eicon-arrow-right":    ("fas fa-arrow-right", "fa-solid"),
    "eicon-chevron-right":  ("fas fa-chevron-right", "fa-solid"),
    "eicon-envelope":       ("fas fa-envelope", "fa-solid"),
    "eicon-star":           ("fas fa-star", "fa-solid"),
    "eicon-person":         ("fas fa-user", "fa-solid"),
    "eicon-menu-bar":       ("fas fa-bars", "fa-solid"),
}


def _fa_icon(icon_value, library):
    if icon_value.startswith("eicon-"):
        return _EICON_TO_FA.get(icon_value, ("fas fa-check", "fa-solid"))
    return icon_value, library


def _icon_widget(icon_value, library="fa-solid", view="stacked", shape="circle",
                 primary_color="#1E7E34", secondary_color="#FFFFFF",
                 size_px=20, align="left"):
    """
    Standalone Elementor icon widget (Font Awesome; eicon names are mapped, see
    _EICON_TO_FA).
    view:    'default' (icon only), 'stacked' (filled bg), 'framed' (border)
    primary_color:   background (stacked/framed) or icon color (default)
    secondary_color: icon color (stacked) or background (framed)
    """
    icon_value, library = _fa_icon(icon_value, library)
    return _widget("icon", {
        "selected_icon":   {"value": icon_value, "library": library},
        "view":            view,
        "shape":           shape,
        "primary_color":   primary_color,
        "secondary_color": secondary_color,
        "size":            {"unit": "px", "size": size_px},
        "align":           align,
    })


def _icon_list(items, icon_color, icon_value="fas fa-check", icon_library="fa-solid",
               text_color="#374151", size_px=13, gap_px=10):
    """
    Elementor native icon-list widget.
    Icon and text are stored as separate fields — independently editable
    in the Elementor panel without touching any HTML.
    Font Awesome icons; eicon names are mapped (see _EICON_TO_FA).
    """
    icon_value, icon_library = _fa_icon(icon_value, icon_library)
    list_items = [
        {
            "_id": _id(),
            "text": item,
            "selected_icon": {"value": icon_value, "library": icon_library},
            "link": {"url": "", "is_external": False, "nofollow": False},
        }
        for item in items
    ]
    return _widget("icon-list", {
        "icon_list":              list_items,
        "icon_color":             icon_color,
        "icon_size":              {"unit": "px", "size": size_px},
        "text_color":             text_color,
        "text_indent":            {"unit": "px", "size": 8},
        "space_between":          {"unit": "px", "size": gap_px},
        "divider":                "no",
        "typography_font_size":   {"unit": "px", "size": size_px},
        "typography_font_weight": "400",
    })


# ─────────────────────────────────────────────────────────────────────────────
# Section settings helpers
# ─────────────────────────────────────────────────────────────────────────────

def _sec(bg="#FFFFFF", pt=60, pr=60, pb=60, pl=60):
    return {
        "background_background": "classic",
        "background_color": bg,
        "padding": {"unit": "px", "top": str(pt), "right": str(pr),
                    "bottom": str(pb), "left": str(pl), "isLinked": False},
    }


def _card_col_settings(bg="#FFFFFF", pad_v=32, pad_h=28):
    return {
        "background_background": "classic",
        "background_color": bg,
        "border_border": "solid",
        "border_width": {"unit": "px", "top": "1", "right": "1",
                         "bottom": "1", "left": "1", "isLinked": True},
        "border_color": "#E2E8F0",
        "border_radius": {"unit": "px", "top": "10", "right": "10",
                          "bottom": "10", "left": "10", "isLinked": True},
        "box_shadow_box_shadow_type": "yes",
        "box_shadow_box_shadow": {
            "horizontal": 0, "vertical": 4, "blur": 18,
            "spread": 0, "color": "rgba(0,0,0,0.07)",
        },
        "padding": {"unit": "px", "top": str(pad_v), "right": str(pad_h),
                    "bottom": str(pad_v), "left": str(pad_h), "isLinked": False},
    }


def _shortcode_section(shortcode: str, bg="#FFFFFF", pt=0, pb=0):
    """
    Section full-width berisi satu Elementor shortcode widget.
    Dipakai untuk menyisipkan Smart Slider 3 (atau shortcode lain) sebagai hero.
    Padding vertikal default 0 supaya slider menempel ke atas viewport.
    """
    return _section(
        _sec(bg, pt=pt, pr=0, pb=pb, pl=0),
        [_column(100, [_widget("shortcode", {"shortcode": shortcode})])]
    )


def _to_json(sections):
    return json.dumps(sections, ensure_ascii=False)


# ─────────────────────────────────────────────────────────────────────────────
# HTML content helpers — inline styles that WORK inside text-editor
# ─────────────────────────────────────────────────────────────────────────────

def _paras(text, color="#475569", size=15, align="left"):
    parts = [p.strip() for p in text.split("\n") if p.strip()]
    return "".join(
        f"<p style='color:{color};font-size:{size}px;line-height:1.85;"
        f"margin-bottom:14px;text-align:{align};'>{p}</p>"
        for p in parts
    )


def _features_html(features, accent, size=14):
    items = "".join(
        f"<li style='display:flex;align-items:flex-start;gap:10px;"
        f"margin-bottom:10px;list-style:none;'>"
        f"<span style='color:{accent};font-weight:700;flex-shrink:0;"
        f"margin-top:1px;font-size:{size}px;'>&#10003;</span>"
        f"<span style='color:#374151;line-height:1.7;font-size:{size}px;'>{f}</span>"
        f"</li>"
        for f in features
    )
    return f"<ul style='padding:0;margin:0;'>{items}</ul>"


def _uc_html(use_cases, size=13):
    items = "".join(
        f"<div style='background:#F8FAFC;border:1px solid #E2E8F0;"
        f"border-radius:6px;padding:10px 14px;margin-bottom:8px;"
        f"color:#374151;font-size:{size}px;line-height:1.6;'>{u}</div>"
        for u in use_cases
    )
    return items


# ─────────────────────────────────────────────────────────────────────────────
# Header — global sticky navbar (deployed once via ElementsKit template)
# ─────────────────────────────────────────────────────────────────────────────

def _logo_px(target: int, natural: int) -> int:
    """Logo display height: the target, but never above the file's own height (no upscaling)."""
    return min(target, natural) if natural > 0 else target


def _header_section(brand_name: str = "", primary_color: str = "#1E7E34",
                    base_url: str = "", menu_slug: str = "", logo_url: str = "",
                    logo_height: int = 0):
    """
    Sticky top navigation bar.
    Kolom kiri  : logo brand (kalau ada logo_url) atau nama brand sebagai teks,
                  link ke homepage (absolute URL agar benar di localhost
                  subdirectory maupun server produksi).
    Kolom kanan : ElementsKit Nav Menu widget (ekit-nav-menu, Free tier).
                  Membaca WordPress nav menu via slug-nya — dropdown produk
                  dirender secara native tanpa CSS/JS custom.
    Dideploy SEKALI via ElementsKit template — berlaku global di seluruh situs.
    """
    name = _disp(brand_name) if brand_name else "Brand"
    bu   = base_url.rstrip("/") if base_url else ""

    if logo_url:
        logo_widget = _widget("image", {
            "image": {"url": logo_url, "id": "", "alt": f"{name} Indonesia"},
            "image_size": "full",
            "align": "left",
            "link_to": "custom",
            "link": {"url": bu + "/", "is_external": False, "nofollow": False},
            "height": {"unit": "px", "size": _logo_px(44, logo_height)},
            "object-fit": "contain",
        })
    else:
        logo_widget = _widget("heading", {
            "title": (
                "<a href='" + bu + "/' style='text-decoration:none;"
                "color:" + primary_color + ";font-weight:800;font-size:20px;"
                "letter-spacing:-0.3px;'>" + name + " Indonesia</a>"
            ),
            "header_size": "p",
            "align": "left",
        })
    logo_col = _column(30, [logo_widget])

    nav_col = _column(70, [
        _widget("ekit-nav-menu", {
            # ── Menu reference (slug, NOT numeric ID) ─────────────────────────
            "elementskit_nav_menu": menu_slug,

            # ── Layout ────────────────────────────────────────────────────────
            "elementskit_main_menu_position": "elementskit-menu-po-right",
            "elementskit_menubar_height": {"unit": "px", "size": 60, "sizes": []},

            # ── Top-level link colours ─────────────────────────────────────────
            "elementskit_menu_text_color":          "#1E293B",
            "elementskit_item_color_hover":         primary_color,
            "elementskit_item_text_color_hover":    primary_color,
            "elementskit_nav_menu_active_text_color": primary_color,

            # ── Top-level link typography ──────────────────────────────────────
            "elementskit_content_typography_typography":   "custom",
            # 18px: the hand-edited live sites use 18-20px (5 of 5 checked 2026-12-07).
            "elementskit_content_typography_font_size":    {"unit": "px", "size": 18, "sizes": []},
            "elementskit_content_typography_font_weight":  "600",
            "elementskit_content_typography_text_transform": "none",

            # ── Spacing between top-level items ───────────────────────────────
            "elementskit_menu_item_spacing": {
                "unit": "px", "top": "0", "right": "12",
                "bottom": "0", "left": "12", "isLinked": False,
            },

            # ── Dropdown (submenu) panel ───────────────────────────────────────
            "elementskit_submenu_container_background_background": "classic",
            "elementskit_submenu_container_background_color":      "#FFFFFF",
            "elementskit_submenu_container_width":                 "200px",
            "elementskit_submenu_item_spacing": {
                "unit": "px", "top": "6", "right": "0",
                "bottom": "7", "left": "0", "isLinked": False,
            },
            "sub_panel_padding": {
                "unit": "px", "top": "12", "right": "15",
                "bottom": "12", "left": "15", "isLinked": False,
            },

            # ── Dropdown shadow ────────────────────────────────────────────────
            "elementskit_panel_box_shadow_box_shadow_type": "yes",
            "elementskit_panel_box_shadow_box_shadow": {
                "horizontal": "0", "vertical": "0",
                "blur": "12", "spread": "0",
                "color": "rgba(0,0,0,0.10)",
            },

            # ── Mobile hamburger toggle ────────────────────────────────────────
            "elementskit_menu_toggle_border_border": "solid",
            "elementskit_menu_toggle_border_color":  primary_color,
            "elementskit_menu_toggle_icon_color":    primary_color,

            # ── Z-index (keep above page content) ─────────────────────────────
            "_z_index": "15",
        })
    ])


    return [
        _section(
            {
                "background_background": "classic",
                "background_color":      "#FFFFFF",
                "border_bottom_border":  "solid",
                "border_bottom_width": {
                    "unit": "px",
                    "top": "0", "right": "0", "bottom": "1", "left": "0",
                    "isLinked": False,
                },
                "border_color": "#E2E8F0",
                "padding": {
                    "unit": "px",
                    "top": "14", "right": "40", "bottom": "14", "left": "40",
                    "isLinked": False,
                },
                "sticky":                "top",
                "sticky_offset":         0,
                "sticky_effects_offset": 0,
                "z_index":               999,
                "_element_width":        "full",
            },
            [logo_col, nav_col],
        )
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Footer — rebuilt as a proper 3-column Elementor section (not HTML injection)
# ─────────────────────────────────────────────────────────────────────────────

# Footer colors. With a logo the footer is light, as on the hand-edited live sites: the
# logo is made for the white header, so a dark logo (Aryaka, Splunk) stays visible.
_FOOTER_DARK = {
    "bg": "#0F172A", "label": "#94A3B8", "text": "#E2E8F0", "desc": "#CBD5E1",
    "strong": "#F1F5F9", "heading": "#F8FAFC",
    "icon_bg": "#1E293B", "icon_border": "#334155", "icon_stroke": "#94A3B8",
}
_FOOTER_LIGHT = {
    "bg": "#FFFFFF", "label": "#64748B", "text": "#334155", "desc": "#475569",
    "strong": "#0F172A", "heading": "#0F172A",
    "icon_bg": "#F1F5F9", "icon_border": "#E2E8F0", "icon_stroke": "#475569",
}


def _footer_section(brand_name="", brand_slug="", logo_url="", logo_height=0):
    name  = _disp(brand_name) if brand_name else "Brand"
    email = _email_local(brand_slug or brand_name)
    pal   = _FOOTER_LIGHT if logo_url else _FOOTER_DARK

    def _footer_col(widgets, right_pad="20", left_pad="0"):
        return _column(33, widgets, extra_settings={
            "padding": {"unit": "px", "top": "0", "right": right_pad,
                        "bottom": "0", "left": left_pad, "isLinked": False},
        })

    def _footer_label(text):
        return _widget("heading", {
            "title": text,
            "header_size": "h6",
            "align": "left",
            "title_color": pal["label"],
            "typography_font_size": {"unit": "px", "size": 10},
            "typography_font_weight": "700",
            "typography_text_transform": "uppercase",
            "typography_letter_spacing": {"unit": "px", "size": 2},
        })

    def _footer_text(html):
        return _widget("text-editor", {
            "editor": html,
            "text_color": pal["text"],
            "typography_font_size": {"unit": "px", "size": 13},
        })

    def _contact_row(svg_path, text, stroke=True, align_start=False):
        valign = "flex-start" if align_start else "center"
        margin_top = "margin-top:2px;" if align_start else ""
        return (
            f"<div style='display:flex;align-items:{valign};gap:10px;margin-bottom:10px;'>"
            f"<span style='display:inline-flex;align-items:center;justify-content:center;"
            f"width:28px;height:28px;border-radius:6px;background:{pal['icon_bg']};"
            f"border:1px solid {pal['icon_border']};flex-shrink:0;{margin_top}'>"
            + (
                f"<svg xmlns='http://www.w3.org/2000/svg' width='13' height='13' viewBox='0 0 24 24' "
                + (f"fill='none' stroke='{pal['icon_stroke']}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'" if stroke else f"fill='{pal['icon_stroke']}'")
                + f">{svg_path}</svg>"
            )
            + f"</span>"
            f"<span style='font-size:13px;color:{pal['text']};line-height:1.6;'>{text}</span>"
            f"</div>"
        )

    if logo_url:
        # The brand logo in place of the "<Brand> Indonesia" title, as the operator does
        # by hand on every live site.
        brand_widget = _widget("image", {
            "image": {"url": logo_url, "id": "", "alt": f"{name} Indonesia"},
            "image_size": "full",
            "align": "left",
            "height": {"unit": "px", "size": _logo_px(56, logo_height)},
            "object-fit": "contain",
        })
    else:
        brand_widget = _widget("heading", {
            "title": f"{name} Indonesia",
            "header_size": "h5",
            "align": "left",
            "title_color": pal["heading"],
            "typography_font_size": {"unit": "px", "size": 15},
            "typography_font_weight": "700",
        })

    col1 = _footer_col([
        brand_widget,
        _footer_text(
            f"<p style='font-size:13px;color:{pal['desc']};line-height:1.75;margin:8px 0 0;'>"
            f"{name} Indonesia adalah bagian dari PT. iLogo Infralogy Indonesia, yang bertindak sebagai "
            f"partner resmi {name}. "
            f"Kami berperan sebagai distributor sekaligus penyedia layanan berbagai produk "
            f"Infrastruktur IT dan Cybersecurity terbaik di Indonesia.</p>"
        ),
    ])

    pin_svg  = "<path d='M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z'/><circle cx='12' cy='10' r='3'/>"
    mail_svg = "<path d='M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z'/><polyline points='22,6 12,13 2,6'/>"

    col2 = _footer_col([
        _footer_label("Sales &amp; Marketing"),
        _footer_text(
            f"<p style='font-size:13px;color:{pal['strong']};font-weight:600;margin:8px 0 12px;'>"
            f"PT iLogo Indonesia</p>"
            + _contact_row(pin_svg,  "Jl. Kebon Jeruk Raya<br>Villa Kebon Jeruk Office F1", align_start=True)
            + _contact_row(mail_svg, f"{email}@ilogoindonesia.com")
        ),
    ])

    building_svg = "<rect x='2' y='7' width='20' height='14' rx='2' ry='2'/><path d='M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16'/>"

    col3 = _column(34, [
        _footer_label("Support Center"),
        _footer_text(
            _contact_row(building_svg, "AKR Tower – 9th Floor<br>Jl. Panjang No. 5, Kebon Jeruk, Jakarta", align_start=True)
        ),
    ], extra_settings={
        "padding": {"unit": "px", "top": "0", "right": "0",
                    "bottom": "0", "left": "20", "isLinked": False},
    })

    copyright_html = (
        f"<p style='text-align:center;font-size:12px;color:#94A3B8;margin:0;'>"
        f"© {datetime.now().year} <strong style='color:#CBD5E1;'>{name} Indonesia</strong>."
        f" All Rights Reserved</p>"
    )

    main_settings = _sec(pal["bg"], pt=48, pr=50, pb=48, pl=50)
    if logo_url:
        # A thin line separates the white footer from a white page end.
        main_settings.update({
            "border_border": "solid",
            "border_width": {"unit": "px", "top": "1", "right": "0",
                             "bottom": "0", "left": "0", "isLinked": False},
            "border_color": "#E2E8F0",
        })

    return [
        _section(main_settings, [col1, col2, col3]),
        _section(
            _sec("#020617", pt=16, pr=50, pb=16, pl=50),
            [_column(100, [_footer_text(copyright_html)])]
        ),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# ── TEMPLATE: PRESTIGE ───────────────────────────────────────────────────────
# White hero, 2-col split, left-border accents, authority enterprise feel
# ─────────────────────────────────────────────────────────────────────────────

def _prestige_home(data, banner_url, stock_url, pc, contact_url=""):
    vps   = data.get("value_propositions", [])
    brand = _disp(data.get("_brand_name", "Brand"))
    sections = []

    # ── Hero — white, 2-col split (text left, image right) ───────────────────
    text_col = _column(50, [
        _heading(data.get("hero_headline", ""), tag="h1", align="left",
                 color="#0F172A", size_px=44, weight="700"),
        _spacer(16),
        _text(
            f"<p style='color:#475569;font-size:17px;line-height:1.75;'>"
            f"{data.get('hero_subheadline', '')}</p>",
            color="#475569", size_px=17
        ),
        _spacer(24),
        _button(data.get("cta_button_text", "Hubungi Kami"),
                align="left", bg=pc, size_px=16, pad_v=14, pad_h=32, url=contact_url),
    ])
    img_col = _column(50, [
        _image(banner_url, "Hero", 380, border_radius=16, fit="contain") if banner_url else _spacer(10)
    ])
    sections.append(_section(_sec("#FFFFFF", pt=80, pr=60, pb=80, pl=60),
                              [text_col, img_col]))

    # ── Value Props — "Mengapa {brand} Indonesia?" header + 3 cards ─────────
    if vps:
        sections.append(_section(_sec("#F8FAFC", pt=60, pr=60, pb=0, pl=60), [
            _column(100, _why_header(brand, data.get("why_intro", ""),
                                     size_px=30, weight="700", gap=12, text_px=15))
        ]))
        cols = []
        vp_list = vps[:3]
        for i, vp in enumerate(vp_list):
            label = vp.get("icon_label", "").upper()
            html = (
                f"<p style='font-size:11px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2px;"
                f"margin-bottom:10px;'>{label}</p>"
                f"<h3 style='font-size:18px;font-weight:600;color:#0F172A;"
                f"margin-bottom:10px;line-height:1.35;'>{vp.get('title', '')}</h3>"
                f"<p style='font-size:14px;color:#64748B;line-height:1.7;"
                f"margin:0;'>{vp.get('description', '')}</p>"
            )
            w = 33.34 if i == len(vp_list) - 1 else 33.33
            cols.append(_column(w, [_text(html)], _card_col_settings()))
        sections.append(_section(_sec("#F8FAFC", pt=32, pr=40, pb=60, pl=40), cols))

    # ── About — 2-col: stock image left, text right ───────────────────────────
    about = data.get("about_summary", "")
    if about:
        title = data.get("title", f"Tentang {brand}")
        about_img_col = _column(50, [
            _image(stock_url, "Tentang Kami", 340, border_radius=16)
            if stock_url else _spacer(10)
        ])
        about_txt_col = _column(50, [
            _text(
                f"<p style='font-size:11px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2px;margin:0 0 12px;'>"
                f"Tentang {brand}</p>",
                size_px=11
            ),
            _heading(title, tag="h3", align="left",
                     color="#0F172A", size_px=28, weight="700"),
            _spacer(8),
            _text(
                f"<div style='width:48px;height:4px;background:{pc};"
                f"border-radius:2px;margin-bottom:20px;'></div>",
                size_px=14
            ),
            _text(_paras(about, "#475569", 15, "left"),
                  color="#475569", size_px=15),
        ])
        sections.append(_section(_sec("#FFFFFF", pt=70, pr=60, pb=70, pl=60),
                                  [about_img_col, about_txt_col]))

    # ── Closing CTA strip — brand color bg, white text + button ──────────────
    closing = data.get("closing_statement", "")
    if closing:
        sections.append(_section(_sec(pc, pt=60, pr=60, pb=60, pl=60), [
            _column(100, [
                _heading(closing, tag="p", align="center",
                         color="#FFFFFF", size_px=17, weight="500"),
                _spacer(20),  # replaces the old margin-bottom:24px on the <p> tag

                _widget("button", {
                    "text": data.get("cta_button_text", "Hubungi Tim Kami"),
                    "align": "center",
                    "background_color": "#FFFFFF",
                    "button_text_color": pc,
                    "border_radius": {"unit": "px", "top": "10", "right": "10",
                                      "bottom": "10", "left": "10", "isLinked": True},
                    "typography_font_size": {"unit": "px", "size": 15},
                    "typography_font_weight": "600",
                    "padding": {"unit": "px", "top": "14", "right": "32",
                                "bottom": "14", "left": "32", "isLinked": False},
                    **({"link": {"url": contact_url, "is_external": False, "nofollow": False}} if contact_url else {}),
                }),
            ])
        ]))

    return sections


def _prestige_solusi(data, banner_url, stock_url, pc, contact_url=""):
    sections = []
    solutions = data.get("solutions_list", [])

    # ── Hero — dark 2-col: label + title + intro left | banner image right ────
    text_col = _column(50, [
        _text(
            f"<p style='font-size:11px;font-weight:700;"
            f"text-transform:uppercase;letter-spacing:2px;margin:0;'>Solusi</p>",
            color=pc,
            size_px=11
        ),
        _spacer(14),
        _heading(data.get("title", "Solusi Kami"), tag="h1", align="left",
                 color="#FFFFFF", size_px=40, weight="700"),
        _spacer(20),
        _text(
            f"<p style='font-size:16px;line-height:1.75;'>"
            f"{data.get('intro', '')}</p>",
            color="#CBD5E1",
            size_px=16
        ),
    ])
    img_col = _column(50, [
        _image(banner_url, "Solusi", 380, border_radius=16, fit="contain") if banner_url else _spacer(10)
    ])
    sections.append(_section(
        _sec("#0F172A", pt=80, pr=60, pb=80, pl=60),
        [text_col, img_col]
    ))

    # ── Intro band — white, centered ──────────────────────────────────────────
    # pb 40→24: closes the gap between intro band and first card row
    sections.append(_section(_sec("#FFFFFF", pt=48, pr=60, pb=24, pl=60), [
        _column(100, [
            _text(
                f"<p style='font-size:11px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2px;text-align:center;"
                f"margin:0 0 10px;'>Implementasi &amp; Industri</p>",
                size_px=11
            ),
            # No intro paragraph here: the hero above already shows data["intro"],
            # and repeating it was a duplicate on every prestige Solusi page.
            _heading(data.get("section_heading", ""), tag="h2",
                     align="center", color="#0F172A", size_px=28, weight="700"),
        ])
    ]))

    # ── Solution cards — 2-col, brand-accented ────────────────────────────────
    if solutions:
        indexed = list(enumerate(solutions))
        rows    = [indexed[i:i + 2] for i in range(0, len(indexed), 2)]
        for r_idx, row in enumerate(rows):
            is_first = r_idx == 0
            is_last  = r_idx == len(rows) - 1
            pt = 24 if is_first else 10
            pb = 20 if is_last  else 10
            cols = []
            for i_abs, sol in row:
                target  = sol.get("target", "")
                benefit = sol.get("benefit", "")
                lite    = _lighten(pc, 0.88)
                cols.append(_column(50, [
                    _icon_widget(
                        "eicon-check-circle",
                        view="stacked", shape="circle",
                        primary_color=lite,
                        secondary_color=pc,
                        size_px=22, align="left"
                    ),
                    _spacer(14),
                    _heading(target, tag="h3", align="left",
                             color="#0F172A", size_px=16, weight="700"),
                    _spacer(8),
                    _text(
                        f"<p style='font-size:13px;line-height:1.75;'>"
                        f"{benefit}</p>",
                        color="#475569", size_px=13
                    ),
                ], extra_settings={
                    "background_background": "classic",
                    "background_color":      "#FFFFFF",
                    "border_border":         "solid",
                    "border_width": {
                        "top": "3", "right": "1",
                        "bottom": "1", "left": "1",
                        "isLinked": False, "unit": "px"
                    },
                    "border_color": pc,
                    "border_radius": {
                        "top": "12", "right": "12",
                        "bottom": "12", "left": "12",
                        "isLinked": True, "unit": "px"
                    },
                    "padding": {
                        "top": "20", "right": "22",
                        "bottom": "20", "left": "22",
                        "isLinked": False, "unit": "px"
                    },
                }))
            if len(cols) == 1:
                cols.append(_column(50, [_spacer(10)]))
            sections.append(
                _section(_sec("#F8FAFC", pt=pt, pr=50, pb=pb, pl=50), cols)
            )

    # ── CTA band ──────────────────────────────────────────────────────────────
    cta_headline    = data.get("cta_headline",    "Siap Transformasikan Infrastruktur IT Anda?")
    cta_subheadline = data.get("cta_subheadline", "Konsultasikan kebutuhan IT Anda langsung dengan tim ahli kami.")
    cta_btn_text    = data.get("cta_button_text", "Hubungi Kami Sekarang")
    cta_btn = _widget("button", {
        "text":                   cta_btn_text,
        "align":                  "center",
        "background_color":       "#FFFFFF",
        "button_text_color":      pc,
        "border_radius":          {"unit": "px", "top": "8", "right": "8",
                                   "bottom": "8", "left": "8", "isLinked": True},
        "typography_font_size":   {"unit": "px", "size": 15},
        "typography_font_weight": "700",
        "padding":                {"unit": "px", "top": "14", "right": "36",
                                   "bottom": "14", "left": "36", "isLinked": False},
        **({"link": {"url": contact_url, "is_external": False, "nofollow": False}} if contact_url else {}),
    })
    sections.append(_section(_sec(pc, pt=44, pr=60, pb=52, pl=60), [
        _column(100, [
            _heading(cta_headline,    tag="h2", align="center",
                     color="#FFFFFF", size_px=28, weight="700"),
            _spacer(8),
            _heading(cta_subheadline, tag="p",  align="center",
                     color="#FFFFFF", size_px=15, weight="400"),
            _spacer(24),
            cta_btn,
        ])
    ]))

    return sections


def _prestige_contact(data, pc, cf7_form_id=""):
    brand = data.get("_brand_name", "brand")
    email = f"{_email_local(data)}@ilogoindonesia.com"

    # ── Section 1: Header (+ injected CF7 CSS) ───────────────────────────────
    header_sec = _section(_sec("#FFFFFF", pt=80, pr=60, pb=40, pl=60), [
        _column(100, [
            _cf7_style_widget(pc),
            _text(
                f"<p style='font-size:11px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2.5px;margin:0 0 14px;'>"
                f"Kontak</p>",
                size_px=11
            ),
            _heading(data.get("title", "Hubungi Kami"), tag="h1",
                     align="left", color="#0F172A", size_px=40, weight="700"),
            _spacer(8),
            _heading(data.get("headline", ""), tag="h2",
                     align="left", color=pc, size_px=20, weight="600"),
        ])
    ])

    # ── CF7 shortcode — ID-based if known, title-based as safe fallback ───────
    if cf7_form_id:
        shortcode_str = f'[contact-form-7 id="{cf7_form_id}" title="Hubungi Kami"]'
    else:
        shortcode_str = '[contact-form-7 title="Hubungi Kami"]'

    # ── Info panel — Prestige-native widget stack ─────────────────────────────
    info_col = _column(40, [
        # CTA text
        _text(
            f"<p style='font-size:14px;line-height:1.85;margin:0;'>"
            f"{data.get('cta_text', '')}</p>",
            color="rgba(255,255,255,0.82)",
            size_px=14
        ),
        _spacer(28),
        # Email — eicon-envelope (mapped to Font Awesome, see _EICON_TO_FA)
        _icon_list(
            items=[email],
            icon_value="eicon-envelope",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(12),
        # Address — Font Awesome 5 Solid map marker (bundled with Elementor)
        _icon_list(
            items=["AKR Tower \u2013 9th Floor, Jl. Panjang No. 5, Kebon Jeruk, Jakarta"],
            icon_value="fas fa-map-marker-alt",
            icon_library="fa-solid",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(28),
        # Divider
        _divider(color="rgba(255,255,255,0.2)"),
        _spacer(20),
        # Sales Office label
        _text(
            "<p style='font-size:10px;font-weight:700;"
            "text-transform:uppercase;letter-spacing:2px;margin:0;'>Sales Office</p>",
            color="rgba(255,255,255,0.5)",
            size_px=10
        ),
        _spacer(8),
        # Sales Office address
        _text(
            "<p style='font-size:13px;line-height:1.7;margin:0;'>"
            "Jl. Kebon Jeruk Raya<br>Villa Kebon Jeruk Office F1</p>",
            color="rgba(255,255,255,0.78)",
            size_px=13
        ),
    ], {
        "background_background": "classic",
        "background_color":      pc,
        "padding": {"unit": "px", "top": "48", "right": "40",
                    "bottom": "48", "left": "40", "isLinked": False},
    })

    form_col = _column(60, [
        _widget("shortcode", {"shortcode": shortcode_str})
    ], {
        "background_background": "classic",
        "background_color":      "#FFFFFF",
        "padding": {"unit": "px", "top": "48", "right": "48",
                    "bottom": "48", "left": "48", "isLinked": False},
    })

    # ── Section 2: Two-col card ───────────────────────────────────────────────
    card_sec = _section(_sec("#F8FAFC", pt=24, pr=60, pb=70, pl=60),
                        [info_col, form_col])

    return [header_sec, card_sec]


def _prestige_product(prod, banner_url, stock_url, pc, contact_url="", cta_button_text=""):
    """
    IMPROVED: Matches the new local preview layout —
      1. Full-width banner hero with gradient overlay + text
      2. Full-width description (white bg)
      3. 2-col feature icon cards (slate-50 bg)
      4. Full-width brand-color "Mengapa?" band
      5. Side-by-side "Untuk Siapa?" + "Cocok Untuk" cards (white bg)
    """
    lite = _lighten(pc, 0.82)
    name = prod.get("name", "Produk")
    tag_ = prod.get("tagline", "")
    desc = prod.get("description", "")
    feats = prod.get("key_features", [])
    ucs   = prod.get("use_cases", [])
    why   = prod.get("why_choose", "")
    tu    = prod.get("target_user", "")
    sections = []

    # Derive a lighter variant of pc for text on dark/brand backgrounds
    r, g, b = _hex_to_rgb(pc)
    pc_light = "#{:02x}{:02x}{:02x}".format(
        min(255, int(r + (255 - r) * 0.55)),
        min(255, int(g + (255 - g) * 0.55)),
        min(255, int(b + (255 - b) * 0.55)),
    )

    # ── 1. Full-width product hero — Elementor native background image ─────────
    if banner_url:
        hero_section_settings = {
            "background_background": "classic",
            "background_image": {
                "url": banner_url,
                "id": "",
                "size": "",
                "alt": name,
                "source": "library",
            },
            "background_size": "cover",
            "background_position": "center center",
            "background_repeat": "no-repeat",
            "background_attachment": "scroll",
            "background_overlay_background": "classic",
            "background_overlay_color": "rgba(15,23,42,0.72)",
            # Elementor's overlay opacity defaults to 0.5, which left only ~36% darkening:
            # white text was unreadable on a light product image (a UI screenshot).
            "background_overlay_opacity": {"unit": "px", "size": 1},
            "padding": {
                "unit": "px",
                "top": "80", "right": "60",
                "bottom": "80", "left": "60",
                "isLinked": False,
            },
        }
    else:
        hero_section_settings = _sec("#0F172A", pt=80, pr=60, pb=80, pl=60)

    sections.append(_section(hero_section_settings, [
        _column(100, [
            _text(
                f"<p style='font-size:11px;font-weight:700;color:{pc_light};"
                f"text-transform:uppercase;letter-spacing:2px;margin:0 0 12px;'>"
                f"{prod.get('featured_label', '')}</p>",
                size_px=11
            ),
            _heading(name, tag="h1", align="left",
                     color="#FFFFFF", size_px=38, weight="700"),
            _spacer(10),
            _text(
                f"<p style='font-size:16px;font-weight:500;color:{pc_light};'>"
                f"{tag_}</p>",
                color=pc_light, size_px=16
            ),
        ])
    ]))

    # ── 2. Description — full width, white bg ─────────────────────────────────
    if desc:
        sections.append(_section(_sec("#FFFFFF", pt=32, pr=60, pb=40, pl=60), [
            _column(100, [
                _text(_paras(desc, "#475569", 15, "left"), color="#475569", size_px=15)
            ])
        ]))

    # ── 3. Key Features — 2-col grid of icon cards, slate-50 bg ──────────────
    if feats:
        half        = (len(feats) + 1) // 2
        left_feats  = feats[:half]
        right_feats = feats[half:]

        sections.append(_section(_sec("#F8FAFC", pt=24, pr=60, pb=4, pl=60), [
            _column(100, [_text(
                "<p style='font-size:11px;font-weight:700;color:#64748B;"
                "text-transform:uppercase;letter-spacing:2px;margin:0;'>"
                "Fitur Utama</p>",
                size_px=11
            )])
        ]))
        sections.append(_section(_sec("#F8FAFC", pt=10, pr=60, pb=24, pl=60), [
            _column(50, [_icon_list(left_feats,  icon_color=pc, size_px=14, gap_px=12)],
                    extra_settings=_card_col_settings(pad_v=18, pad_h=20)),
            _column(50, [_icon_list(right_feats, icon_color=pc, size_px=14, gap_px=12)],
                    extra_settings=_card_col_settings(pad_v=18, pad_h=20)),
        ]))

    # ── 4. Why Choose — brand-color band: stacked icon / label / text / button ──
    if why:
        sections.append(_section(_sec(pc, pt=36, pr=60, pb=36, pl=60), [
            _column(100, [
                _icon_widget("eicon-star", view="stacked", shape="circle",
                             primary_color="rgba(255,255,255,0.18)",
                             secondary_color="#FFFFFF", size_px=20, align="left"),
                _spacer(12),
                _text(
                    f"<p style='font-size:11px;font-weight:700;color:{pc_light};"
                    f"text-transform:uppercase;letter-spacing:2px;margin:0;'>"
                    f"Mengapa {name}?</p>",
                    size_px=11
                ),
                _spacer(8),
                _text(_paras(why, "inherit", 15, "left"), color="#FFFFFF", size_px=15),
                _spacer(12),
                _button(f"{cta_button_text} \u2192", align="left",
                        bg="#FFFFFF", text_color=pc,
                        size_px=14, pad_v=10, pad_h=24, url=contact_url),
            ])
        ]))

    # ── 5. Target User + Use Cases — cards with separate icon / heading / content
    if tu or ucs:
        cols = []

        if tu:
            cols.append(_column(50, [
                _icon_widget("eicon-person", view="stacked", shape="circle",
                             primary_color=lite, secondary_color=pc,
                             size_px=20, align="left"),
                _spacer(12),
                _text(
                    "<p style='font-size:11px;font-weight:700;color:#64748B;"
                    "text-transform:uppercase;letter-spacing:2px;margin:0;'>"
                    "Untuk Siapa?</p>",
                    size_px=11
                ),
                _spacer(8),
                _text(_paras(tu, "#475569", 15, "left"), color="#475569", size_px=15),
            ], extra_settings=_card_col_settings(pad_v=20, pad_h=22)))

        if ucs:
            cols.append(_column(50, [
                _icon_widget("eicon-menu-bar", view="stacked", shape="circle",
                             primary_color=lite, secondary_color=pc,
                             size_px=20, align="left"),
                _spacer(12),
                _text(
                    "<p style='font-size:11px;font-weight:700;color:#64748B;"
                    "text-transform:uppercase;letter-spacing:2px;margin:0;'>"
                    "Cocok Untuk</p>",
                    size_px=11
                ),
                _spacer(8),
                _icon_list(ucs, icon_color=pc,
                           icon_value="eicon-arrow-right", size_px=14, gap_px=12),
            ], extra_settings=_card_col_settings(pad_v=20, pad_h=22)))

        if len(cols) == 1:
            cols = [_column(100, cols[0]["elements"])]

        if cols:
            sections.append(_section(_sec("#FFFFFF", pt=24, pr=60, pb=32, pl=60), cols))

    return sections


# ─────────────────────────────────────────────────────────────────────────────
# ── TEMPLATE: CLARITY ────────────────────────────────────────────────────────
# Pure white, very spacious, centered hero with brand band, numbered solutions
# ─────────────────────────────────────────────────────────────────────────────

def _clarity_home(data, banner_url, stock_url, pc, contact_url=""):
    lite  = _lighten(pc, 0.90)
    brand = _disp(data.get("_brand_name", "Brand"))
    vps   = data.get("value_propositions", [])
    sections = []

    # ── 1. Hero — centered, white ─────────────────────────────────────────────
    accent_bar = (
        f"<div style='width:56px;height:4px;background:{pc};"
        f"border-radius:2px;margin:0 auto 32px;'></div>"
    )
    sections.append(_section(_sec("#FFFFFF", pt=90, pr=80, pb=70, pl=80), [
        _column(100, [
            _text(accent_bar, size_px=14),
            _heading(data.get("hero_headline", ""), tag="h1", align="center",
                     color="#0F172A", size_px=48, weight="800"),
            _spacer(16),
            _text(
                f"<p style='text-align:center;font-size:18px;color:#64748B;"
                f"line-height:1.75;max-width:680px;margin:0 auto;'>"
                f"{data.get('hero_subheadline', '')}</p>",
                color="#64748B", size_px=18
            ),
            _spacer(28),
            _button(data.get("cta_button_text", "Mulai Sekarang"),
                    align="center", bg=pc, size_px=16, pad_v=14, pad_h=40, url=contact_url),
        ])
    ]))

    # ── 2. Hero image — single banner with breathing room (stock image omitted)
    if banner_url:
        sections.append(_section(_sec("#F8FAFC", pt=40, pb=40, pr=80, pl=80),
                                 [_column(100, [_image(banner_url, "", 400)])]))

    # ── 3. Value props — "Mengapa {brand} Indonesia?" header + 3 numbered columns
    if vps:
        # Section header row — same #F8FAFC bg merges visually with card row below
        header_elements = _why_header(brand, data.get("why_intro", ""),
                                      size_px=32, weight="800", gap=10, text_px=15,
                                      max_width=560)
        sections.append(_section(_sec("#F8FAFC", pt=64, pr=80, pb=0, pl=80),
                                 [_column(100, header_elements)]))

        # 3 numbered columns — numbers at 0.40 lighten for clear visibility
        cols = []
        for i, vp in enumerate(vps[:3]):
            num_color = _lighten(pc, 0.40)
            html = (
                f"<p style='font-size:42px;font-weight:800;color:{num_color};"
                f"line-height:1;margin-bottom:14px;'>{str(i+1).zfill(2)}</p>"
                f"<h3 style='font-size:17px;font-weight:700;color:#0F172A;"
                f"margin-bottom:8px;'>{vp.get('title', '')}</h3>"
                f"<p style='font-size:13px;color:#64748B;line-height:1.75;"
                f"margin:0;'>{vp.get('description', '')}</p>"
            )
            col_extra = {
                "padding": {"unit": "px", "top": "36", "right": "28",
                            "bottom": "36", "left": "28", "isLinked": False},
            }
            if i < 2:
                col_extra["border_right_width"] = {"unit": "px", "size": 1}
                col_extra["border_color"] = "#E2E8F0"
            w = 33.34 if i == len(vps[:3]) - 1 else 33.33
            cols.append(_column(w, [_text(html)], extra_settings=col_extra))
        sections.append(_section(_sec("#F8FAFC", pt=40, pr=40, pb=64, pl=40), cols))

    # ── 4. About — centered heading + accent bar + max-width constrained body ─
    about = data.get("about_summary", "")
    if about:
        sections.append(_section(_sec("#FFFFFF", pt=72, pr=80, pb=64, pl=80), [
            _column(100, [
                _heading(f"Tentang {brand}", tag="h2", align="center",
                         color="#0F172A", size_px=32, weight="800"),
                _spacer(6),
                _text(
                    f"<div style='width:48px;height:3px;background:{pc};"
                    f"border-radius:2px;margin:0 auto 24px;'></div>",
                    size_px=14
                ),
                _text(
                    f"<div style='max-width:760px;margin:0 auto;'>"
                    + _paras(about, "#64748B", 15, "left")
                    + "</div>",
                    color="#64748B", size_px=15
                ),
            ])
        ]))

    # ── 5. Closing CTA band — light brand tint + statement + action button ────
    closing = data.get("closing_statement", "")
    if closing:
        sections.append(_section(_sec(lite, pt=56, pb=56, pr=80, pl=80), [
            _column(100, [
                _text(
                    f"<p style='text-align:center;font-size:20px;font-weight:600;"
                    f"color:#0F172A;line-height:1.75;max-width:720px;margin:0 auto;'>"
                    f"{closing}</p>",
                    color="#0F172A", size_px=20
                ),
                _spacer(24),
                _button(data.get("cta_button_text", "Mulai Sekarang"),
                        align="center", bg=pc, size_px=15, pad_v=14, pad_h=40,
                        url=contact_url),
            ])
        ]))

    return sections


def _clarity_solusi(data, banner_url, stock_url, pc, contact_url=""):
    sections = []
    lite_num = _lighten(pc, 0.40)

    # ── 1. Page header — centered h1 + max-width constrained intro ────────────
    sections.append(_section(_sec("#FFFFFF", pt=70, pr=80, pb=40, pl=80), [
        _column(100, [
            _heading(data.get("title", "Solusi"), tag="h1",
                     align="center", color="#0F172A", size_px=42, weight="800"),
            _spacer(12),
            _text(
                f"<p style='text-align:center;font-size:16px;color:#64748B;"
                f"line-height:1.75;max-width:640px;margin:0 auto;'>"
                f"{data.get('intro', '')}</p>",
                color="#64748B", size_px=16
            ),
        ])
    ]))

    # ── 2. Hero image — single banner with breathing room (stock omitted) ─────
    if banner_url:
        sections.append(_section(_sec("#F8FAFC", pt=40, pb=40, pr=80, pl=80),
                                 [_column(100, [_image(banner_url, "", 400)])]))

    # ── 3. Solution cards — accent bar framing + visible numbered cards ───────
    solutions = data.get("solutions_list", [])
    if solutions:
        half = (len(solutions) + 1) // 2
        left_widgets = []
        right_widgets = []
        accent_bar = (
            f"<div style='width:56px;height:4px;background:{pc};"
            f"border-radius:2px;margin:0 auto 0;'></div>"
        )
        for i, sol in enumerate(solutions):
            card_html = (
                f"<div style='background:#fff;border:1px solid #E2E8F0;"
                f"border-radius:10px;padding:24px;'>"
                f"<p style='font-size:32px;font-weight:800;color:{lite_num};"
                f"line-height:1;margin-bottom:10px;'>{str(i+1).zfill(2)}</p>"
                f"<h4 style='font-size:15px;font-weight:600;color:#0F172A;"
                f"margin-bottom:6px;'>{sol.get('target', '')}</h4>"
                f"<p style='font-size:13px;color:#64748B;line-height:1.75;margin:0;'>"
                f"{sol.get('benefit', '')}</p></div>"
            )
            if i < half:
                left_widgets.append(_text(card_html))
            else:
                right_widgets.append(_text(card_html))

        sections.append(_section(_sec("#F8FAFC", pt=56, pr=80, pb=0, pl=80), [
            _column(100, [_text(accent_bar)])
        ]))
        sections.append(_section(_sec("#F8FAFC", pt=32, pr=50, pb=64, pl=50), [
            _column(50, left_widgets),
            _column(50, right_widgets),
        ]))

    # ── 4. CTA band — proper widget helpers, consistent lighten value ─────────
    cta_headline    = data.get("cta_headline",    "Siap Transformasikan Infrastruktur IT Anda?")
    cta_subheadline = data.get("cta_subheadline", "Konsultasikan kebutuhan IT Anda langsung dengan tim ahli kami.")
    cta_btn_text    = data.get("cta_button_text", "Hubungi Kami Sekarang")
    lite_cta        = _lighten(pc, 0.90)
    sections.append(_section(_sec(lite_cta, pt=56, pr=80, pb=56, pl=80), [
        _column(100, [
            _heading(cta_headline, tag="h2", align="center",
                     color="#0F172A", size_px=28, weight="800"),
            _spacer(10),
            _text(
                f"<p style='text-align:center;font-size:15px;color:#475569;"
                f"line-height:1.7;max-width:560px;margin:0 auto;'>"
                f"{cta_subheadline}</p>",
                color="#475569", size_px=15
            ),
            _spacer(20),
            _button(cta_btn_text, align="center", bg=pc,
                    size_px=15, pad_v=14, pad_h=36, url=contact_url),
        ])
    ]))

    return sections


def _clarity_contact(data, pc, cf7_form_id=""):
    brand = data.get("_brand_name", "brand")
    email = f"{_email_local(data)}@ilogoindonesia.com"

    # ── Section 1: Centered header (+ injected CF7 CSS) ──────────────────────
    header_sec = _section(_sec("#FFFFFF", pt=80, pr=80, pb=40, pl=80), [
        _column(100, [
            _cf7_style_widget(pc),
            _text(
                f"<div style='width:48px;height:4px;background:{pc};"
                f"border-radius:2px;margin:0 auto 24px;'></div>",
                size_px=14
            ),
            _heading(data.get("title", "Hubungi Kami"), tag="h1",
                     align="center", color="#0F172A", size_px=42, weight="800"),
            _spacer(10),
            _heading(data.get("headline", ""), tag="h2",
                     align="center", color=pc, size_px=22, weight="600"),
        ])
    ])

    # ── CF7 shortcode — ID-based if known, title-based as safe fallback ───────
    if cf7_form_id:
        shortcode_str = f'[contact-form-7 id="{cf7_form_id}" title="Hubungi Kami"]'
    else:
        shortcode_str = '[contact-form-7 title="Hubungi Kami"]'

    # ── Info panel ────────────────────────────────────────────────────────────
    info_col = _column(40, [
        # ✅ FIX: color moved out of inline HTML, passed as widget setting
        _text(
            f"<p style='font-size:14px;line-height:1.85;margin:0;'>{data.get('cta_text', '')}</p>",
            color="rgba(255,255,255,0.82)",
            size_px=14
        ),
        _spacer(28),
        # Email
        _icon_list(
            items=[email],
            icon_value="eicon-envelope",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(12),
        # Address
        _icon_list(
            items=["AKR Tower \u2013 9th Floor, Jl. Panjang No. 5, Kebon Jeruk, Jakarta"],
            icon_value="fas fa-map-marker-alt",
            icon_library="fa-solid",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(28),
        _divider(color="rgba(255,255,255,0.2)"),
        _spacer(20),
        # ✅ FIX: color moved out of inline HTML, passed as widget setting
        _text(
            "<p style='font-size:10px;font-weight:700;"
            "text-transform:uppercase;letter-spacing:2px;margin:0;'>Sales Office</p>",
            color="rgba(255,255,255,0.5)",
            size_px=10
        ),
        _spacer(8),
        # ✅ FIX: color moved out of inline HTML, passed as widget setting
        _text(
            "<p style='font-size:13px;line-height:1.7;"
            "margin:0;'>Jl. Kebon Jeruk Raya<br>Villa Kebon Jeruk Office F1</p>",
            color="rgba(255,255,255,0.78)",
            size_px=13
        ),
    ], {
        "background_background": "classic",
        "background_color":      pc,
        "padding": {"unit": "px", "top": "48", "right": "40",
                    "bottom": "48", "left": "40", "isLinked": False},
    })

    form_col = _column(60, [
        _widget("shortcode", {"shortcode": shortcode_str})
    ], {
        "background_background": "classic",
        "background_color":      "#FFFFFF",
        "padding": {"unit": "px", "top": "48", "right": "48",
                    "bottom": "48", "left": "48", "isLinked": False},
    })

    card_sec = _section(_sec("#F8FAFC", pt=24, pr=80, pb=70, pl=80),
                        [info_col, form_col])

    return [header_sec, card_sec]


def _clarity_product(prod, banner_url, stock_url, pc, contact_url="", cta_button_text=""):
    lite  = _lighten(pc, 0.90)
    name  = prod.get("name", "Produk")
    tag_  = prod.get("tagline", "")
    desc  = prod.get("description", "")
    feats = prod.get("key_features", [])
    ucs   = prod.get("use_cases", [])
    why   = prod.get("why_choose", "")
    tu    = prod.get("target_user", "")
    sections = []

    # ── 1. Hero header — accent bar + product name + tagline ──────────────────
    accent_bar = (
        f"<div style='width:48px;height:4px;background:{pc};"
        f"border-radius:2px;margin:0 auto 24px;'></div>"
    )
    sections.append(_section(_sec("#FFFFFF", pt=80, pr=80, pb=60, pl=80), [
        _column(100, [
            _text(accent_bar, size_px=14),
            _heading(name, tag="h1", align="center",
                     color="#0F172A", size_px=42, weight="800"),
            _spacer(10),
            _text(f"<p style='text-align:center;font-size:17px;font-weight:600;"
                  f"color:{pc};'>{tag_}</p>", color=pc, size_px=17),
        ])
    ]))

    # ── 2. Hero image — single banner with breathing room (stock omitted) ─────
    if banner_url:
        sections.append(_section(_sec("#F8FAFC", pt=40, pb=40, pr=80, pl=80),
                                 [_column(100, [_image(banner_url, name, 400, fit="contain")])]))

    # ── 3. Description — max-width constrained centered block ─────────────────
    if desc:
        sections.append(_section(_sec("#FFFFFF", pt=56, pr=80, pb=48, pl=80), [
            _column(100, [
                _text(
                    f"<div style='max-width:760px;margin:0 auto;'>"
                    + _paras(desc, "#64748B", 15, "left")
                    + "</div>",
                    color="#64748B", size_px=15
                )
            ])
        ]))

    # ── 4. Fitur Utama / Cocok Untuk — accent bar framing + 60/40 columns ─────
    if feats or ucs:
        accent_bar_sm = (
            f"<div style='width:48px;height:4px;background:{pc};"
            f"border-radius:2px;margin:0 auto;'></div>"
        )
        sections.append(_section(_sec("#F8FAFC", pt=56, pr=80, pb=0, pl=80), [
            _column(100, [_text(accent_bar_sm)])
        ]))
        left = _column(60, [
            _heading("Fitur Utama", tag="h3", align="left",
                     color="#0F172A", size_px=20, weight="700"),
            _spacer(14),
            _text(_features_html(feats, pc, 14)),
        ]) if feats else None
        right = _column(40, [
            _heading("Cocok Untuk", tag="h3", align="left",
                     color="#0F172A", size_px=20, weight="700"),
            _spacer(14),
            _text(_uc_html(ucs, 13)),
        ]) if ucs else None
        cols = [c for c in [left, right] if c]
        if cols:
            sections.append(_section(_sec("#F8FAFC", pt=32, pr=60, pb=56, pl=60), cols))

    # ── 5. Why choose — full-width, max-width constrained text ────────────────
    if why:
        sections.append(_section(_sec(lite, pt=56, pr=80, pb=56, pl=80), [
            _column(100, [
                _heading("Mengapa Memilih Produk Ini?", tag="h3",
                         align="left", color="#0F172A", size_px=20),
                _spacer(10),
                _text(
                    f"<div style='max-width:760px;'>"
                    + _paras(why, "#0F172A", 15, "left")
                    + "</div>",
                    color="#0F172A", size_px=15
                ),
            ]),
        ]))

    # ── 6. Target user — max-width constrained text ───────────────────────────
    if tu:
        sections.append(_section(_sec("#FFFFFF", pt=48, pr=80, pb=56, pl=80), [
            _column(100, [
                _heading("Untuk Siapa?", tag="h3", align="left",
                         color="#0F172A", size_px=20),
                _spacer(8),
                _text(
                    f"<p style='font-size:15px;color:#64748B;line-height:1.8;"
                    f"max-width:760px;'>{tu}</p>",
                    color="#64748B", size_px=15
                ),
            ])
        ]))

    # ── 7. CTA band — only rendered when contact_url and button text exist ─────
    if contact_url and cta_button_text:
        sections.append(_section(_sec(lite, pt=56, pr=80, pb=56, pl=80), [
            _column(100, [
                _button(cta_button_text, align="center", bg=pc,
                        size_px=15, pad_v=14, pad_h=40, url=contact_url),
            ])
        ]))

    return sections


# ─────────────────────────────────────────────────────────────────────────────
# ── TEMPLATE: MOMENTUM ───────────────────────────────────────────────────────
# Brand-dark hero, energetic, infrastructure feel, 3-col icon VPs
# ─────────────────────────────────────────────────────────────────────────────

def _momentum_home(data, banner_url, stock_url, pc, contact_url=""):
    dark     = _darken(pc, 0.35)
    lite     = _lighten(pc, 0.90)   # very light brand tint for VP strip bg
    pc_light = _lighten(pc, 0.55)   # readable accent color on dark backgrounds
    brand    = _disp(data.get("_brand_name", "Brand"))
    vps      = data.get("value_propositions", [])
    sections = []

    # ── 1. Hero — dark 2-col: text LEFT (55%) | banner image RIGHT (45%) ──────
    # Single unified section — no more "image block above" + "dark text block below".
    # Distinct from Prestige (white bg, image right) and Clarity (centered, no img).
    text_col = _column(55, [
        _text(
            f"<p style='font-size:10px;font-weight:700;color:{pc_light};"
            f"text-transform:uppercase;letter-spacing:2.5px;margin:0 0 16px;'>"
            f"Network &amp; Infrastructure</p>",
            size_px=10
        ),
        _heading(data.get("hero_headline", ""), tag="h1", align="left",
                 color="#FFFFFF", size_px=44, weight="800"),
        _spacer(16),
        _widget("text-editor", {
            "editor": f"<p>{data.get('hero_subheadline', '')}</p>",
            "text_color": "rgba(255,255,255,0.78)",
            "typography_font_size": {"unit": "px", "size": 17},
            "typography_line_height": {"unit": "em", "size": 1.75},
        }),
        _spacer(28),
        _button(data.get("cta_button_text", "Jadwalkan Demo Sekarang"),
                align="left", bg=pc, text_color="#FFFFFF",
                size_px=15, pad_v=13, pad_h=30, url=contact_url),
    ])
    img_col = _column(45, [
        _image(banner_url, "Hero", 380, border_radius=12, fit="contain")
        if banner_url else _spacer(10)
    ])
    sections.append(_section(
        _sec(dark, pt=70, pr=60, pb=70, pl=60),
        [text_col, img_col]
    ))

    # ── 2. VP Strip — light brand-tint bg, 3-col icon widgets, brand top border ─
    # Elementor icon widgets (not numbers — numbers are Clarity's style).
    # FA5 Solid icons: server / lock / bolt — suitable for infra/network brands.
    # Top-border colour creates a visual "connector" from the hero above.
    vp_icons = [
        ("fas fa-server", "fa-solid"),   # reliability / infrastructure
        ("fas fa-lock",   "fa-solid"),   # security / compliance
        ("fas fa-bolt",   "fa-solid"),   # performance / speed
    ]
    if vps:
        # Section header row
        sections.append(_section(
            {
                "background_background": "classic",
                "background_color": lite,
                "border_border": "solid",
                "border_width": {
                    "unit": "px",
                    "top": "3", "right": "0", "bottom": "0", "left": "0",
                    "isLinked": False,
                },
                "border_color": pc,
                "padding": {
                    "unit": "px",
                    "top": "48", "right": "60", "bottom": "0", "left": "60",
                    "isLinked": False,
                },
            },
            [_column(100, _why_header(brand, data.get("why_intro", ""),
                                      size_px=28, weight="700", gap=6, text_px=14))]
        ))

        # 3-col icon card row
        cols = []
        for i, vp in enumerate(vps[:3]):
            icon_val, icon_lib = vp_icons[i % len(vp_icons)]
            col_extra = {
                "padding": {
                    "unit": "px",
                    "top": "28", "right": "24", "bottom": "28", "left": "24",
                    "isLinked": False,
                },
            }
            if i < 2:   # right divider on first two columns
                col_extra["border_right_width"] = {"unit": "px", "size": 1}
                col_extra["border_color"] = "#CBD5E1"
            w = 33.34 if i == len(vps[:3]) - 1 else 33.33
            cols.append(_column(w, [
                _icon_widget(
                    icon_val, library=icon_lib,
                    view="stacked", shape="circle",
                    primary_color=pc, secondary_color="#FFFFFF",
                    size_px=20, align="center",
                ),
                _spacer(14),
                _heading(vp.get("title", ""), tag="h3", align="center",
                         color="#0F172A", size_px=15, weight="700"),
                _spacer(6),
                _text(
                    f"<p style='font-size:13px;color:#64748B;"
                    f"line-height:1.7;text-align:center;'>"
                    f"{vp.get('description', '')}</p>",
                    color="#64748B", size_px=13
                ),
            ], extra_settings=col_extra))

        sections.append(_section(
            {
                "background_background": "classic",
                "background_color": lite,
                "padding": {
                    "unit": "px",
                    "top": "20", "right": "40", "bottom": "52", "left": "40",
                    "isLinked": False,
                },
            },
            cols
        ))

    # ── 3. About — 2-col: text LEFT (55%), stock image RIGHT (45%) ────────────
    # The stock_url is now integrated here instead of its own orphaned section.
    # Column order is reversed vs Prestige (which is img-left, text-right),
    # giving Momentum a different visual rhythm while using the same concept.
    about = data.get("about_summary", "")
    if about:
        about_txt_col = _column(50, [
            _text(
                f"<p style='font-size:10px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2px;margin:0 0 12px;'>"
                f"Tentang {brand}</p>",
                size_px=10
            ),
            _heading(
                data.get("title", f"Tentang {brand}"),
                tag="h3", align="left",
                color="#0F172A", size_px=26, weight="700"
            ),
            _spacer(10),
            _text(
                f"<div style='width:36px;height:3px;background:{pc};"
                f"border-radius:2px;margin-bottom:18px;'></div>",
                size_px=14
            ),
            _text(_paras(about, "#475569", 15, "left"), color="#475569", size_px=15),
        ])
        about_img_col = _column(50, [
            _image(stock_url, f"Tentang {brand}", 380, border_radius=12)
            if stock_url else _spacer(10)
        ])
        sections.append(_section(
            {**_sec("#FFFFFF", pt=64, pr=60, pb=64, pl=60), "content_position": "middle"},
            [about_txt_col, about_img_col]
        ))

    # ── 4. Closing CTA — dark strip with white button (was: text-only) ────────
    closing = data.get("closing_statement", "")
    if closing:
        sections.append(_section(_sec(dark, pt=52, pr=60, pb=52, pl=60), [
            _column(100, [
                _heading(closing, tag="p", align="center",
                         color="#FFFFFF", size_px=17, weight="400"),
                _spacer(20),
                _widget("button", {
                    "text": data.get("cta_button_text", "Jadwalkan Demo Sekarang"),
                    "align": "center",
                    "background_color": "#FFFFFF",
                    "button_text_color": pc,
                    "border_radius": {
                        "unit": "px",
                        "top": "8", "right": "8", "bottom": "8", "left": "8",
                        "isLinked": True,
                    },
                    "typography_font_size": {"unit": "px", "size": 15},
                    "typography_font_weight": "700",
                    "padding": {
                        "unit": "px",
                        "top": "13", "right": "32", "bottom": "13", "left": "32",
                        "isLinked": False,
                    },
                    **({
                        "link": {
                            "url": contact_url,
                            "is_external": False,
                            "nofollow": False,
                        }
                    } if contact_url else {}),
                }),
            ])
        ]))

    return sections


def _momentum_solusi(data, banner_url, stock_url, pc, contact_url=""):
    # stock_url intentionally unused — see note 2 above
    dark     = _darken(pc, 0.35)
    lite     = _lighten(pc, 0.90)
    pc_light = _lighten(pc, 0.55)
    sections = []
 
    # ── 1. Hero — dark 2-col: title+intro LEFT (55%), banner image RIGHT (45%) ─
    # Mirrors the homepage hero — Momentum's signature opening on every page.
    text_col = _column(55, [
        _text(
            f"<p style='font-size:10px;font-weight:700;color:{pc_light};"
            f"text-transform:uppercase;letter-spacing:2.5px;margin:0 0 16px;'>"
            f"Solusi</p>",
            size_px=10
        ),
        _heading(data.get("title", "Solusi Kami"), tag="h1", align="left",
                 color="#FFFFFF", size_px=40, weight="800"),
        _spacer(16),
        _widget("text-editor", {
            "editor": f"<p>{data.get('intro', '')}</p>",
            "text_color": "rgba(255,255,255,0.78)",
            "typography_font_size": {"unit": "px", "size": 16},
            "typography_line_height": {"unit": "em", "size": 1.75},
        }),
    ])
    img_col = _column(45, [
        _image(banner_url, "Solusi", 380, border_radius=12, fit="contain")
        if banner_url else _spacer(10)
    ])
    sections.append(_section(
        _sec(dark, pt=70, pr=60, pb=70, pl=60),
        [text_col, img_col]
    ))
 
    # ── 2. Intro pivot — thin brand-tint band with top border ─────────────────
    # Same visual connector as the VP strip on the homepage.
    sections.append(_section(
        {
            "background_background": "classic",
            "background_color": lite,
            "border_border": "solid",
            "border_width": {
                "unit": "px",
                "top": "3", "right": "0", "bottom": "0", "left": "0",
                "isLinked": False,
            },
            "border_color": pc,
            "padding": {
                "unit": "px",
                "top": "40", "right": "60", "bottom": "20", "left": "60",
                "isLinked": False,
            },
        },
        [_column(100, [
            _text(
                f"<p style='font-size:10px;font-weight:700;color:{pc};"
                f"text-transform:uppercase;letter-spacing:2px;text-align:center;"
                f"margin:0 0 10px;'>Implementasi &amp; Industri</p>",
                size_px=10
            ),
            _heading(data.get("section_heading", ""), tag="h2",
                     align="center", color="#0F172A", size_px=26, weight="700"),
        ])]
    ))
 
    # ── 3. Solution cards — symmetric 2-col rows, left-border brand accent ─────
    # Row-by-row pairing (same logic as _prestige_solusi) fixes the broken
    # 65/35 i%3 distribution.
    # Card identity: 4px left brand border, radius on right corners only →
    # "indented list entry" feel, distinct from Prestige (top border) and
    # Clarity (numbered boxes in raw HTML).
    sol_icons = [
        ("fas fa-building",   "fa-solid"),   # banking / enterprise sector
        ("fas fa-shield-alt", "fa-solid"),   # security / compliance
        ("fas fa-cogs",       "fa-solid"),   # operations / automation
        ("fas fa-chart-line", "fa-solid"),   # risk / analytics
        ("fas fa-link",       "fa-solid"),   # connectivity / integration
        ("fas fa-file-alt",   "fa-solid"),   # audit / documentation
    ]
    solutions = data.get("solutions_list", [])
    if solutions:
        icon_lite = _lighten(pc, 0.88)   # light tint bg for icon circle
        indexed   = list(enumerate(solutions))
        rows      = [indexed[i:i + 2] for i in range(0, len(indexed), 2)]
        for r_idx, row in enumerate(rows):
            is_first = r_idx == 0
            is_last  = r_idx == len(rows) - 1
            pt = 24 if is_first else 12
            pb = 32 if is_last  else 12
            cols = []
            for i_abs, sol in row:
                icon_val, icon_lib = sol_icons[i_abs % len(sol_icons)]
                cols.append(_column(50, [
                    _icon_widget(
                        icon_val, library=icon_lib,
                        view="stacked", shape="circle",
                        primary_color=icon_lite,
                        secondary_color=pc,
                        size_px=18, align="left",
                    ),
                    _spacer(12),
                    _heading(sol.get("target", ""), tag="h3", align="left",
                             color="#0F172A", size_px=15, weight="700"),
                    _spacer(6),
                    _text(
                        f"<p style='font-size:13px;line-height:1.75;'>"
                        f"{sol.get('benefit', '')}</p>",
                        color="#475569", size_px=13
                    ),
                ], extra_settings={
                    "background_background": "classic",
                    "background_color":      "#FFFFFF",
                    "border_border":         "solid",
                    "border_width": {
                        "top": "1", "right": "1",
                        "bottom": "1", "left": "4",
                        "isLinked": False, "unit": "px",
                    },
                    "border_color": pc,
                    "border_radius": {
                        "top": "0", "right": "8",
                        "bottom": "8", "left": "0",
                        "isLinked": False, "unit": "px",
                    },
                    "padding": {
                        "top": "20", "right": "22",
                        "bottom": "20", "left": "20",
                        "isLinked": False, "unit": "px",
                    },
                }))
            if len(cols) == 1:   # odd number of solutions — pad the last row
                cols.append(_column(50, [_spacer(10)]))
            sections.append(
                _section(_sec("#F8FAFC", pt=pt, pr=50, pb=pb, pl=50), cols)
            )
 
    # ── 4. CTA band — proper _heading() widgets, white button ─────────────────
    cta_headline    = data.get("cta_headline",    "Siap Transformasikan Infrastruktur IT Anda?")
    cta_subheadline = data.get("cta_subheadline", "Konsultasikan kebutuhan IT Anda langsung dengan tim ahli kami.")
    cta_btn_text    = data.get("cta_button_text", "Hubungi Kami Sekarang")
    sections.append(_section(_sec(dark, pt=44, pr=60, pb=52, pl=60), [
        _column(100, [
            _heading(cta_headline, tag="h2", align="center",
                     color="#FFFFFF", size_px=28, weight="700"),
            _spacer(8),
            _heading(cta_subheadline, tag="p", align="center",
                     color="#FFFFFF", size_px=15, weight="400"),
            _spacer(24),
            _widget("button", {
                "text":                   cta_btn_text,
                "align":                  "center",
                "background_color":       "#FFFFFF",
                "button_text_color":      pc,
                "border_radius":          {"unit": "px", "top": "8", "right": "8",
                                           "bottom": "8", "left": "8", "isLinked": True},
                "typography_font_size":   {"unit": "px", "size": 15},
                "typography_font_weight": "700",
                "padding":                {"unit": "px", "top": "14", "right": "36",
                                           "bottom": "14", "left": "36", "isLinked": False},
                **({
                    "link": {"url": contact_url, "is_external": False, "nofollow": False}
                } if contact_url else {}),
            }),
        ])
    ]))
 
    return sections


def _momentum_contact(data, pc, cf7_form_id=""):
    dark  = _darken(pc, 0.35)
    light = _lighten(pc, 0.55)
    brand = data.get("_brand_name", "brand")
    email = f"{_email_local(data)}@ilogoindonesia.com"

    # ── Section 1: Dark energetic header (+ injected CF7 CSS) ────────────────
    header_sec = _section({**_sec(dark, pt=48, pr=80, pb=48, pl=80)}, [
        _column(100, [
            _heading(data.get("title", "Hubungi Kami"), tag="h1",
                     align="center", color="#FFFFFF", size_px=42, weight="700"),
            _spacer(10),
            _heading(data.get("headline", ""), tag="h2",
                     align="center", color=light, size_px=22, weight="600"),
        ])
    ])

    # ── CF7 shortcode — ID-based if known, title-based as safe fallback ───────
    if cf7_form_id:
        shortcode_str = f'[contact-form-7 id="{cf7_form_id}" title="Hubungi Kami"]'
    else:
        shortcode_str = '[contact-form-7 title="Hubungi Kami"]'

    # ── Info panel — Prestige-native widget stack ─────────────────────────────
    info_col = _column(40, [
        # CTA text — text-editor widget, matches Prestige product section body pattern
        _widget("text-editor", {
            "editor": f"<p>{data.get('cta_text', '')}</p>",
            "text_color": "rgba(255,255,255,0.82)",
            "typography_font_size": {"unit": "px", "size": 14},
            "typography_line_height": {"unit": "em", "size": 1.85},
        }),
        _spacer(28),
        # Email — eicon-envelope (mapped to Font Awesome, see _EICON_TO_FA)
        _icon_list(
            items=[email],
            icon_value="eicon-envelope",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(12),
        # Address — Font Awesome 5 Solid map marker (bundled with Elementor)
        _icon_list(
            items=["AKR Tower \u2013 9th Floor, Jl. Panjang No. 5, Kebon Jeruk, Jakarta"],
            icon_value="fas fa-map-marker-alt",
            icon_library="fa-solid",
            icon_color="rgba(255,255,255,0.6)",
            text_color="#FFFFFF",
            size_px=14,
            gap_px=12,
        ),
        _spacer(28),
        # Divider
        _divider(color="rgba(255,255,255,0.2)"),
        _spacer(20),
        # Sales Office label — same uppercase pattern as Prestige product section labels
        _widget("text-editor", {
            "editor": "<p>Sales Office</p>",
            "text_color": "rgba(255,255,255,0.5)",
            "typography_font_size": {"unit": "px", "size": 10},
            "typography_font_weight": "700",
            "typography_text_transform": "uppercase",
            "typography_letter_spacing": {"unit": "px", "size": 2},
        }),
        _spacer(8),
        # Sales Office address
        _widget("text-editor", {
            "editor": "<p>Jl. Kebon Jeruk Raya<br>Villa Kebon Jeruk Office F1</p>",
            "text_color": "rgba(255,255,255,0.78)",
            "typography_font_size": {"unit": "px", "size": 13},
            "typography_line_height": {"unit": "em", "size": 1.7},
        }),
    ], {
        "background_background": "classic",
        "background_color":      dark,
        "padding": {"unit": "px", "top": "48", "right": "40",
                    "bottom": "48", "left": "40", "isLinked": False},
    })

    form_col = _column(60, [
        _cf7_style_widget(pc),
        _widget("shortcode", {"shortcode": shortcode_str})
    ], {
        "background_background": "classic",
        "background_color":      "#FFFFFF",
        "padding": {"unit": "px", "top": "48", "right": "48",
                    "bottom": "48", "left": "48", "isLinked": False},
    })

    card_sec = _section(_sec("#F8FAFC", pt=30, pr=80, pb=70, pl=80),
                        [info_col, form_col])

    return [header_sec, card_sec]


def _momentum_product(prod, banner_url, stock_url, pc, contact_url="", cta_button_text=""):
    # stock_url intentionally unused — no meaningful place on a single product page
    dark      = _darken(pc, 0.35)
    lite      = _lighten(pc, 0.90)   # very light brand tint for section backgrounds
    icon_lite = _lighten(pc, 0.88)   # slightly darker tint for icon circle fills
    pc_light  = _lighten(pc, 0.55)   # readable accent colour on dark backgrounds
    name  = prod.get("name",         "Produk")
    tag_  = prod.get("tagline",      "")
    desc  = prod.get("description",  "")
    feats = prod.get("key_features", [])
    ucs   = prod.get("use_cases",    [])
    why   = prod.get("why_choose",   "")
    tu    = prod.get("target_user",  "")
    sections = []
 
    # ── 1. Hero — dark 2-col: label + name + tagline + button LEFT, banner RIGHT ─
    # Consistent with the homepage and solusi hero language.
    text_col = _column(55, [
        _text(
            f"<p style='font-size:10px;font-weight:700;color:{pc_light};"
            f"text-transform:uppercase;letter-spacing:2.5px;margin:0 0 16px;'>"
            f"{prod.get('featured_label', '')}</p>",
            size_px=10
        ),
        _heading(name, tag="h1", align="left",
                 color="#FFFFFF", size_px=40, weight="800"),
        _spacer(10),
        _text(
            f"<p style='font-size:16px;font-weight:600;color:{pc_light};"
            f"line-height:1.5;'>{tag_}</p>",
            color=pc_light, size_px=16
        ),
        _spacer(24),
        _button(f"{cta_button_text} \u2192", align="left",
                bg=pc, text_color="#FFFFFF",
                size_px=14, pad_v=11, pad_h=24, url=contact_url),
    ])
    img_col = _column(45, [
        _image(banner_url, name, 360, border_radius=12, fit="contain")
        if banner_url else _spacer(10)
    ])
    sections.append(_section(
        _sec(dark, pt=70, pr=60, pb=70, pl=60),
        [text_col, img_col]
    ))
 
    # ── 2. Description — white, full-width ────────────────────────────────────
    if desc:
        sections.append(_section(_sec("#FFFFFF", pt=48, pr=60, pb=40, pl=60), [
            _column(100, [
                _text(_paras(desc, "#475569", 15, "left"), color="#475569", size_px=15)
            ])
        ]))
 
    # ── 3. Features + Use Cases — icon-list widgets, brand-tint bg ───────────
    # _icon_list() replaces _features_html() and _uc_html() raw HTML.
    # Brand top-border ties the strip visually to the VP/pivot sections
    # on the homepage and solusi page.
    if feats or ucs:
        feat_section_settings = {
            "background_background": "classic",
            "background_color": lite,
            "border_border": "solid",
            "border_width": {
                "unit": "px",
                "top": "3", "right": "0", "bottom": "0", "left": "0",
                "isLinked": False,
            },
            "border_color": pc,
            "padding": {
                "unit": "px",
                "top": "40", "right": "60", "bottom": "40", "left": "60",
                "isLinked": False,
            },
        }
        left = _column(60, [
            _heading("Fitur Utama", tag="h3", align="left",
                     color="#0F172A", size_px=18, weight="700"),
            _spacer(16),
            _icon_list(feats, icon_color=pc,
                       icon_value="eicon-check-circle",
                       text_color="#374151", size_px=14, gap_px=12),
        ]) if feats else None
        right = _column(40, [
            _heading("Digunakan Untuk", tag="h3", align="left",
                     color="#0F172A", size_px=18, weight="700"),
            _spacer(16),
            _icon_list(ucs, icon_color=pc,
                       icon_value="eicon-arrow-right",
                       text_color="#374151", size_px=13, gap_px=10),
        ]) if ucs else None
        cols = [c for c in [left, right] if c]
        if cols:
            sections.append(_section(feat_section_settings, cols))
 
    # ── 4. "Mengapa" — brand dark bg (fixes hardcoded #1E293B), demo btn added ─
    if why:
        sections.append(_section(_sec(dark, pt=44, pr=60, pb=44, pl=60), [
            _column(100, [
                _widget("text-editor", {
                    "editor": f"<p>Mengapa {name}?</p>",
                    "text_color": pc_light,
                    "typography_font_size": {"unit": "px", "size": 10},
                    "typography_font_weight": "700",
                    "typography_text_transform": "uppercase",
                    "typography_letter_spacing": {"unit": "px", "size": 2},
                }),
                _heading(f"Mengapa Memilih {name}?", tag="h3", align="left",
                         color="#FFFFFF", size_px=20, weight="700"),
                _spacer(12),
                _widget("text-editor", {
                    "editor": f"<p>{why}</p>",
                    "text_color": "rgba(255,255,255,0.85)",
                    "typography_font_size": {"unit": "px", "size": 15},
                    "typography_line_height": {"unit": "em", "size": 1.8},
                }),
                _spacer(16),
                _button(f"{cta_button_text} \u2192", align="left",
                        bg="#FFFFFF", text_color=pc,
                        size_px=14, pad_v=10, pad_h=24, url=contact_url),
            ])
        ]))
 
    # ── 5. "Untuk Siapa" — white, icon widget as visual anchor ───────────────
    if tu:
        sections.append(_section(_sec("#FFFFFF", pt=44, pr=60, pb=48, pl=60), [
            _column(100, [
                _icon_widget("eicon-person", view="stacked", shape="circle",
                             primary_color=icon_lite, secondary_color=pc,
                             size_px=20, align="left"),
                _spacer(12),
                _heading("Untuk Siapa?", tag="h3", align="left",
                         color="#0F172A", size_px=18, weight="700"),
                _spacer(8),
                _text(
                    f"<p style='font-size:15px;color:#475569;line-height:1.8;'>{tu}</p>",
                    color="#475569", size_px=15
                ),
            ])
        ]))
 
    # ── 6. CTA band — new, was entirely missing in original ───────────────────
    sections.append(_section(_sec(dark, pt=44, pr=60, pb=52, pl=60), [
        _column(100, [
            _heading(f"Siap Mengimplementasikan {name}?", tag="h2",
                     align="center", color="#FFFFFF", size_px=26, weight="700"),
            _spacer(8),
            _heading("Jadwalkan sesi konsultasi dengan tim ahli kami.",
                     tag="p", align="center", color="#FFFFFF", size_px=15, weight="400"),
            _spacer(22),
            _widget("button", {
                "text":                   "Hubungi Kami Sekarang",
                "align":                  "center",
                "background_color":       "#FFFFFF",
                "button_text_color":      pc,
                "border_radius":          {"unit": "px", "top": "8", "right": "8",
                                           "bottom": "8", "left": "8", "isLinked": True},
                "typography_font_size":   {"unit": "px", "size": 15},
                "typography_font_weight": "700",
                "padding":                {"unit": "px", "top": "13", "right": "32",
                                           "bottom": "13", "left": "32", "isLinked": False},
                **({
                    "link": {"url": contact_url, "is_external": False, "nofollow": False}
                } if contact_url else {}),
            }),
        ])
    ]))
 
    return sections


# ─────────────────────────────────────────────────────────────────────────────
# Shared produk index builder
# ─────────────────────────────────────────────────────────────────────────────

def _produk_index_sections(data, banner_url, stock_url, pc, t, product_images=None):
    """product_images: {slug: image_url} → shown on each product card."""
    product_images = product_images or {}
    dark = _darken(pc, 0.35)

    if t == "prestige":
        hero_bg   = _sec("#FFFFFF", pt=80, pr=60, pb=60, pl=60)
        h_color   = "#0F172A"
        sub_color = "#475569"
        sub_align = "left"
    elif t == "clarity":
        hero_bg   = _sec("#FFFFFF", pt=90, pr=80, pb=60, pl=80)
        h_color   = "#0F172A"
        sub_color = "#64748B"
        sub_align = "center"
    else:
        hero_bg   = {**_sec(dark, pt=80, pr=80, pb=60, pl=80)}
        h_color   = "#FFFFFF"
        sub_color = "rgba(255,255,255,0.82)"
        sub_align = "center"

    h_align = "left" if t == "prestige" else "center"

    sections = [
        _section(hero_bg, [_column(100, [
            _heading(data.get("intro_page_title", "Produk & Solusi Kami"),
                     tag="h1", align=h_align, color=h_color,
                     size_px=42, weight="700"),
            _spacer(12),
            _text(
                f"<p style='text-align:{sub_align};font-size:16px;"
                f"color:{sub_color};line-height:1.75;'>"
                f"{data.get('intro_page_description', '')}</p>",
                color=sub_color, size_px=16
            ),
        ])])
    ]

    if banner_url:
        sections.append(_section(_sec("#F8FAFC", pt=0, pb=0, pr=60, pl=60),
                                 [_column(100, [_image(banner_url, "", 340)])]))
    if stock_url:
        sections.append(_section(_sec("#F8FAFC", pt=16, pb=0, pr=60, pl=60),
                                 [_column(100, [_image(stock_url, "", 290)])]))

    prod_list = data.get("products_list", [])
    pairs     = [prod_list[i:i+2] for i in range(0, len(prod_list), 2)]

    for pair in pairs:
        row_cols = []
        for prod in pair:
            name    = prod.get("name", "")
            slug    = prod.get("slug", "")
            tagline = prod.get("tagline", "")
            link    = f"{slug}/" if slug else "#"

            arrow  = "&#8594;"   # →
            img_url = product_images.get(slug, "")
            img_html = (
                f"<img src='{img_url}' alt='{name}' style='width:100%;height:180px;"
                f"object-fit:contain;display:block;margin:0 0 16px;border-radius:8px;'>"
                if img_url else ""
            )
            card_html = (
                f"<div style='border-top:3px solid {pc};"
                f"border-radius:10px;background:#FFFFFF;"
                f"border:1px solid #E2E8F0;padding:24px;height:100%;box-sizing:border-box;'>"
                f"{img_html}"
                f"<h3 style='font-size:17px;font-weight:700;color:#0F172A;"
                f"margin:0 0 6px;'>{name}</h3>"
                f"<p style='font-size:13px;color:{pc};font-weight:600;"
                f"font-style:italic;margin:0 0 16px;line-height:1.6;'>{tagline}</p>"
                f"<a href='{link}' style='display:inline-flex;align-items:center;gap:6px;"
                f"font-size:13px;font-weight:600;color:{pc};text-decoration:none;'>"
                f"Lihat Detail {arrow}</a>"
                f"</div>"
            )

            col_s = {
                "padding": {"unit": "px", "top": "0", "right": "0",
                            "bottom": "0", "left": "0", "isLinked": False},
            }
            row_cols.append(_column(50, [_text(card_html)], col_s))

        # Pad to even columns
        if len(row_cols) == 1:
            row_cols.append(_column(50, [_spacer(1)]))

        sections.append(_section(
            _sec("#F8FAFC", pt=16, pr=60, pb=0, pl=60), row_cols
        ))

    sections.append(_section(
        _sec("#F8FAFC", pt=8, pb=48, pr=60, pl=60),
        [_column(100, [_spacer(1)])]
    ))

    return sections




# ─────────────────────────────────────────────────────────────────────────────
# CATALOG MODE — Catalog Overview & Category Page builders
# ─────────────────────────────────────────────────────────────────────────────

import re as _re


def _cat_slug(name: str) -> str:
    """Konversi nama kategori ke URL slug. Contoh: 'Mesh WiFi' → 'mesh-wifi'."""
    return _re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


# ─────────────────────────────────────────────────────────────────────────────
# CATALOG OVERVIEW — halaman /produk/
# Menampilkan daftar semua kategori sebagai card besar, masing-masing berisi
# nama kategori, jumlah produk, dan list nama produk.
# ─────────────────────────────────────────────────────────────────────────────

def _catalog_overview_sections(catalog_groups: dict, brand: str,
                                banner_url: str, stock_url: str,
                                pc: str, t: str) -> list:
    """
    Bangun Elementor sections untuk halaman overview katalog.

    catalog_groups: dict {category_name: [prod_data, ...]}
    brand         : nama brand (lowercase)
    pc            : primary color hex
    t             : template name ("prestige" | "clarity" | "momentum")
    """
    dark  = _darken(pc, 0.35)
    light = _lighten(pc, 0.88)

    # ── Hero styling per template ─────────────────────────────────────────────
    if t == "prestige":
        hero_bg   = _sec("#FFFFFF", pt=80, pr=60, pb=60, pl=60)
        h_color   = "#0F172A"
        sub_color = "#475569"
        h_align   = "left"
        card_bg   = "#FFFFFF"
    elif t == "clarity":
        hero_bg   = _sec("#FFFFFF", pt=90, pr=80, pb=60, pl=80)
        h_color   = "#0F172A"
        sub_color = "#64748B"
        h_align   = "center"
        card_bg   = "#FFFFFF"
    else:  # momentum
        hero_bg   = _sec(dark, pt=80, pr=80, pb=60, pl=80)
        h_color   = "#FFFFFF"
        sub_color = "rgba(255,255,255,0.82)"
        h_align   = "center"
        card_bg   = "#FFFFFF"

    total_products = sum(len(v) for v in catalog_groups.values())

    sections = [
        _section(hero_bg, [_column(100, [
            _heading(
                f"Produk & Katalog {_disp(brand)} Indonesia",
                tag="h1", align=h_align, color=h_color, size_px=40, weight="700"
            ),
            _spacer(12),
            _text(
                f"<p style='text-align:{h_align};font-size:16px;"
                f"color:{sub_color};line-height:1.75;'>"
                f"{len(catalog_groups)} kategori produk · {total_products} produk tersedia</p>",
                color=sub_color, size_px=16
            ),
        ])])
    ]

    if banner_url:
        sections.append(_section(
            _sec("#F8FAFC", pt=0, pb=0, pr=60, pl=60),
            [_column(100, [_image(banner_url, "", 300)])]
        ))

    # ── Category cards (2-col grid) ───────────────────────────────────────────
    cat_items = list(catalog_groups.items())
    pairs = [cat_items[i:i+2] for i in range(0, len(cat_items), 2)]

    for pair in pairs:
        row_cols = []
        for cat_name, prods in pair:
            prod_count = len(prods)
            prod_names_html = "".join(
                f"<div style='display:flex;align-items:center;gap:8px;"
                f"padding:6px 0;border-bottom:1px solid #F1F5F9;'>"
                f"<span style='color:{pc};font-weight:700;font-size:13px;'>&#10003;</span>"
                f"<span style='font-size:13px;color:#374151;'>{p.get('name','')}</span>"
                f"</div>"
                for p in prods[:8]  # max 8 product names shown
            )
            more_text = (
                f"<p style='font-size:11px;color:#94A3B8;margin-top:6px;'>"
                f"+{prod_count - 8} produk lainnya</p>"
            ) if prod_count > 8 else ""

            card_html = (
                f"<div style='border-top:4px solid {pc};"
                f"border-radius:12px;overflow:hidden;background:{card_bg};'>"
                f"<div style='padding:24px 24px 8px;'>"
                f"<h3 style='font-size:20px;font-weight:700;color:#0F172A;"
                f"margin:0 0 4px;'>{cat_name}</h3>"
                f"<p style='font-size:13px;font-weight:600;color:{pc};"
                f"margin:0 0 16px;'>{prod_count} Produk</p>"
                f"</div>"
                f"<div style='padding:0 24px 24px;'>"
                + prod_names_html
                + more_text
                + "</div></div>"
            )

            col_s = {
                "background_background": "classic",
                "background_color": card_bg,
                "border_border": "solid",
                "border_width": {"unit": "px", "top": "1", "right": "1",
                                 "bottom": "1", "left": "1", "isLinked": True},
                "border_color": "#E2E8F0",
                "border_radius": {"unit": "px", "top": "12", "right": "12",
                                  "bottom": "12", "left": "12", "isLinked": True},
                "box_shadow_box_shadow_type": "yes",
                "box_shadow_box_shadow": {
                    "horizontal": 0, "vertical": 4, "blur": 20,
                    "spread": 0, "color": "rgba(0,0,0,0.07)",
                },
                "padding": {"unit": "px", "top": "0", "right": "0",
                            "bottom": "0", "left": "0", "isLinked": False},
            }
            row_cols.append(_column(50, [_text(card_html)], col_s))

        if len(row_cols) == 1:
            row_cols.append(_column(50, [_spacer(1)]))

        sections.append(_section(_sec("#F8FAFC", pt=16, pr=60, pb=0, pl=60), row_cols))

    sections.append(_section(_sec("#F8FAFC", pt=16, pb=48, pr=60, pl=60),
                              [_column(100, [_spacer(1)])]))
    return sections


def build_catalog_overview(catalog_groups: dict, brand: str = "",
                            banner_url: str = "", stock_url: str = "",
                            primary_color: str = "#1E7E34",
                            template: str = "prestige") -> str:
    """
    Entry point: bangun Elementor JSON untuk halaman /produk/ (catalog overview).

    catalog_groups: dict {category_name: [prod_data, ...]}
    """
    t = _t(template)
    sections = _catalog_overview_sections(
        catalog_groups, brand, banner_url, stock_url, primary_color, t
    )
    return _to_json(sections)


# ─────────────────────────────────────────────────────────────────────────────
# CATALOG CATEGORY PAGE — halaman /produk/{kategori}/
# Menampilkan semua produk dalam satu kategori secara detail.
# Karena tidak ada halaman individual per produk, setiap card harus kaya.
# Layout: hero kategori → panel produk full-width (gambar kiri, info kanan)
# ─────────────────────────────────────────────────────────────────────────────

def _catalog_category_sections(category_name: str, products: list,
                                product_visuals: list,
                                pc: str, t: str,
                                contact_url: str = "",
                                brand_name: str = "") -> list:
    """
    Compact catalog card grid — 2 kolom, card ringkas per produk.
    Tidak ada full description/use_cases/why_choose — hanya visual,
    nama, tagline, specs pills, dan 3 key features.
    """
    dark  = _darken(pc, 0.35)
    light = _lighten(pc, 0.88)

    if t == "prestige":
        hero_bg   = _sec("#FFFFFF", pt=70, pr=60, pb=50, pl=60)
        h_color   = "#0F172A"
        sub_color = "#475569"
        h_align   = "left"
        grid_bg   = "#F8FAFC"
    elif t == "clarity":
        hero_bg   = _sec("#FFFFFF", pt=80, pr=80, pb=50, pl=80)
        h_color   = "#0F172A"
        sub_color = "#64748B"
        h_align   = "center"
        grid_bg   = "#F8FAFC"
    else:  # momentum
        hero_bg   = _sec(dark, pt=70, pr=80, pb=50, pl=80)
        h_color   = "#FFFFFF"
        sub_color = "rgba(255,255,255,0.82)"
        h_align   = "center"
        grid_bg   = "#F1F5F9"

    prod_count = len(products)
    sections = [
        _section(hero_bg, [_column(100, [
            _heading(category_name, tag="h1", align=h_align,
                     color=h_color, size_px=40, weight="700"),
            _spacer(10),
            _text(
                f"<p style=\'text-align:{h_align};font-size:16px;"
                f"color:{sub_color};line-height:1.75;\'>"
                f"{prod_count} produk tersedia dalam kategori ini</p>",
                color=sub_color, size_px=16
            ),
        ])])
    ]

    # ── 2-kolom card grid (layout 3-kolom: card | gap | card) ──────────────────
    #
    # Mengapa 3 kolom, bukan 2 kolom + section gap?
    # Dalam Elementor Free, 2 kolom selalu total 100% — tidak bisa mengatur lebar
    # tiap card secara independen sambil tetap punya ruang tengah yang bebas.
    # Dengan kolom tengah kosong (GAP_W %), user bisa:
    #   • Drag kolom tengah untuk memperlebar/mempersempit jarak antar card
    #   • Drag kolom card kiri/kanan untuk asimetris (misal 40% | 6% | 54%)
    #   • Semua tetap presisi: CARD_W + GAP_W + CARD_W = 100
    #
    CARD_W = 47   # % lebar setiap kolom card
    GAP_W  = 6    # % lebar kolom tengah kosong (= jarak antar card)
    #               47 + 6 + 47 = 100 ✓

    pairs     = [products[i:i+2]         for i in range(0, len(products),         2)]
    vis_pairs = [product_visuals[i:i+2]  for i in range(0, len(product_visuals),  2)]

    for row_idx, pair in enumerate(pairs):
        vis_pair  = vis_pairs[row_idx] if row_idx < len(vis_pairs) else []
        card_cols = []   # max 2 card columns per row

        for prod_idx, prod in enumerate(pair):
            name      = prod.get("name", "")
            tagline   = prod.get("tagline", "")
            feats     = prod.get("key_features", [])[:3]
            key_specs = prod.get("key_specs") or []
            if not key_specs:
                raw_f = prod.get("key_features", [])[:3]
                key_specs = [f.split("\u2014")[0].split(":")[0].strip()[:35] for f in raw_f]

            visuals     = vis_pair[prod_idx] if prod_idx < len(vis_pair) else {}
            prod_banner = visuals.get("banner_url", "")

            # ── Build widget stack (each element independently editable) ──────
            widgets = []

            # 1. Product image — native Elementor image widget
            if prod_banner:
                widgets.append(_image(prod_banner, alt=name, height_px=190, border_radius=10))
                widgets.append(_spacer(12))

            # 2. Product name — native heading widget
            widgets.append(_heading(name, tag="h3", align="left",
                                    color="#0F172A", size_px=17, weight="700"))

            # 3. Tagline — text widget (italic + brand color, small)
            if tagline:
                widgets.append(_text(
                    f"<p style='font-size:13px;font-weight:600;color:{pc};"
                    f"font-style:italic;margin:0;'>{tagline}</p>",
                    color=pc, size_px=13
                ))
                widgets.append(_spacer(10))

            # 4. Spec highlights — native icon-list widget (fully editable in Elementor panel)
            #    Setiap spec adalah item terpisah — klik item di panel untuk edit langsung,
            #    tanpa harus masuk mode Kode.
            #    Ikon eicon-check-circle-o membedakan visual dari key-features (eicon-check).
            #    text_color=pc (brand color) agar scan cepat membedakan spec vs fitur.
            if key_specs:
                widgets.append(_icon_list(
                    items=key_specs[:4],
                    icon_color=pc,
                    icon_value="eicon-check-circle-o",
                    text_color=pc,
                    size_px=12,
                    gap_px=5,
                ))
                widgets.append(_spacer(6))
                widgets.append(_divider("#E2E8F0"))  # pemisah tipis antara specs & features
                widgets.append(_spacer(6))

            # 5. Key features — native icon-list widget (fully editable in Elementor)
            if feats:
                widgets.append(_icon_list(
                    items=feats,
                    icon_color=pc,
                    icon_value="eicon-check",
                    text_color="#374151",
                    size_px=13,
                    gap_px=7,
                ))

            col_s = {
                "background_background": "classic",
                "background_color": "#FFFFFF",
                "border_border": "solid",
                "border_width": {"unit": "px", "top": "1", "right": "1",
                                 "bottom": "1", "left": "1", "isLinked": True},
                "border_color": "#E2E8F0",
                "border_radius": {"unit": "px", "top": "12", "right": "12",
                                  "bottom": "12", "left": "12", "isLinked": True},
                "box_shadow_box_shadow_type": "yes",
                "box_shadow_box_shadow": {
                    "horizontal": 0, "vertical": 4, "blur": 16,
                    "spread": 0, "color": "rgba(0,0,0,0.07)",
                },
                "padding": {"unit": "px", "top": "24", "right": "24",
                            "bottom": "24", "left": "24", "isLinked": False},
            }
            card_cols.append(_column(CARD_W, widgets, col_s))

        # ── Rakit row: card | gap | card ──────────────────────────────────────
        # Kolom tengah kosong (gap_col) = ruang yang bisa digeser di Elementor editor.
        # Jika hanya 1 produk (baris terakhir ganjil), isi sisi kanan dengan kolom kosong.
        if len(card_cols) == 2:
            gap_col  = _column(GAP_W, [_spacer(1)])
            row_cols = [card_cols[0], gap_col, card_cols[1]]
        else:
            # Baris ganjil: card di kiri, ruang kosong di kanan (CARD_W + GAP_W)
            row_cols = [card_cols[0], _column(GAP_W + CARD_W, [_spacer(1)])]

        # section gap="no" — jarak antar card ditangani oleh gap_col di atas,
        # bukan oleh section-level gap preset.
        # pt/pb 28 px memberi napas vertikal antar baris card.
        row_sec = {
            **_sec(grid_bg,
                   pt=28 if row_idx > 0 else 40,
                   pr=60, pb=28, pl=60),
            "gap": "no",
        }
        sections.append(_section(row_sec, row_cols))

    # ── CTA band bawah ────────────────────────────────────────────────────────
    cta_bg = _darken(pc, 0.2)
    sections.append(_section(
        _sec("#FFFFFF", pt=40, pr=60, pb=0, pl=60),
        [_column(100, [_divider("#E2E8F0")])]
    ))
    sections.append(_section(
        {**_sec(cta_bg, pt=60, pr=60, pb=60, pl=60)},
        [_column(100, [
            _heading(
                f"Tertarik dengan Produk {category_name}?",
                tag="h2", align="center", color="#FFFFFF",
                size_px=26, weight="700"
            ),
            _spacer(14),
            _heading(
                f"Temukan solusi {category_name} terbaik untuk mendukung "
                f"kebutuhan infrastruktur IT bisnis Anda.",
                tag="p", align="center",
                color="rgba(255,255,255,0.80)",
                size_px=15, weight="400"
            ),
            _spacer(24),
            _button("Hubungi Kami Sekarang", align="center",
                    bg="#FFFFFF", text_color=cta_bg,
                    size_px=15, pad_v=14, pad_h=40,
                    url=contact_url),
        ])]
    ))

    return sections


def build_catalog_category_page(category_name: str, products: list,
                                 product_visuals: list,
                                 primary_color: str = "#1E7E34",
                                 template: str = "prestige",
                                 contact_url: str = "",
                                 brand_name: str = "") -> str:
    """
    Entry point: bangun Elementor JSON untuk halaman kategori katalog
    (contoh: /produk/router/, /produk/mesh-wifi/).

    category_name  : nama kategori (contoh: "Router", "Mesh WiFi")
    products       : list prod_data untuk kategori ini
    product_visuals: list {"banner_url": str, "stock_url": str} per produk
    """
    t = _t(template)
    sections = _catalog_category_sections(
        category_name, products, product_visuals, primary_color, t,
        contact_url, brand_name
    )
    return _to_json(sections)


# ─────────────────────────────────────────────────────────────────────────────
# ── PUBLIC API ───────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────

VALID = {"prestige", "clarity", "momentum"}


def _t(template):
    v = (template or "prestige").lower().strip()
    return v if v in VALID else "prestige"


def _append_footer(sections, brand_name=""):
    # Footer sekarang dideploy SEKALI secara global via ElementsKit template.
    # Tidak lagi disuntikkan ke setiap halaman secara individual.
    return sections


# ─────────────────────────────────────────────────────────────────────────────
# Home extras (all templates): product section + more calls to action.
# The operator added these by hand on every generated site (aryaka, 2026-07..10):
# a product list with official images and a button per product, a second hero
# button, and a button after the "Mengapa" cards.
# ─────────────────────────────────────────────────────────────────────────────

def _outline_button(label, url, pc, on_dark=False, align="left"):
    color = "#FFFFFF" if on_dark else pc
    settings = {
        "text": label,
        "align": align,
        "background_color": "rgba(0,0,0,0)",
        "button_text_color": color,
        "border_border": "solid",
        "border_width": {"unit": "px", "top": "2", "right": "2",
                         "bottom": "2", "left": "2", "isLinked": True},
        "border_color": color,
        "border_radius": {"unit": "px", "top": "6", "right": "6",
                          "bottom": "6", "left": "6", "isLinked": True},
        "typography_font_size": {"unit": "px", "size": 15},
        "typography_font_weight": "600",
        "padding": {"unit": "px", "top": "12", "right": "30",
                    "bottom": "12", "left": "30", "isLinked": False},
    }
    if url:
        settings["link"] = {"url": url, "is_external": False, "nofollow": False}
    return _widget("button", settings)


def _walk_widgets(node):
    for el in node.get("elements", []):
        if el.get("elType") == "widget":
            yield node, el
        else:
            yield from _walk_widgets(el)


def _add_hero_secondary_button(hero_section, label, url, pc, on_dark, centered):
    """Put a second (outline) button next to the first button of the hero."""
    for column, widget in _walk_widgets(hero_section):
        if widget.get("widgetType") != "button":
            continue
        inline = {"_element_width": "auto",
                  "_margin": {"unit": "px", "top": "0", "right": "12",
                              "bottom": "8", "left": "0", "isLinked": False}}
        widget["settings"].update(inline)
        second = _outline_button(label, url, pc, on_dark=on_dark,
                                 align="center" if centered else "left")
        second["settings"].update(inline)
        idx = column["elements"].index(widget)
        column["elements"].insert(idx + 1, second)
        if centered:
            column["settings"]["align"] = "center"
        return True
    return False


def _add_cta_after_value_props(sections, label, url, pc):
    """Button row right after the "Mengapa ..." cards."""
    for i, sec in enumerate(sections):
        titles = [w["settings"].get("title", "") for _, w in _walk_widgets(sec)
                  if w.get("widgetType") == "heading"]
        if any(str(t).startswith("Mengapa") for t in titles) and i + 1 < len(sections):
            cards = sections[i + 1]
            bg = cards["settings"].get("background_color", "#F8FAFC")
            pad = cards["settings"].get("padding")
            if isinstance(pad, dict):
                pad["bottom"] = "28"
            row = _section(_sec(bg, pt=0, pr=60, pb=56, pl=60), [
                _column(100, [_button(label, align="center", bg=pc, size_px=15,
                                      pad_v=13, pad_h=32, url=url)])
            ])
            sections.insert(i + 2, row)
            return True
    return False


def _home_products_sections(products, brand, pc, produk_url="", intro=""):
    """
    "Produk <Brand> Indonesia": a card per product (official image, name, tagline,
    "Pelajari Selengkapnya" button to its page), then "Lihat Semua Produk".
    products: [{"name", "tagline", "image_url", "link"}]
    """
    header = [
        _heading(f"Produk {brand} Indonesia", tag="h2", align="center",
                 color="#0F172A", size_px=30, weight="700"),
    ]
    if intro:
        header += [_spacer(10), _text(
            f"<p style='text-align:center;color:#64748B;font-size:15px;line-height:1.7;"
            f"max-width:720px;margin:0 auto;'>{intro}</p>",
            color="#64748B", size_px=15)]
    sections = [_section(_sec("#FFFFFF", pt=64, pr=60, pb=12, pl=60), [_column(100, header)])]

    per_row = 2 if len(products) in (2, 4) else 3
    width = 50 if per_row == 2 else 33.33
    for start in range(0, len(products), per_row):
        chunk = products[start:start + per_row]
        cols = []
        for p in chunk:
            widgets = []
            if p.get("image_url"):
                widgets += [_image(p["image_url"], p.get("name", ""), 190, border_radius=10, fit="contain"), _spacer(14)]
            widgets.append(_heading(p.get("name", ""), tag="h3", align="left",
                                    color="#0F172A", size_px=18, weight="700"))
            if p.get("tagline"):
                widgets += [_spacer(6), _text(
                    f"<p style='font-size:14px;color:#475569;line-height:1.6;margin:0;'>{p['tagline']}</p>",
                    color="#475569", size_px=14)]
            widgets += [_spacer(14), _button("Pelajari Selengkapnya", align="left", bg=pc,
                                             size_px=14, pad_v=10, pad_h=22, url=p.get("link", ""))]
            # _inline_size is the width Elementor actually applies; without it the
            # columns size to their content and the cards come out uneven.
            cols.append(_column(width, widgets, {**_card_col_settings(pad_v=20, pad_h=20),
                                                 "_inline_size": width}))
        while len(cols) < per_row:
            cols.append(_column(width, [_spacer(1)], {"_inline_size": width}))
        sections.append(_section(_sec("#FFFFFF", pt=12, pr=50, pb=12, pl=50), cols))

    if produk_url:
        sections.append(_section(_sec("#FFFFFF", pt=20, pr=60, pb=64, pl=60), [
            _column(100, [_outline_button("Lihat Semua Produk", produk_url, pc, align="center")])
        ]))
    return sections


def build_home(data, banner_url="", stock_url="",
               primary_color="#1E7E34", template="prestige", contact_url="",
               slider_shortcode="", products=None, produk_url="", hero_url=""):
    """
    slider_shortcode: kalau diisi (mis. '[smartslider3 slider="7"]'),
    hero image bawaan diganti dengan Smart Slider 3 section di posisi paling atas.
    Kalau kosong, perilaku lama (hero image dari banner_url) tidak berubah.
    products: [{"name", "tagline", "image_url", "link"}] → section produk di home
    (sebelum closing CTA). produk_url: halaman /produk/ untuk tombol kedua di hero
    dan tombol "Lihat Semua Produk".
    hero_url: gambar kolom hero (prestige/momentum) saat slider aktif, supaya tidak
    sama dengan slide pertama slider (banner_url). Kosong → banner_url seperti dulu.
    """
    t = _t(template)
    brand = data.get("_brand_name", "")

    # Kalau slider aktif, kosongkan banner_url supaya hero image bawaan
    # tidak render dua kali (avoid double hero).
    effective_banner = "" if slider_shortcode else banner_url
    column_banner = (hero_url or banner_url) if slider_shortcode else banner_url

    if t == "prestige":
        # Prestige: banner di kolom 50%, bukan full-width, jadi tetap tampil
        # meski slider aktif di atas (dengan gambar lain kalau ada hero_url).
        s = _prestige_home(data, column_banner, stock_url, primary_color, contact_url)
    elif t == "clarity":
        s = _clarity_home(data, effective_banner, stock_url, primary_color, contact_url)
    else:
        # Momentum: banner di kolom 45%, sama seperti prestige.
        s = _momentum_home(data, column_banner, stock_url, primary_color, contact_url)

    cta_label = data.get("cta_button_text", "Hubungi Kami")
    if produk_url and s:
        _add_hero_secondary_button(s[0], "Lihat Produk", produk_url, primary_color,
                                   on_dark=(t == "momentum"), centered=(t == "clarity"))
    _add_cta_after_value_props(s, cta_label, contact_url, primary_color)
    if products:
        prod_secs = _home_products_sections(
            products, _disp(brand) or "Brand", primary_color, produk_url,
            intro=data.get("products_intro", ""),
        )
        at = len(s) - 1 if (data.get("closing_statement") and len(s) > 1) else len(s)
        s = s[:at] + prod_secs + s[at:]

    # Prepend slider section di paling atas home page
    if slider_shortcode:
        s = [_shortcode_section(slider_shortcode)] + s

    return _to_json(_append_footer(s, brand))


def build_produk_index(data, banner_url="", stock_url="",
                       primary_color="#1E7E34", template="prestige", product_images=None):
    t = _t(template)
    brand = data.get("_brand_name", "")
    s = _produk_index_sections(data, banner_url, stock_url, primary_color, t, product_images)
    return _to_json(_append_footer(s, brand))


def build_solusi(data, banner_url="", stock_url="",
                 primary_color="#1E7E34", template="prestige", contact_url=""):
    t = _t(template)
    brand = data.get("_brand_name", "")
    if t == "prestige":
        s = _prestige_solusi(data, banner_url, stock_url, primary_color, contact_url)
    elif t == "clarity":
        s = _clarity_solusi(data, banner_url, stock_url, primary_color, contact_url)
    else:
        s = _momentum_solusi(data, banner_url, stock_url, primary_color, contact_url)
    return _to_json(_append_footer(s, brand))


def build_contact(data, primary_color="#1E7E34", template="prestige", cf7_form_id=""):
    t = _t(template)
    brand = data.get("_brand_name", "")
    if t == "prestige":
        s = _prestige_contact(data, primary_color, cf7_form_id)
    elif t == "clarity":
        s = _clarity_contact(data, primary_color, cf7_form_id)
    else:
        s = _momentum_contact(data, primary_color, cf7_form_id)
    return _to_json(_append_footer(s, brand))


def build_product_page(product_data, banner_url="", stock_url="",
                       footer_text="", primary_color="#1E7E34",
                       template="prestige", contact_url="",
                       cta_button_text=""):
    t = _t(template)
    brand = product_data.get("_brand_name", "")
    if t == "prestige":
        s = _prestige_product(product_data, banner_url, stock_url, primary_color, contact_url, cta_button_text)
    elif t == "clarity":
        s = _clarity_product(product_data, banner_url, stock_url, primary_color, contact_url, cta_button_text)
    else:
        s = _momentum_product(product_data, banner_url, stock_url, primary_color, contact_url, cta_button_text)
    return _to_json(_append_footer(s, brand))


# ─────────────────────────────────────────────────────────────────────────────
# Global Header & Footer — dideploy SEKALI per brand via ElementsKit template
# ─────────────────────────────────────────────────────────────────────────────

def build_global_header(brand_name: str = "", primary_color: str = "#1E7E34",
                        base_url: str = "", menu_slug: str = "", logo_url: str = "",
                        logo_height: int = 0) -> str:
    """
    Mengembalikan Elementor JSON untuk navbar sticky global.
    Panggil sekali, deploy via WordPressClient.create_elementskit_template("header", ...).
    Mengubah header = cukup update satu template ElementsKit, berlaku di seluruh halaman.

    Parameter:
      base_url  : URL absolut WordPress — memastikan link logo valid di
                  localhost subdirectory maupun server produksi.
      menu_slug : Slug WordPress nav menu yang dibuat oleh create_nav_menu()
                  (contoh: "zecurion-nav"). ElementsKit ekit-nav-menu widget
                  membaca menu via slug, bukan numeric ID.
      logo_url  : URL logo brand di Media Library; kosong = nama brand sebagai teks.
    """
    return _to_json(_header_section(brand_name, primary_color, base_url, menu_slug, logo_url,
                                    logo_height))


def build_global_footer(brand_name: str = "", brand_slug: str = "", logo_url: str = "",
                        logo_height: int = 0) -> str:
    """
    Mengembalikan Elementor JSON untuk footer global 3-kolom.
    Panggil sekali, deploy via WordPressClient.create_elementskit_template("footer", ...).
    Mengubah footer = cukup update satu template ElementsKit, berlaku di seluruh halaman.
    brand_slug: dipakai untuk email (<slug>@ilogoindonesia.com); kosong = dari brand_name.
    logo_url  : URL logo brand di Media Library; ada = logo di footer dan footer terang,
                kosong = nama brand sebagai teks di footer gelap.
    """
    return _to_json(_footer_section(brand_name, brand_slug, logo_url, logo_height))

