"""
painel.py - painel do gestor da Central (Fase 3).

Rodar (com a API ligada em outro terminal):
    streamlit run web/painel.py
Só fala com a API (API_URL). Quatro abas: visão geral (indicadores e vagas ao vivo),
serviços (cadastro na lista encadeada: criar, editar, excluir), frota e energia, e
atendimentos (base anônima registrada pelo totem, com exportação em CSV).
"""
import io

import altair as alt
import pandas as pd
import streamlit as st

import cliente
import tema
from cliente import ErroAPI
from formato import numero_br, reais, seguro
from tema import COR, html, titulo

st.set_page_config(page_title="Central do Cidadão · Painel", page_icon=":material/monitoring:",
                   layout="wide", initial_sidebar_state="collapsed")
tema.aplicar(16)

TEMAS_ORDEM = ["Documentos", "Consumidor", "Energia", "Vagas", "Transporte", "Voto"]


def carregar(funcao, *args, padrao=None):
    """Chama a API; em falha mostra a mensagem simples e devolve `padrao`."""
    try:
        return funcao(*args)
    except ErroAPI as erro:
        st.error(str(erro), icon=":material/wifi_off:")
        return padrao


def kpi(rotulo: str, valor: str, texto: str, cor: str = COR["texto"]) -> None:
    html(f'<div class="cc-kpi"><span class="rotulo">{seguro(rotulo)}</span>'
         f'<span class="valor" style="color:{cor}">{seguro(valor)}</span>'
         f'<span class="texto">{seguro(texto)}</span></div>')


def eixo_limpo(grafico: alt.Chart) -> alt.Chart:
    """Grade e eixos discretos, fonte do painel, sem borda."""
    return (grafico.configure_view(strokeWidth=0)
            .configure_axis(labelFont="Atkinson Hyperlegible", titleFont="Atkinson Hyperlegible",
                            labelColor=COR["suave"], titleColor=COR["suave"], gridColor="#EEF1F5",
                            domainColor=COR["borda"], tickColor=COR["borda"], labelFontSize=13)
            .configure_legend(labelFont="Atkinson Hyperlegible", titleFont="Atkinson Hyperlegible",
                              labelColor=COR["texto"], labelFontSize=13, orient="top", title=None))


# ---------------------------------------------------------------- vagas ao vivo
@st.fragment(run_every=3)
def vagas_ao_vivo() -> None:
    r = carregar(cliente.vagas)
    if r is None:
        return
    if r.get("sem_dados"):
        html('<div class="cc-cartao"><strong>Aguardando os sensores.</strong> '
             '<span class="cc-nota">Use o modo demonstração abaixo ou ligue a Pico (Fase 4).</span></div>')
        return
    celulas = ""
    for v in r["vagas"]:
        livre = not v["ocupada"]
        borda, fundo, texto = ((COR["verde_borda"], COR["verde_fundo"], COR["verde"]) if livre
                               else (COR["vermelho_borda"], COR["vermelho_fundo"], COR["vermelho"]))
        celulas += (f'<div style="flex:1;border:2px solid {borda};background:{fundo};color:{texto};border-radius:12px;'
                    f'padding:12px;text-align:center"><span style="display:block;font-weight:700">'
                    f'{seguro(v["nome"])}</span><span style="font-size:20px;font-weight:700">'
                    f'{"Livre" if livre else "Ocupada"}</span></div>')
    html(f'<div class="cc-cartao"><div style="display:flex;justify-content:space-between;align-items:baseline">'
         f'<span style="font-size:18px;font-weight:700">Estacionamento agora</span>'
         f'<span class="cc-nota">{r["livres"]} de {r["total"]} livres · cancela {seguro(r["cancela"])}</span></div>'
         f'<div style="display:flex;gap:10px;margin-top:12px">{celulas}</div></div>')


def simular_sensores() -> None:
    ocupadas = [bool(st.session_state.get(f"sim_vaga_{i}")) for i in range(3)]
    try:
        cliente.enviar_leitura_vagas(ocupadas)
    except ErroAPI as erro:
        st.session_state.erro_simulacao = str(erro)


