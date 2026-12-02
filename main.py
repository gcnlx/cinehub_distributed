from datetime import date, timedelta
from flask import Flask, render_template_string, request, redirect, url_for
import uuid

app = Flask(__name__)

FILEIRAS = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]
COLUNAS = list(range(1, 11))
TOTAL_ASSENTOS_SALA = len(FILEIRAS) * len(COLUNAS)  # 100 assentos
DIAS_SEMANA_PT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

def obter_datas_disponiveis(dias_a_frente=7):
    """Retorna lista de datas do dia atual até +7 dias (8 opções no total)."""
    hoje = date.today()
    datas = []
    for offset in range(dias_a_frente + 1):
        d = hoje + timedelta(days=offset)
        iso = d.isoformat()
        dia_semana = DIAS_SEMANA_PT[d.weekday()]
        rotulo_curto = d.strftime("%d/%m")
        if offset == 0:
            rotulo = f"Hoje ({rotulo_curto} - {dia_semana})"
        elif offset == 1:
            rotulo = f"Amanhã ({rotulo_curto} - {dia_semana})"
        else:
            rotulo = f"{dia_semana} ({rotulo_curto})"
        datas.append({"iso": iso, "rotulo": rotulo})
    return datas


def obter_ocupados_na_data(sessao, data_iso):
    """Obtem os ocupados por data da seção e retorna"""
    ocupados_por_data = sessao.setdefault("ocupados_por_data", {})
    return ocupados_por_data.setdefault(data_iso, [])

def calcular_assentos_livres(sessao, data_iso=None):
    """Verifica a partir dos assentos ocupados, quantos assentos estão livres"""
    if data_iso is None:
        data_iso = date.today().isoformat()
    ocupados_validos = {a.upper() for a in obter_ocupados_na_data(sessao, data_iso)}
    return max(0, TOTAL_ASSENTOS_SALA - len(ocupados_validos))

# Seções com três filmes
sessoes = [
    {
        "id": 1,
        "filme": "O Último Farol de Neblina",
        "imagem": "ultimo_farol.jpeg",
        "genero": "Mistério / Suspense",
        "classificacao": "14 anos",
        "sala": "Sala 1 (Som Dolby)",
        "horario": "19:15",
        "preco": 32.00,
        "ocupados_por_data": {
            date.today().isoformat(): ["A1", "A2", "C5", "C6", "F10"],
        },
        "sinopse": (
            "Em uma ilha isolada no norte, um meteorologista assume o turno de "
            "inverno num farol antigo e passa a captar sinais de rádio vindos de "
            "um navio desaparecido há três décadas."
        ),
    },
    {
        "id": 2,
        "filme": "Rota das Estrelas Perdidas",
        "imagem": "rota_das_estrelas.jpeg",
        "genero": "Ficção Científica / Aventura",
        "classificacao": "12 anos",
        "sala": "Sala 2 (IMAX)",
        "horario": "21:00",
        "preco": 38.00,
        "ocupados_por_data": {
            date.today().isoformat(): ["B4", "D7", "D8", "J1"],
        },
        "sinopse": (
            "Quando uma falha no salto hiperespacial deixa uma nave cargueira à "
            "deriva perto de uma estrela moribunda, a engenheira de bordo precisa "
            "improvisar uma rota de fuga antes que o casco ceda."
        ),
    },
    {
        "id": 3,
        "filme": "A Padaria do Tempo",
        "imagem": "padaria_tempo.jpeg",
        "genero": "Comédia / Fantasia",
        "classificacao": "Livre",
        "sala": "Sala 3",
        "horario": "16:30",
        "preco": 26.00,
        "ocupados_por_data": {
            date.today().isoformat(): ["E3", "E4"],
        },
        "sinopse": (
            "Um padeiro distraído descobre que cada fornada de pão doce altera "
            "levemente um detalhe do dia seguinte na cidade, provocando confusões "
            "divertidas enquanto tenta corrigir uma receita."
        ),
    },
]

ingressos_vendidos = []

