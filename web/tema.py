"""
tema.py - visual do totem e do painel (Fase 3), seguindo a demo da Central.

Paleta e fonte da demo: fundo #F4F6F8, texto #0B1324, azul #1F4FD1 / #163A9C, bordas
#D5DBE3, fonte Atkinson Hyperlegible (feita para leitura fácil). Acessibilidade do totem:
texto de 18 px, contraste de pelo menos 4,5:1, alvos de toque de 52 px e foco visível
em laranja (#B4410E) para quem usa só o teclado.
"""
import streamlit as st

from formato import seguro

COR = {
    "fundo": "#F4F6F8", "texto": "#0B1324", "suave": "#4A5568", "borda": "#D5DBE3", "borda_forte": "#B9C4D6",
    "azul": "#1F4FD1", "azul_escuro": "#163A9C", "azul_claro": "#E8EEFC", "escuro": "#0B1324",
    "laranja": "#B4410E", "verde_fundo": "#E3F3E8", "verde": "#14532D", "verde_borda": "#166534",
    "vermelho_fundo": "#FDECEA", "vermelho": "#8A1C12", "vermelho_borda": "#B42318",
    "creme": "#FCEDE5", "marrom": "#7C2D0B", "cinza_barra": "#94A3B8",
}

LOGO = ('<svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="10" '
        'fill="{fundo}"></rect><path d="M11 27V17l9-6 9 6v10" fill="none" stroke="#FFFFFF" stroke-width="2.4" '
        'stroke-linejoin="round"></path><path d="M17 27v-6h6v6" fill="none" stroke="#FFFFFF" stroke-width="2.4" '
        'stroke-linejoin="round"></path></svg>')

ICONE_ALERTA = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" '
                'fill="none" stroke="#F5B38A" stroke-width="2"></circle><path d="M12 7v6M12 16.5v.5" stroke="#F5B38A" '
                'stroke-width="2" stroke-linecap="round"></path></svg>')

ICONE_FICHA = ('<svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h9l4 4v14H6z" '
               'fill="none" stroke="#163A9C" stroke-width="2" stroke-linejoin="round"></path></svg>')


def _css(base_px: int) -> str:
    c = COR
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap');
html, body, [class*="st-"], .stApp, button, input, textarea, select {{
  font-family: 'Atkinson Hyperlegible', system-ui, sans-serif !important;
}}
.stApp {{ background: {c['fundo']}; color: {c['texto']}; }}
/* ícones do Streamlit voltam para a fonte de ícones (a regra acima a trocaria) */
[data-testid="stIconMaterial"], span[translate="no"], .material-symbols-rounded {{
  font-family: 'Material Symbols Rounded' !important; }}
.stApp p, .stApp li, .stApp label {{ font-size: {base_px}px; }}
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"] {{ display: none !important; }}
.block-container {{ padding-top: 0.75rem !important; padding-bottom: 1.5rem !important; max-width: 1360px; }}
h1, h2, h3 {{ color: {c['texto']}; font-weight: 700 !important; letter-spacing: 0; }}

/* foco visível para quem navega só com o teclado */
button:focus-visible, input:focus-visible, textarea:focus-visible, [role="radio"]:focus-visible,
label:has(input:focus-visible) {{ outline: 3px solid {c['laranja']} !important; outline-offset: 2px; }}