# ---------------------------------------------------------------- abas
def visao_geral() -> None:
    servicos = carregar(cliente.servicos, padrao=[]) or []
    vagas = carregar(cliente.vagas, padrao={}) or {}
    placar = carregar(cliente.placar_agente, padrao={}) or {}
    ind = carregar(cliente.indicadores, padrao={}) or {}

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi("Serviços cadastrados", str(len(servicos)), "Lista encadeada com Merge Sort (DSA)")
    with c2:
        if vagas and not vagas.get("sem_dados"):
            kpi("Vagas livres agora", f'{vagas["livres"]} de {vagas["total"]}',
                f'Vaga PCD {"livre" if vagas["pcd_livre"] else "ocupada"} · sensores da Pico')
        else:
            kpi("Vagas livres agora", "—", "Aguardando os sensores", COR["suave"])
    with c3:
        if placar.get("disponivel"):
            kpi("Acerto do agente", f'{placar["corretos"]}/{placar["total"]}',
                f'Juiz LLM no golden: originais {placar["originais"]["corretos"]}/{placar["originais"]["total"]}, '
                f'novas {placar["novas"]["corretos"]}/{placar["novas"]["total"]}')
        else:
            kpi("Acerto do agente", "—", placar.get("mensagem", "Sem rodada do juiz"), COR["suave"])
    with c4:
        if ind:
            kpi("Facilidade de uso", f'{numero_br(round(ind["nota_media"], 1))} de 5',
                f'Média das notas · base {ind["base"]} ({ind["atendimentos"]} atendimentos)')
    if ind.get("base") == "simulada":
        st.info(ind.get("aviso", "Base simulada."), icon=":material/science:")

    st.write("")
    esquerda, direita = st.columns([1.35, 1], gap="large")
    with esquerda:
        if ind:
            with st.container(border=True):
                html('<span style="font-size:18px;font-weight:700">Atendimentos por tema</span>')
                df = pd.DataFrame({"tema": list(ind["por_tema"]), "atendimentos": list(ind["por_tema"].values())})
                df["ordem"] = df["tema"].map({t: i for i, t in enumerate(TEMAS_ORDEM)}).fillna(99)
                base = alt.Chart(df).encode(
                    y=alt.Y("tema:N", sort=alt.EncodingSortField("atendimentos", order="descending"), title=None),
                    x=alt.X("atendimentos:Q", title="atendimentos"),
                    tooltip=[alt.Tooltip("tema:N", title="Tema"), alt.Tooltip("atendimentos:Q", title="Atendimentos")])
                barras = base.mark_bar(color=COR["azul"], cornerRadiusEnd=4, height=22)
                rotulos = base.mark_text(align="left", dx=6, color=COR["texto"], fontSize=13,
                                         font="Atkinson Hyperlegible").encode(text="atendimentos:Q")
                st.altair_chart(eixo_limpo((barras + rotulos).properties(height=230)), use_container_width=True)
                a, b, c = st.columns(3)
                with a:
                    kpi("Resolvidos", f'{round(ind["taxa_resolucao"] * 100)}%', "disseram que resolveu")
                with b:
                    kpi("Tempo médio", f'{round(ind["tempo_medio_s"])} s', "da 1ª ação até a nota")
                with c:
                    kpi("Atendimentos", str(ind["atendimentos"]), f'base {ind["base"]}')
    with direita:
        vagas_ao_vivo()
        with st.expander("Modo demonstração: simular os sensores"):
            st.caption("Marque as vagas ocupadas e envie. Na Fase 4, quem envia é a Raspberry Pi Pico.")
            for i, nome in enumerate(["Vaga 1", "Vaga 2", "Vaga 3 (PCD)"]):
                st.checkbox(f"{nome} ocupada", key=f"sim_vaga_{i}")
            st.button("Enviar leitura", on_click=simular_sensores, type="primary")
            if st.session_state.get("erro_simulacao"):
                st.error(st.session_state.pop("erro_simulacao"))