# HTML com CSS e JS embutidos
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <title>CineHub - Programação e Ingressos</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #121212; color: #f5f5f5; margin: 0; padding: 20px; }
        .container { max-width: 950px; margin: auto; }
        h1, h2, h3 { color: #e50914; }
        .card { background-color: #1e1e1e; border-radius: 8px; padding: 20px; margin-bottom: 20px; border: 1px solid #333; }
        .card-flex { display: flex; gap: 20px; align-items: flex-start; }
        .poster { width: 170px; height: auto; border-radius: 6px; object-fit: cover; flex-shrink: 0; border: 1px solid #444; }
        .poster-comprar { width: 150px; height: auto; border-radius: 6px; object-fit: cover; flex-shrink: 0; border: 1px solid #444; }
        .card-info { flex: 1; }
        .btn { background-color: #e50914; color: white; padding: 10px 15px; text-decoration: none; border-radius: 5px; border: none; cursor: pointer; font-weight: bold; display: inline-block; }
        .btn:hover { background-color: #b20710; }
        .badge { background-color: #333; padding: 4px 8px; border-radius: 4px; font-size: 0.85em; color: #fff; }
        .sinopse { color: #cccccc; font-style: italic; margin: 12px 0; line-height: 1.5; }
        input, select { padding: 8px; margin: 5px 0 15px 0; width: 100%; max-width: 340px; border-radius: 4px; border: 1px solid #555; background: #2c2c2c; color: white; display: block; }
        .alerta { background-color: #d9534f; padding: 10px; border-radius: 5px; margin-bottom: 15px; font-weight: bold; }

        /* Seletor de datas */
        .datas-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
        .data-pill {
            padding: 8px 12px;
            border-radius: 6px;
            background-color: #252525;
            border: 1px solid #444;
            color: #eee;
            text-decoration: none;
            font-size: 0.9em;
            font-weight: bold;
        }
        .data-pill:hover { background-color: #333; }
        .data-pill.ativa { background-color: #e50914; border-color: #e50914; color: #fff; }

        /* Mapa interativo de assentos */
        .mapa-wrapper { background-color: #181818; border: 1px solid #333; border-radius: 8px; padding: 18px; margin: 15px 0 20px 0; }
        .tela-cinema {
            background: linear-gradient(to bottom, #e5e5e5, #888);
            color: #111;
            text-align: center;
            font-weight: bold;
            letter-spacing: 3px;
            padding: 8px;
            border-radius: 4px 4px 20px 20px;
            margin: 0 auto 20px auto;
            max-width: 520px;
            font-size: 0.85em;
            box-shadow: 0 4px 15px rgba(255, 255, 255, 0.15);
        }
        .legenda { display: flex; flex-wrap: wrap; gap: 18px; justify-content: center; margin-bottom: 16px; font-size: 0.9em; }
        .legenda-item { display: flex; align-items: center; gap: 7px; }
        .caixa-legenda { width: 18px; height: 18px; border-radius: 4px; display: inline-block; }
        .grid-scroll { overflow-x: auto; padding-bottom: 8px; }
        .mapa-grid { display: flex; flex-direction: column; gap: 8px; align-items: center; min-width: 480px; }
        .linha-assentos { display: flex; align-items: center; gap: 6px; }
        .label-fileira { width: 24px; text-align: center; font-weight: bold; color: #bbb; }
        .cadeira {
            width: 38px;
            height: 34px;
            border-radius: 6px 6px 3px 3px;
            border: none;
            font-size: 0.75em;
            font-weight: bold;
            color: #fff;
            transition: transform 0.12s ease, filter 0.12s ease;
        }
        .cadeira.disponivel {
            background-color: #28a745;
            cursor: pointer;
        }
        .cadeira.disponivel:hover {
            background-color: #218838;
            transform: scale(1.08);
        }
        .cadeira.ocupada {
            background-color: #dc3545;
            cursor: not-allowed;
            opacity: 0.85;
        }
        .cadeira.selecionada {
            background-color: #ffc107;
            color: #111;
            box-shadow: 0 0 0 2px #fff;
            transform: scale(1.08);
        }
        .assento-escolhido-info {
            text-align: center;
            margin-top: 14px;
            font-size: 0.95em;
            color: #ddd;
        }

        /* Pagamento */
        .pagamento-box { background-color: #252525; padding: 15px; border-radius: 6px; border: 1px solid #444; margin: 15px 0; max-width: 420px; }
        .linha-cartao { display: flex; gap: 10px; max-width: 358px; }
        .linha-cartao input { max-width: 100%; }
        .pix-codigo { background: #121212; padding: 10px; border: 1px dashed #28a745; color: #28a745; font-family: monospace; word-break: break-all; margin-top: 8px; border-radius: 4px; }

        @media (max-width: 650px) {
            .card-flex { flex-direction: column; }
            .poster, .poster-comprar { width: 100%; max-width: 240px; }
            .cadeira { width: 32px; height: 30px; font-size: 0.7em; }
        }
    </style>
</head>
<body>
<div class="container">
    <h1>CineHub</h1>
    <nav style="margin-bottom: 20px;">
        <a href="{{ url_for('index') }}" class="btn" style="background-color: #333;">Filmes em Cartaz</a>
        <a href="{{ url_for('meus_ingressos') }}" class="btn" style="background-color: #333;">Meus Ingressos ({{ total_ingressos }})</a>
    </nav>

    {% if erro %}
        <div class="alerta">{{ erro }}</div>
    {% endif %}

    {% if pagina == 'home' %}
        <h2>Programação ({{ data_selecionada_rotulo }})</h2>
        <div class="datas-bar">
            {% for d in datas_disponiveis %}
                <a href="{{ url_for('index', data=d.iso) }}" class="data-pill {% if d.iso == data_selecionada %}ativa{% endif %}">
                    {{ d.rotulo }}
                </a>
            {% endfor %}
        </div>

        {% for s in sessoes %}
        <div class="card card-flex">
            <img src="{{ url_for('static', filename=s.imagem) }}" alt="Cartaz de {{ s.filme }}" class="poster">
            <div class="card-info">
                <h3>{{ s.filme }} <span class="badge">{{ s.classificacao }}</span></h3>
                <p><strong>Gênero:</strong> {{ s.genero }} | <strong>Sala:</strong> {{ s.sala }}</p>
                <p class="sinopse">"{{ s.sinopse }}"</p>
                <p><strong>Data:</strong> {{ data_selecionada_rotulo }} | <strong>Horário:</strong> {{ s.horario }} | <strong>Valor:</strong> R$ {{ "%.2f"|format(s.preco) }}</p>
                <p><strong>Assentos livres:</strong> {{ s.assentos_disponiveis }} / {{ total_assentos_sala }}</p>
                {% if s.assentos_disponiveis > 0 %}
                    <a href="{{ url_for('comprar', sessao_id=s.id, data=data_selecionada) }}" class="btn">Comprar Ingresso</a>
                {% else %}
                    <span class="badge" style="background-color: #d9534f;">Esgotado</span>
                {% endif %}
            </div>
        </div>
        {% endfor %}

    {% elif pagina == 'comprar' %}
        <div class="card">
            <h2>Comprar Ingresso: {{ sessao.filme }}</h2>
            <div class="card-flex" style="margin-bottom: 15px;">
                <img src="{{ url_for('static', filename=sessao.imagem) }}" alt="Cartaz de {{ sessao.filme }}" class="poster-comprar">
                <div class="card-info">
                    <p><strong>Horário:</strong> {{ sessao.horario }} | <strong>Sala:</strong> {{ sessao.sala }}</p>
                    <p class="sinopse">"{{ sessao.sinopse }}"</p>
                    <p><strong>Valor unitário:</strong> R$ {{ "%.2f"|format(sessao.preco) }}</p>
                    <p><strong>Assentos disponíveis na data:</strong> {{ sessao.assentos_disponiveis }} de {{ total_assentos_sala }}</p>
                </div>
            </div>

            <form method="POST">
                <label>Escolha a Data da Sessão (Hoje até +7 dias):</label>
                <select name="data_sessao" id="data_sessao" onchange="trocarDataSessao(this.value)">
                    {% for d in datas_disponiveis %}
                        <option value="{{ d.iso }}" {% if d.iso == data_selecionada %}selected{% endif %}>
                            {{ d.rotulo }}
                        </option>
                    {% endfor %}
                </select>

                <label>Seu Nome Completo:</label>
                <input type="text" name="cliente" value="{{ cliente_form or '' }}" required placeholder="Ex: João Silva">

                <label>Mapa Interativo de Assentos (Fileiras A–J | Colunas 1–10):</label>
                <div class="mapa-wrapper">
                    <div class="tela-cinema">TELA DO CINEMA — {{ data_selecionada_rotulo }}</div>

                    <div class="legenda">
                        <div class="legenda-item">
                            <span class="caixa-legenda" style="background-color: #28a745;"></span>
                            <span>Disponível</span>
                        </div>
                        <div class="legenda-item">
                            <span class="caixa-legenda" style="background-color: #dc3545;"></span>
                            <span>Ocupada</span>
                        </div>
                        <div class="legenda-item">
                            <span class="caixa-legenda" style="background-color: #ffc107;"></span>
                            <span>Selecionada</span>
                        </div>
                    </div>

                    <div class="grid-scroll">
                        <div class="mapa-grid">
                            {% for fila in fileiras %}
                            <div class="linha-assentos">
                                <span class="label-fileira">{{ fila }}</span>
                                {% for col in colunas %}
                                    {% set codigo_assento = fila ~ col|string %}
                                    {% set esta_ocupada = codigo_assento in assentos_ocupados_data %}
                                    {% set esta_selecionada = (assento_selecionado == codigo_assento) and (not esta_ocupada) %}
                                    <button
                                        type="button"
                                        class="cadeira {% if esta_ocupada %}ocupada{% elif esta_selecionada %}disponivel selecionada{% else %}disponivel{% endif %}"
                                        data-assento="{{ codigo_assento }}"
                                        {% if esta_ocupada %}
                                            disabled
                                            title="Assento {{ codigo_assento }} (Ocupado)"
                                        {% else %}
                                            onclick="selecionarAssento('{{ codigo_assento }}')"
                                            title="Selecionar assento {{ codigo_assento }}"
                                        {% endif %}
                                    >
                                        {{ col }}
                                    </button>
                                {% endfor %}
                                <span class="label-fileira">{{ fila }}</span>
                            </div>
                            {% endfor %}
                        </div>
                    </div>

                    <div class="assento-escolhido-info">
                        Assento selecionado: <strong id="texto-assento-selecionado">{{ assento_selecionado or 'Nenhum' }}</strong>
                    </div>
                </div>

                <!-- Campo oculto preenchido ao clicar na cadeira no mapa -->
                <input type="hidden" name="assento" id="assento_input" value="{{ assento_selecionado or '' }}" required>

                <label>Tipo de Ingresso:</label>
                <select name="tipo">
                    <option value="Inteira">Inteira (R$ {{ "%.2f"|format(sessao.preco) }})</option>
                    <option value="Meia">Meia-Entrada (R$ {{ "%.2f"|format(sessao.preco / 2) }})</option>
                </select>

                <label>Forma de Pagamento:</label>
                <select name="metodo_pagamento" id="metodo_pagamento" onchange="alternarPagamento()">
                    <option value="Pix">Pix (Aprovação Instantânea)</option>
                    <option value="Cartão de Crédito">Cartão de Crédito</option>
                    <option value="Cartão de Débito">Cartão de Débito</option>
                </select>

                <!-- Bloco dinâmico para Pix -->
                <div id="box-pix" class="pagamento-box">
                    <strong>Pagamento via Pix</strong>
                    <p style="font-size: 0.9em; color: #ccc; margin: 5px 0;">
                        Copie o código abaixo ou pague no app do seu banco para liberar o ingresso imediatamente:
                    </p>
                    <div class="pix-codigo">{{ codigo_pix }}</div>
                </div>

                <!-- Bloco dinâmico para Cartão (Crédito/Débito) -->
                <div id="box-cartao" class="pagamento-box" style="display: none;">
                    <strong id="titulo-cartao">Dados do Cartão</strong>
                    <div style="margin-top: 10px;">
                        <label>Número do Cartão:</label>
                        <input type="text" name="numero_cartao" id="numero_cartao" maxlength="19" placeholder="0000 0000 0000 0000">

                        <label>Nome Impresso no Cartão:</label>
                        <input type="text" name="nome_cartao" id="nome_cartao" placeholder="JOAO SILVA">

                        <div class="linha-cartao">
                            <div style="flex: 1;">
                                <label>Validade:</label>
                                <input type="text" name="validade_cartao" id="validade_cartao" maxlength="5" placeholder="MM/AA">
                            </div>
                            <div style="flex: 1;">
                                <label>CVV:</label>
                                <input type="text" name="cvv_cartao" id="cvv_cartao" maxlength="4" placeholder="123">
                            </div>
                        </div>

                        <div id="box-parcelas">
                            <label>Parcelamento (Crédito):</label>
                            <select name="parcelas">
                                <option value="1x sem juros">1x sem juros</option>
                                <option value="2x sem juros">2x sem juros</option>
                                <option value="3x sem juros">3x sem juros</option>
                            </select>
                        </div>
                    </div>
                </div>

                <button type="submit" class="btn">Finalizar Pagamento e Gerar Ingresso</button>
                <a href="{{ url_for('index', data=data_selecionada) }}" class="btn" style="background-color: #555;">Cancelar</a>
            </form>
        </div>

        <script>
            function trocarDataSessao(novaData) {
                const url = new URL(window.location.href);
                url.searchParams.set("data", novaData);
                window.location.href = url.toString();
            }

            function selecionarAssento(codigo) {
                const inputAssento = document.getElementById("assento_input");
                const textoAssento = document.getElementById("texto-assento-selecionado");
                const todasCadeiras = document.querySelectorAll(".cadeira.disponivel");

                todasCadeiras.forEach(btn => btn.classList.remove("selecionada"));

                const botaoAlvo = document.querySelector(`.cadeira[data-assento="${codigo}"]`);
                if (botaoAlvo) {
                    botaoAlvo.classList.add("selecionada");
                }

                inputAssento.value = codigo;
                textoAssento.innerText = codigo;
            }

            function alternarPagamento() {
                const metodo = document.getElementById("metodo_pagamento").value;
                const boxPix = document.getElementById("box-pix");
                const boxCartao = document.getElementById("box-cartao");
                const boxParcelas = document.getElementById("box-parcelas");
                const tituloCartao = document.getElementById("titulo-cartao");

                const camposCartao = [
                    document.getElementById("numero_cartao"),
                    document.getElementById("nome_cartao"),
                    document.getElementById("validade_cartao"),
                    document.getElementById("cvv_cartao")
                ];

                if (metodo === "Pix") {
                    boxPix.style.display = "block";
                    boxCartao.style.display = "none";
                    camposCartao.forEach(campo => campo.required = false);
                } else {
                    boxPix.style.display = "none";
                    boxCartao.style.display = "block";
                    tituloCartao.innerText = "Dados do " + metodo;
                    camposCartao.forEach(campo => campo.required = true);

                    boxParcelas.style.display = (metodo === "Cartão de Crédito") ? "block" : "none";
                }
            }

            window.onload = alternarPagamento;
        </script>

    {% elif pagina == 'ingressos' %}
        <h2>Ingressos Comprados</h2>
        {% if ingressos %}
            {% for ing in ingressos %}
            <div class="card" style="border-left: 5px solid #28a745;">
                <h3>Código: {{ ing.codigo }}</h3>
                <p><strong>Filme:</strong> {{ ing.filme }} ({{ ing.sala }})</p>
                <p><strong>Data e Horário:</strong> {{ ing.data_rotulo }} às {{ ing.horario }}</p>
                <p><strong>Cliente:</strong> {{ ing.cliente }} | <strong>Assento:</strong> {{ ing.assento }}</p>
                <p><strong>Tipo:</strong> {{ ing.tipo }} | <strong>Valor Pago:</strong> R$ {{ "%.2f"|format(ing.valor_pago) }}</p>
                <p><strong>Pagamento:</strong> {{ ing.pagamento }} <span class="badge" style="background-color: #28a745;">Confirmado</span></p>
            </div>
            {% endfor %}
        {% else %}
            <p>Nenhum ingresso comprado até o momento.</p>
        {% endif %}
    {% endif %}
</div>
</body>
</html>
"""


def resolver_data_valida(data_param, datas_disponiveis):
    validas = {d["iso"]: d for d in datas_disponiveis}
    if data_param in validas:
        return validas[data_param]
    return datas_disponiveis[0]


@app.route("/")
def index():
    datas_disponiveis = obter_datas_disponiveis(7)
    data_info = resolver_data_valida(request.args.get("data"), datas_disponiveis)
    data_iso = data_info["iso"]

    sessoes_exibicao = []
    for s in sessoes:
        copia = dict(s)
        copia["assentos_disponiveis"] = calcular_assentos_livres(s, data_iso)
        sessoes_exibicao.append(copia)

    return render_template_string(
        HTML_TEMPLATE,
        pagina="home",
        sessoes=sessoes_exibicao,
        datas_disponiveis=datas_disponiveis,
        data_selecionada=data_iso,
        data_selecionada_rotulo=data_info["rotulo"],
        total_assentos_sala=TOTAL_ASSENTOS_SALA,
        total_ingressos=len(ingressos_vendidos),
    )


@app.route("/comprar/<int:sessao_id>", methods=["GET", "POST"])
def comprar(sessao_id):
    sessao = next((s for s in sessoes if s["id"] == sessao_id), None)
    if not sessao:
        return redirect(url_for("index"))

    datas_disponiveis = obter_datas_disponiveis(7)
    data_param = request.form.get("data_sessao") if request.method == "POST" else request.args.get("data")
    data_info = resolver_data_valida(data_param, datas_disponiveis)
    data_iso = data_info["iso"]

    assentos_validos = {f"{f}{c}" for f in FILEIRAS for c in COLUNAS}

    erro = None
    cliente_form = ""
    assento_selecionado = ""
    codigo_pix = f"FALSO{uuid.uuid4().hex[:6].upper()}"

    if request.method == "POST":
        cliente_form = request.form.get("cliente", "").strip()
        assento_selecionado = request.form.get("assento", "").strip().upper()
        tipo = request.form.get("tipo", "Inteira")
        metodo_pagamento = request.form.get("metodo_pagamento", "Pix")

        ocupados_data = obter_ocupados_na_data(sessao, data_iso)
        livres_data = calcular_assentos_livres(sessao, data_iso)

        if not cliente_form or not assento_selecionado:
            erro = "Preencha seu nome e clique em uma cadeira disponível no mapa."
        elif assento_selecionado not in assentos_validos:
            erro = "Assento inválido. Escolha uma cadeira entre A1 e J10."
        elif assento_selecionado in ocupados_data:
            erro = f"O assento {assento_selecionado} já está ocupado nessa data! Escolha outro."
        elif livres_data <= 0:
            erro = "Não há mais assentos disponíveis para esta sessão nessa data."
        elif metodo_pagamento not in ["Pix", "Cartão de Crédito", "Cartão de Débito"]:
            erro = "Método de pagamento inválido."
        else:
            detalhe_pagamento = metodo_pagamento

            if metodo_pagamento in ["Cartão de Crédito", "Cartão de Débito"]:
                numero_cartao = request.form.get("numero_cartao", "").replace(" ", "")
                nome_cartao = request.form.get("nome_cartao", "").strip()
                validade = request.form.get("validade_cartao", "").strip()
                cvv = request.form.get("cvv_cartao", "").strip()

                if not (numero_cartao.isdigit() and 13 <= len(numero_cartao) <= 19):
                    erro = "Número do cartão inválido. Informe entre 13 e 19 dígitos."
                elif not nome_cartao or len(validade) < 4 or not (cvv.isdigit() and len(cvv) in [3, 4]):
                    erro = "Verifique o nome, validade e CVV do cartão."
                else:
                    final_cartao = numero_cartao[-4:]
                    if metodo_pagamento == "Cartão de Crédito":
                        parcelas = request.form.get("parcelas", "1x sem juros")
                        detalhe_pagamento = f"Cartão de Crédito (final {final_cartao} - {parcelas})"
                    else:
                        detalhe_pagamento = f"Cartão de Débito (final {final_cartao})"

            if not erro:
                valor = sessao["preco"] if tipo == "Inteira" else sessao["preco"] / 2
                ocupados_data.append(assento_selecionado)

                novo_ingresso = {
                    "codigo": str(uuid.uuid4())[:8].upper(),
                    "cliente": cliente_form,
                    "filme": sessao["filme"],
                    "sala": sessao["sala"],
                    "data_iso": data_iso,
                    "data_rotulo": data_info["rotulo"],
                    "horario": sessao["horario"],
                    "assento": assento_selecionado,
                    "tipo": tipo,
                    "valor_pago": valor,
                    "pagamento": detalhe_pagamento,
                }
                ingressos_vendidos.append(novo_ingresso)
                return redirect(url_for("meus_ingressos"))

    sessao_contexto = dict(sessao)
    sessao_contexto["assentos_disponiveis"] = calcular_assentos_livres(sessao, data_iso)
    ocupados_atuais = obter_ocupados_na_data(sessao, data_iso)

    return render_template_string(
        HTML_TEMPLATE,
        pagina="comprar",
        sessao=sessao_contexto,
        datas_disponiveis=datas_disponiveis,
        data_selecionada=data_iso,
        data_selecionada_rotulo=data_info["rotulo"],
        assentos_ocupados_data=ocupados_atuais,
        fileiras=FILEIRAS,
        colunas=COLUNAS,
        total_assentos_sala=TOTAL_ASSENTOS_SALA,
        assento_selecionado=assento_selecionado,
        cliente_form=cliente_form,
        erro=erro,
        codigo_pix=codigo_pix,
        total_ingressos=len(ingressos_vendidos),
    )


@app.route("/ingressos")
def meus_ingressos():
    return render_template_string(
        HTML_TEMPLATE,
        pagina="ingressos",
        ingressos=ingressos_vendidos,
        total_ingressos=len(ingressos_vendidos),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