/* botões grandes (alvo de toque >= 44 px) */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {{
  min-height: 52px; border-radius: 12px; font-weight: 700; font-size: {base_px - 1}px;
  border: 2px solid {c['borda_forte']}; background: #FFFFFF; color: {c['texto']};
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{ border-color: {c['azul']}; color: {c['azul_escuro']}; }}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"],
.stButton > button[data-testid="stBaseButton-primary"],
.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {{
  background: {c['azul']}; border-color: {c['azul']}; color: #FFFFFF;
}}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {{ background: {c['azul_escuro']}; color: #FFFFFF; }}
.stButton > button:disabled {{ opacity: 0.55; }}
/* texto do botão quebra linha em vez de cortar com "..." */
.stButton > button div, .stButton > button p {{ white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; line-height: 1.25; }}
.stButton > button {{ height: auto; padding-top: 8px; padding-bottom: 8px; }}

/* campos de texto */
.stTextInput input, .stNumberInput input, .stTextArea textarea {{
  min-height: 48px; font-size: {base_px - 1}px; color: {c['texto']}; background: #FFFFFF;
}}
[data-testid="stTextInputRootElement"], .stNumberInput [data-baseweb="input"], .stTextArea [data-baseweb="textarea"] {{
  border: 2px solid {c['borda_forte']} !important; border-radius: 12px !important; background: #FFFFFF !important;
  min-height: 52px;
}}
[data-testid="stTextInputRootElement"]:focus-within {{ border-color: {c['azul']} !important; }}

/* cartões (st.container(border=True)) */
[data-testid="stVerticalBlockBorderWrapper"] {{
  background: #FFFFFF; border: 1px solid {c['borda']} !important; border-radius: 16px !important;
}}
[data-testid="stForm"] {{ border: 0; padding: 0; }}

/* controles segmentados e pílulas com alvo grande */
[data-testid="stButtonGroup"] [role="radiogroup"] {{ flex-wrap: nowrap; width: 100%; }}
[data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) {{ width: 100% !important; }}
[data-testid="stButtonGroup"] button p {{ white-space: nowrap; overflow: visible; text-overflow: clip; }}
[data-testid="stButtonGroup"] button {{ min-height: 52px; min-width: 44px; flex: 1 0 auto; padding: 0 10px;
  font-size: {base_px}px; font-weight: 700; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] {{ background: {c['azul']} !important;
  color: #FFFFFF !important; border-color: {c['azul']} !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] p {{ color: #FFFFFF; }}

/* menu lateral de temas (st.radio estilizado como na demo): cada opção é um cartão */
.st-key-nav [data-testid="stElementContainer"], .st-key-nav .stRadio {{ width: 100% !important; }}
.st-key-nav [role="radiogroup"] {{ gap: 8px; width: 100%; }}
.st-key-nav [role="radiogroup"] > div {{
  width: 100%; box-sizing: border-box; padding: 10px 14px; border-radius: 12px; cursor: pointer;
  border: 2px solid transparent; background: #FFFFFF; min-height: 64px;
}}
.st-key-nav [role="radiogroup"] > div:hover {{ background: {c['fundo']}; }}
.st-key-nav [role="radiogroup"] > div[data-selected="true"] {{
  border-color: {c['azul']}; background: {c['azul_claro']};
}}
.st-key-nav [data-testid="stRadioOption"] {{ width: 100%; margin: 0; }}
.st-key-nav label:has(input:focus-visible) {{ outline: none !important; }}
.st-key-nav [role="radiogroup"] > div:has(input:focus-visible) {{ outline: 3px solid {c['laranja']}; outline-offset: 2px; }}
.st-key-nav [data-testid="stRadioOption"] > div > div:first-child {{ display: none; }}
.st-key-nav [data-testid="stRadioOption"] p {{ font-size: 19px; font-weight: 700; color: {c['texto']}; }}
.st-key-nav [data-selected="true"] [data-testid="stRadioOption"] p {{ color: {c['azul_escuro']}; }}
.st-key-nav [data-testid="stRadioCaption"] {{ padding-left: 0; margin-left: 0; }}
.st-key-nav [data-testid="stCaptionContainer"] p {{ font-size: 14px !important; color: {c['suave']}; margin: 0; }}
.st-key-nav [data-testid="stRadioOption"] span[role="img"] {{ margin-right: 6px; }}

/* blocos de HTML próprios */
.cc-topo {{ display: flex; align-items: center; justify-content: space-between; padding: 14px 24px;
  background: {c['escuro']}; color: #FFFFFF; border-radius: 16px; margin-bottom: 18px; gap: 16px; flex-wrap: wrap; }}
.cc-topo .marca {{ display: flex; align-items: center; gap: 14px; }}
.cc-topo .nome {{ font-size: 24px; font-weight: 700; color: #FFFFFF; display: block; }}
.cc-topo .sub {{ font-size: 15px; color: #C9D2E0; display: block; }}
.cc-selo {{ display: inline-flex; align-items: center; gap: 10px; padding: 8px 14px; border-radius: 999px;
  background: #1E293B; font-size: 15px; color: #FFFFFF; }}
.cc-selo-claro {{ display: inline-block; white-space: nowrap; font-size: 13px; padding: 4px 10px; border-radius: 999px;
  background: {c['azul_claro']}; color: {c['azul_escuro']}; font-weight: 700; }}
.cc-titulo {{ font-size: 28px; font-weight: 700; margin: 2px 0 2px; color: {c['texto']}; }}
.cc-sub {{ font-size: 17px; color: {c['suave']}; margin: 0 0 14px; }}
.cc-nota {{ font-size: 14px; color: {c['suave']}; line-height: 1.45; }}
.cc-cartao {{ background: #FFFFFF; border: 1px solid {c['borda']}; border-radius: 16px; padding: 20px; }}
.cc-msgs {{ display: flex; flex-direction: column; gap: 12px; }}
.cc-linha {{ display: flex; }}
.cc-linha.usuario {{ justify-content: flex-end; }}
.cc-bolha {{ max-width: 82%; padding: 14px 16px; border-radius: 14px; font-size: 18px; line-height: 1.5; }}
.cc-bolha.bot {{ background: {c['fundo']}; color: {c['texto']}; border-top-left-radius: 4px; }}
.cc-bolha.usuario {{ background: {c['azul']}; color: #FFFFFF; border-top-right-radius: 4px; }}
.cc-bolha.usuario * {{ color: #FFFFFF; }}
.cc-origem {{ display: flex; align-items: center; gap: 6px; margin-top: 10px; font-size: 14px; font-weight: 700;
  color: {c['azul_escuro']}; }}
.cc-aviso {{ display: block; margin-top: 6px; font-size: 13px; color: {c['suave']}; }}
.cc-destaque {{ background: {c['escuro']}; color: #FFFFFF; border-radius: 16px; padding: 24px; }}
.cc-destaque .rotulo {{ font-size: 16px; color: #C9D2E0; display: block; }}
.cc-destaque .valor {{ font-size: 44px; font-weight: 700; color: #FFFFFF; display: block; line-height: 1.15; }}
.cc-bloco {{ border-radius: 16px; padding: 20px; height: 100%; box-sizing: border-box; }}
.cc-bloco .rotulo {{ font-size: 16px; font-weight: 700; display: block; }}
.cc-bloco .valor {{ font-size: 28px; font-weight: 700; display: block; margin: 4px 0; }}
.cc-bloco .texto {{ font-size: 15px; display: block; line-height: 1.4; }}
.cc-vaga {{ display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 22px; border-radius: 16px;
  border: 3px solid; text-align: center; }}
.cc-vaga .nome {{ font-size: 18px; font-weight: 700; }}
.cc-vaga .estado {{ font-size: 26px; font-weight: 700; }}
.cc-placa {{ display: inline-flex; flex-direction: column; gap: 2px; padding: 12px 20px; border-radius: 12px;
  background: {c['escuro']}; }}
.cc-placa .rotulo {{ font-size: 14px; color: #C9D2E0; }}
.cc-placa .valor {{ font-size: 30px; font-weight: 700; font-family: 'Courier New', monospace; }}
.cc-barra-linha {{ display: flex; align-items: center; gap: 16px; padding: 10px 0; border-bottom: 1px solid #EEF1F5; }}
.cc-barra-linha:last-child {{ border-bottom: 0; }}
.cc-barra {{ height: 18px; border-radius: 6px; }}
.cc-legenda {{ display: inline-flex; align-items: center; gap: 8px; margin-right: 22px; font-size: 15px;
  color: {c['suave']}; }}
.cc-legenda i {{ width: 14px; height: 14px; border-radius: 4px; display: inline-block; }}
.cc-kpi {{ background: #FFFFFF; border: 1px solid {c['borda']}; border-radius: 14px; padding: 18px; height: 100%;
  box-sizing: border-box; }}
.cc-kpi .rotulo {{ font-size: 15px; color: {c['suave']}; display: block; }}
.cc-kpi .valor {{ font-size: 34px; font-weight: 700; display: block; line-height: 1.2; }}
.cc-kpi .texto {{ font-size: 13px; color: {c['suave']}; display: block; }}
.cc-tabela {{ width: 100%; border-collapse: collapse; font-size: 15px; }}
.cc-tabela th {{ text-align: left; color: {c['suave']}; padding: 8px 6px; border-bottom: 1px solid {c['borda']}; }}
.cc-tabela td {{ padding: 9px 6px; border-bottom: 1px solid #EEF1F5; }}
.cc-tabela td.num {{ white-space: nowrap; }}
@media (max-width: 900px) {{
  .cc-topo .nome {{ font-size: 20px; }}
  .cc-destaque .valor {{ font-size: 34px; }}
}}
</style>
"""


def aplicar(base_px: int = 18) -> None:
    st.markdown(_css(base_px), unsafe_allow_html=True)


def html(conteudo: str) -> None:
    st.markdown(conteudo, unsafe_allow_html=True)


def topo(nome: str, sub: str, selo: str, cor_logo: str = COR["azul"]) -> None:
    html(f'<header class="cc-topo"><div class="marca">{LOGO.format(fundo=cor_logo)}<div>'
         f'<span class="nome">{seguro(nome)}</span><span class="sub">{seguro(sub)}</span></div></div>'
         f'<div class="cc-selo">{ICONE_ALERTA}{seguro(selo)}</div></header>')


def titulo(texto: str, sub: str = "") -> None:
    html(f'<div class="cc-titulo">{seguro(texto)}</div>' + (f'<p class="cc-sub">{seguro(sub)}</p>' if sub else ""))