CAMPOS = [("titulo", "Serviço"), ("categoria", "Categoria"), ("descricao", "Descrição"),
          ("publico_alvo", "Público-alvo"), ("canal", "Canal"), ("horario", "Horário")]


def aba_servicos() -> None:
    titulo("Serviços da Central", "Cadastro na lista encadeada do trabalho de DSA. Ao salvar, o catálogo "
           "é exportado em JSON e o agente passa a usar na hora.")
    nomes = {"id": "ID", "titulo": "Título", "categoria": "Categoria"}
    ordem = st.segmented_control("Ordenar por (Merge Sort)", list(nomes), default="id", key="ordem_servicos",
                                 format_func=nomes.get)
    for tipo, mensagem in st.session_state.pop("avisos_servicos", []):  # da ação anterior (antes do rerun)
        (st.success if tipo == "ok" else st.warning)(mensagem)
    servicos = carregar(cliente.servicos, ordem or "id", padrao=[]) or []
    categorias = carregar(cliente.categorias_servicos, padrao=[]) or []
    if servicos:
        df = pd.DataFrame(servicos)[["id"] + [c for c, _ in CAMPOS]]
        st.dataframe(df.rename(columns=dict(CAMPOS) | {"id": "ID"}), hide_index=True, use_container_width=True)

    novo, editar = st.columns(2, gap="large")
    with novo:
        with st.container(border=True):
            html('<span style="font-size:18px;font-weight:700">Novo serviço</span>')
            n = st.session_state.setdefault("n_form_novo", 0)  # chave nova = formulário vazio após cadastrar
            with st.form(f"form_novo_{n}", border=False):
                id_novo = st.number_input("ID", min_value=1, step=1, value=max([s["id"] for s in servicos] + [0]) + 1)
                valores = {}
                for campo, rotulo in CAMPOS:
                    if campo == "categoria":
                        valores[campo] = st.selectbox(rotulo, categorias)
                    elif campo == "descricao":
                        valores[campo] = st.text_area(rotulo, max_chars=500, height=90)
                    else:
                        valores[campo] = st.text_input(rotulo + (" (opcional)" if campo == "horario" else ""),
                                                       max_chars=200)
                if st.form_submit_button("Cadastrar", type="primary"):
                    try:
                        r = cliente.criar_servico({"id": int(id_novo), **valores})
                    except ErroAPI as erro:
                        st.error(str(erro))
                    else:
                        avisos = [("ok", f'Serviço {r["id"]} cadastrado.')]
                        if r.get("dados_removidos"):
                            avisos.append(("aviso", "Removemos do texto o que parecia dado pessoal."))
                        st.session_state.avisos_servicos = avisos
                        st.session_state.servico_pendente = f'{r["id"]} · {r["titulo"]}'  # já abre na edição
                        st.session_state.n_form_novo = n + 1
                        st.rerun()  # a tabela e a lista de edição mostram o serviço novo na hora
    with editar:
        with st.container(border=True):
            html('<span style="font-size:18px;font-weight:700">Editar ou excluir</span>')
            if not servicos:
                st.caption("Nenhum serviço cadastrado.")
                return
            opcoes = {f'{s["id"]} · {s["titulo"]}': s for s in servicos}
            if st.session_state.get("servico_pendente") in opcoes:  # escolhido na ação anterior (antes do rerun)
                st.session_state.servico_editar = st.session_state.pop("servico_pendente")
            escolhido = opcoes[st.selectbox("Serviço", list(opcoes), key="servico_editar")]
            with st.form(f"form_editar_{escolhido['id']}", border=False):
                mudancas = {}
                for campo, rotulo in CAMPOS:
                    atual = escolhido.get(campo) or ""
                    if campo == "categoria":
                        idx = categorias.index(atual) if atual in categorias else 0
                        mudancas[campo] = st.selectbox(rotulo, categorias, index=idx,
                                                       key=f"ed_{campo}_{escolhido['id']}")
                    elif campo == "descricao":
                        mudancas[campo] = st.text_area(rotulo, value=atual, max_chars=500, height=90,
                                                       key=f"ed_{campo}_{escolhido['id']}")
                    else:
                        mudancas[campo] = st.text_input(rotulo, value=atual, max_chars=200,
                                                        key=f"ed_{campo}_{escolhido['id']}")
                salvar = st.form_submit_button("Salvar alterações", type="primary")
            if salvar:
                novos = {k: v for k, v in mudancas.items() if v != (escolhido.get(k) or "")}
                if not novos:
                    st.info("Nada mudou.")
                else:
                    try:
                        r = cliente.atualizar_servico(escolhido["id"], novos)
                    except ErroAPI as erro:
                        st.error(str(erro))
                    else:
                        st.session_state.avisos_servicos = [("ok", "Alterações salvas.")]
                        st.session_state.servico_pendente = f'{r["id"]} · {r["titulo"]}'
                        st.rerun()
            confirmar = st.checkbox(f'Confirmo a exclusão do serviço {escolhido["id"]}', key="confirma_exclusao")
            if st.button("Excluir serviço", disabled=not confirmar):
                try:
                    cliente.excluir_servico(escolhido["id"])
                except ErroAPI as erro:
                    st.error(str(erro))
                else:
                    for chave in ("confirma_exclusao", "servico_editar"):
                        st.session_state.pop(chave, None)
                    st.session_state.avisos_servicos = [("ok", f'Serviço {escolhido["id"]} excluído.')]
                    st.rerun()


@st.cache_data(ttl=60, show_spinner=False)
def _frota() -> dict:
    return cliente.frota()


@st.cache_data(ttl=300, show_spinner=False)
def _energia(minutos: int, pessoas: int) -> dict:
    return cliente.simular_energia(minutos, pessoas)


def aba_frota_energia() -> None:
    esquerda, direita = st.columns([1.2, 1], gap="large")
    with esquerda:
        titulo("Frota: hoje × necessária", "Distribuição atual (sistema linear 4×4) e necessidade pela demanda "
               "do horário de pico (passageiros ÷ 40). Total fixo em 72 ônibus.")
        r = carregar(_frota)
        if r:
            linhas = []
            for reg, hoje, nec in zip(r["regioes"], r["atual"], r["necessario"]):
                linhas += [{"região": reg, "série": "Hoje", "ônibus": hoje},
                           {"região": reg, "série": "Necessário", "ônibus": nec}]
            df = pd.DataFrame(linhas)
            cores = alt.Scale(domain=["Hoje", "Necessário"], range=[COR["cinza_barra"], COR["azul"]])
            base = alt.Chart(df).encode(
                x=alt.X("região:N", sort=r["regioes"], title=None, axis=alt.Axis(labelAngle=0, labelFontSize=14)),
                xOffset=alt.XOffset("série:N", sort=["Hoje", "Necessário"]),
                y=alt.Y("ônibus:Q", title="ônibus"),
                tooltip=["região:N", "série:N", "ônibus:Q"])
            barras = base.mark_bar(cornerRadiusEnd=4, width={"band": 0.9}).encode(
                color=alt.Color("série:N", scale=cores))
            rotulos = base.mark_text(dy=-8, color=COR["texto"], fontSize=13,
                                     font="Atkinson Hyperlegible").encode(text="ônibus:Q")
            with st.container(border=True):
                st.altair_chart(eixo_limpo((barras + rotulos).properties(height=320)), use_container_width=True)
            tabela = pd.DataFrame({"Região": r["regioes"], "Hoje": r["atual"], "Necessário": r["necessario"],
                                   "Proposta": r["proposta"]})
            tabela["Diferença"] = tabela["Necessário"] - tabela["Hoje"]
            st.dataframe(tabela, hide_index=True, use_container_width=True)
            st.caption(r.get("aviso", ""))
    with direita:
        titulo("Energia: banho de uma família", "Simulador do trabalho de Energias Renováveis "
               "(premissas Enel SP, chuveiro de 5.500 W).")
        pessoas = st.segmented_control("Pessoas na casa", [1, 2, 3, 4, 5], default=3, key="energia_pessoas") or 3
        minutos = st.segmented_control("Minutos por banho", [5, 8, 10, 12, 15], default=10,
                                       key="energia_minutos") or 10
        e = carregar(_energia, minutos, pessoas)
        if e:
            p1, p2 = e["b_payback_anos"]
            ano = e["reais_mes_atual"] * 12
            linhas = [
                ("Hoje", f"{minutos} min por banho", reais(e["reais_mes_atual"]), reais(ano, False), "—", "—"),
                ("Banho curto", f'{numero_br(e["a_minutos"])} min por banho',
                 reais(e["reais_mes_atual"] - e["a_economia_reais_mes"]),
                 reais(ano - e["a_economia_reais_mes"] * 12, False), f'{e["a_economia_pct"]}%', "Imediato"),
                ("Aquecedor solar", "mesmo tempo de banho", reais(e["reais_mes_atual"] - e["b_economia_reais_mes"]),
                 reais(ano - e["b_economia_reais_mes"] * 12, False), f'{e["b_economia_pct"]}%',
                 f"{numero_br(p1)} a {numero_br(p2)} anos"),
            ]
            corpo = "".join(
                f'<tr><td><strong>{a}</strong><br><span class="cc-nota">{b}</span></td><td class="num">{c}</td>'
                f'<td class="num">{d}</td><td class="num" style="font-weight:700;color:{COR["verde"]}">{x}</td>'
                f'<td>{y}</td></tr>'
                for a, b, c, d, x, y in linhas)
            html(f'<div class="cc-cartao"><table class="cc-tabela"><thead><tr><th>Opção</th><th>R$/mês</th>'
                 f'<th>R$/ano</th><th>Economia</th><th>Retorno</th></tr></thead><tbody>{corpo}</tbody></table>'
                 f'<p class="cc-nota" style="margin:10px 0 0">{seguro(e.get("aviso", ""))}</p></div>')


def aba_atendimentos() -> None:
    titulo("Atendimentos do totem", "Registro anônimo: tema, tempo, tentativas, se resolveu, confiança e nota. "
           "Sem texto de mensagem, sem hora, sem identificação.")
    ind = carregar(cliente.indicadores, padrao={}) or {}
    csv = carregar(cliente.atendimentos_csv, padrao="")
    if ind:
        if ind.get("base") == "real":
            st.success(f'Base real: {ind["atendimentos_reais"]} atendimentos registrados pelo totem.',
                       icon=":material/verified:")
        else:
            st.info(ind.get("aviso", ""), icon=":material/science:")
    if csv:
        df = pd.read_csv(io.StringIO(csv))
        if df.empty:
            st.caption("O totem ainda não registrou atendimentos.")
        else:
            st.dataframe(df.rename(columns={"data": "Data", "tema": "Tema", "confianca_pontos": "Confiança",
                                            "tentativas": "Tentativas", "tempo_s": "Tempo (s)", "nota": "Nota",
                                            "resolveu": "Resolveu"}),
                         hide_index=True, use_container_width=True)
        st.download_button("Baixar CSV dos atendimentos", csv, file_name="atendimentos.csv", mime="text/csv",
                           type="primary")


# ---------------------------------------------------------------- página
tema.topo("Painel da Central", "Visão do gestor · indicadores, serviços, frota e energia",
          "Protótipo educacional: dados fictícios e simulados", cor_logo=COR["azul_escuro"])
geral, servicos_aba, frota_aba, atendimentos_aba = st.tabs(
    [":material/dashboard: Visão geral", ":material/list_alt: Serviços", ":material/directions_bus: Frota e energia",
     ":material/forum: Atendimentos"])
with geral:
    visao_geral()
with servicos_aba:
    aba_servicos()
with frota_aba:
    aba_frota_energia()
with atendimentos_aba:
    aba_atendimentos()
