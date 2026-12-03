"""Camada brasileira do google-maps-leads-br (adaptação da Liga da I.A, AGPL-3.0).

Modificado em 2026-12-03: arquivo novo, não existe no kit original.

Tudo aqui é Python puro, sem rede, exceto lookup_cnpj (BrasilAPI, só quando o usuário pede):
- telefone: celular ou fixo, e link wa.me para os celulares
- radar do site: WhatsApp publicado, chat/CRM já instalado, agendamento online, CNPJ do rodapé
- reclamações de atendimento nas avaliações (contagem por palavra-chave, sem LLM)
- score_ia: 0 a 100, quanto o negócio ganharia com automação de atendimento, com o motivo em texto
"""
import json, re, time, urllib.error, urllib.request

PHONE_FIELDS = ["telefone_tipo", "whatsapp"]
RADAR_FIELDS = ["whatsapp_site", "atendimento_site", "agendamento_online", "cnpj"]
CNPJ_FIELDS = ["razao_social", "porte", "abertura", "cnae", "situacao"]
SCORE_FIELDS = ["reclamacoes_atendimento", "score_ia", "motivo"]
NENHUM = "nenhum"  # o site abriu e não tinha; vazio quer dizer "não deu para saber"

# ── Telefone ─────────────────────────────────────────────────────────────────────
DDD = {11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28, 31, 32, 33, 34, 35, 37, 38,
       41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68, 69,
       71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92, 93, 94, 95, 96, 97, 98, 99}


def phone_br(raw):
    """(número nacional só com dígitos, tipo). Tipos: celular, fixo, 0800, numero_unico (4004-xxxx),
    internacional, ou "" quando não dá para ler. Aceita "+55 11 98765-4321", "(11) 3456-7890",
    "011 98765-4321", "0xx21 ..." e o que o Google Maps mostra."""
    s = (raw or "").strip()
    if not s:
        return "", ""
    d = re.sub(r"\D", "", s)
    if s.startswith("+") and not d.startswith("55"):
        return d, "internacional"
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if re.fullmatch(r"0[3589]00\d{6,7}", d):
        return d, "0800"
    if re.fullmatch(r"[34]00[0-9]\d{4}", d):
        return d, "numero_unico"
    if d.startswith("0") and len(d) in (13, 14):  # 0 + operadora + DDD + número
        d = d[3:]
    elif d.startswith("0") and len(d) in (11, 12):  # 0 + DDD + número
        d = d[1:]
    if len(d) == 11 and int(d[:2]) in DDD and d[2] == "9":
        return d, "celular"
    if len(d) == 10 and int(d[:2]) in DDD and d[2] in "2345":
        return d, "fixo"
    return d, ""


def phone_fields(row):
    """As colunas telefone_tipo e whatsapp (link wa.me só para celular) de uma linha."""
    d, tipo = phone_br(row.get("phone"))
    return {"telefone_tipo": tipo, "whatsapp": f"https://wa.me/55{d}" if tipo == "celular" else ""}


# ── Radar do site ────────────────────────────────────────────────────────────────
# Links de conversa no WhatsApp. O número fica no grupo 1; wa.me/message/ID não tem número.
_WA_PHONE = re.compile(r"(?:wa\.me/|(?:api|web)\.whatsapp\.com/send/?\?(?:[^\"'\s<>]{0,300}?&(?:amp;)?)?phone="
                       r"|whatsapp://send/?\?(?:[^\"'\s<>]{0,300}?&(?:amp;)?)?phone=)(?:%2B|\+)?(\d{10,15})", re.I)
_WA_SHORT = re.compile(r"wa\.me/message/([A-Z0-9]{6,32})", re.I)


def find_whatsapp(html):
    """Link wa.me do WhatsApp que o próprio site publica, ou ""."""
    if not html:
        return ""
    for m in _WA_PHONE.finditer(html):
        d, tipo = phone_br("+" + m.group(1))
        if tipo in ("celular", "fixo"):  # WhatsApp Business também roda em número fixo
            return f"https://wa.me/55{d}"
    m = _WA_SHORT.search(html)
    return f"https://wa.me/message/{m.group(1)}" if m else ""


# Chat, chatbot, central de atendimento e CRM com widget no site. Nome mostrado -> assinatura no HTML.
ATENDIMENTO = [
    ("JivoChat", r"code\.jivosite\.com|jivosite\.com/script|jivochat"),
    ("Tawk.to", r"embed\.tawk\.to"),
    ("Zendesk", r"static\.zdassets\.com|zopim"),
    ("Intercom", r"widget\.intercom\.io|intercomcdn"),
    ("HubSpot", r"js\.hs-scripts\.com|js\.usemessages\.com|js\.hsforms\.net"),
    ("Crisp", r"client\.crisp\.chat"),
    ("Tidio", r"code\.tidio\.co"),
    ("Drift", r"js\.driftt\.com"),
    ("Blip", r"blip\.ai|blipchat|takenet\.com\.br"),
    ("Kommo", r"kommo\.com|amocrm\."),
    ("RD Station", r"rdstation|d335luupugsy2\.cloudfront\.net"),
    ("Octadesk", r"octadesk"),
    ("Huggy", r"huggy\.(?:app|io)"),
    ("Zenvia", r"zenvia"),
    ("ManyChat", r"manychat"),
    ("Leadster", r"leadster\.com\.br"),
    ("Chatwoot", r"chatwoot"),
    ("Smartsupp", r"smartsuppchat|smartsupp\.com"),
    ("Freshchat", r"wchat\.freshchat\.com|freshchat"),
]
# O botão flutuante de WhatsApp (Joinchat, Click to Chat...) não entra aqui: é atendimento manual, e o número
# dele já sai em whatsapp_site.
AGENDAMENTO = [
    ("Doctoralia", r"doctoralia"),
    ("Calendly", r"calendly\.com"),
    ("Cal.com", r"cal\.com/"),
    ("Trinks", r"trinks\.com"),
    ("Booksy", r"booksy\.com"),
    ("Simples Agenda", r"simplesagenda"),
    ("Avec", r"avec\.(?:app|beauty)|salaovip"),
    ("Feegow", r"feegow"),
    ("iClinic", r"iclinic"),
    ("BoaConsulta", r"boaconsulta"),
    ("Google Agenda", r"calendar\.app\.google|calendar\.google\.com/calendar/appointments"),
    # "Agende sua consulta" quase sempre é um botão de WhatsApp; só a palavra "online" indica agenda de verdade.
    ("Agendamento no site", r"agend(?:e|ar|amento)\s+on-?line"),
]
_ATEND = [(n, re.compile(rx, re.I)) for n, rx in ATENDIMENTO]
_AGENDA = [(n, re.compile(rx, re.I)) for n, rx in AGENDAMENTO]


def _found(html, rules):
    return "; ".join(n for n, rx in rules if rx.search(html)) or NENHUM


# ── CNPJ ─────────────────────────────────────────────────────────────────────────
# Desde julho de 2026 a Receita emite CNPJ alfanumérico: 12 caracteres [0-9A-Z] e 2 dígitos verificadores.
_CNPJ_FMT = re.compile(r"(?<![0-9A-Z])([0-9A-Z]{2})\.([0-9A-Z]{3})\.([0-9A-Z]{3})/([0-9A-Z]{4})-(\d{2})(?![0-9])")
_CNPJ_RAW = re.compile(r"CNPJ\s*(?:n[º°o.]*\s*)?:?\s*(\d{14})(?!\d)", re.I)
_TAGS = re.compile(r"<(script|style)\b[^>]{0,1000}>.{0,200000}?</\1>|<[^>]{0,2000}>", re.I | re.S)


def _dv(base):
    """Os dois dígitos verificadores de 12 caracteres (valor = código ASCII - 48, que vale para letras e números)."""
    out = ""
    for weights in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        r = sum((ord(c) - 48) * w for c, w in zip(base + out, weights)) % 11
        out += "0" if r < 2 else str(11 - r)
    return out


def cnpj_valid(cnpj):
    c = re.sub(r"[./\-\s]", "", (cnpj or "").upper())
    return (bool(re.fullmatch(r"[0-9A-Z]{12}\d{2}", c)) and len(set(c)) > 1 and _dv(c[:12]) == c[12:])


def fmt_cnpj(c):
    c = re.sub(r"[./\-\s]", "", c.upper())
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def find_cnpj(html):
    """Primeiro CNPJ válido (dígito verificador conferido) no texto da página, formatado, ou ""."""
    if not html:
        return ""
    text = _TAGS.sub(" ", html)
    for m in _CNPJ_FMT.finditer(text.upper()):
        c = "".join(m.groups())
        if cnpj_valid(c):
            return fmt_cnpj(c)
    for m in _CNPJ_RAW.finditer(text):
        if cnpj_valid(m.group(1)):
            return fmt_cnpj(m.group(1))
    return ""


def radar_site(html):
    """As colunas do radar a partir da página inicial já baixada. Sem página, tudo vazio (desconhecido)."""
    if not html:
        return dict.fromkeys(RADAR_FIELDS, "")
    return {"whatsapp_site": find_whatsapp(html), "atendimento_site": _found(html, _ATEND),
            "agendamento_online": _found(html, _AGENDA), "cnpj": find_cnpj(html)}


# ── BrasilAPI ────────────────────────────────────────────────────────────────────
BRASILAPI = "https://brasilapi.com.br/api/cnpj/v1/"
UA = "google-maps-leads-br (+https://github.com/Liga-da-I-A/google-maps-leads-br)"
_PORTE = {"MICRO EMPRESA": "ME", "EMPRESA DE PEQUENO PORTE": "EPP", "DEMAIS": "DEMAIS"}


def _get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(1 << 20).decode("utf-8", "replace"))


def cnpj_row(data):
    """Os campos públicos que interessam para qualificar a empresa. O quadro de sócios, o e-mail e o
    telefone da Receita ficam de fora: são dado pessoal ou, muitas vezes, do contador."""
    if not isinstance(data, dict):
        return dict.fromkeys(CNPJ_FIELDS, "")
    porte = "MEI" if data.get("opcao_pelo_mei") is True else _PORTE.get(str(data.get("porte") or "").upper(),
                                                                          str(data.get("porte") or "").title())
    cnae = " ".join(str(x) for x in (data.get("cnae_fiscal"), data.get("cnae_fiscal_descricao")) if x)
    return {"razao_social": str(data.get("razao_social") or ""), "porte": porte,
            "abertura": str(data.get("data_inicio_atividade") or ""), "cnae": cnae,
            "situacao": str(data.get("descricao_situacao_cadastral") or "").upper()}


def lookup_cnpj(cnpj, get=_get_json, tries=3, wait=2.0):
    """Dados públicos do CNPJ na BrasilAPI (gratuita, sem chave). Em 429 espera e tenta de novo.
    Devolve os CNPJ_FIELDS, vazios quando a consulta falha."""
    digits = re.sub(r"[./\-\s]", "", (cnpj or "").upper())
    if not cnpj_valid(digits):
        return dict.fromkeys(CNPJ_FIELDS, "")
    for i in range(tries):
        try:
            return cnpj_row(get(BRASILAPI + digits))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return dict.fromkeys(CNPJ_FIELDS, "")
            if e.code != 429 and e.code < 500:
                break
        except (OSError, ValueError):
            pass
        time.sleep(wait * (i + 1))
    return dict.fromkeys(CNPJ_FIELDS, "")


# ── Avaliações e score ───────────────────────────────────────────────────────────
DOR = re.compile(r"demor|n[aã]o (?:me )?(?:atend|respond|retorn)|ningu[eé]m (?:atend|respond)|sem resposta"
                 r"|n[aã]o consegu\w* (?:falar|contato|agendar|marcar)|dif[ií]cil (?:falar|contato|agendar)"
                 r"|liguei v[aá]rias|esperei|vácuo|vacuo|visualiz\w* e n[aã]o", re.I)


def complaints(user_reviews):
    """Quantas das avaliações lidas reclamam de atendimento (demora, ninguém responde...)."""
    try:
        reviews = json.loads(user_reviews) if isinstance(user_reviews, str) else (user_reviews or [])
    except ValueError:
        return 0
    return sum(1 for r in reviews if isinstance(r, dict) and DOR.search(str(r.get("Description") or "")))


def _num(v, kind=float):
    try:
        return kind(str(v).replace(",", "."))
    except ValueError:
        return kind(0)


def score(r):
    """(score 0-100, motivo). Quanto o negócio ganharia com automação de atendimento:
    procura (avaliações), atendimento manual (sem chat, sem agendamento), canal pronto (WhatsApp)
    e dor (reclamações de atendimento, nota). Heurística: serve para ordenar a lista, não para decidir sozinha."""
    s, why = 0, []
    n = _num(r.get("review_count"), int)
    pts = 30 if n >= 300 else 22 if n >= 100 else 14 if n >= 30 else 6 if n >= 10 else 0
    if pts:
        s += pts
        why.append(f"{n} avaliações")
    atend, site = r.get("atendimento_site") or "", r.get("website")
    if not site:
        s += 15
        why.append("sem site")
    elif atend == NENHUM:
        s += 20
        why.append("sem chat no site")
    if not r.get("reservations") and (not site or r.get("agendamento_online") == NENHUM):
        s += 10
        why.append("sem agendamento online")
    if r.get("whatsapp_site"):
        s += 15
        why.append("WhatsApp no site")
    elif (r.get("telefone_tipo") or phone_fields(r)["telefone_tipo"]) == "celular":
        s += 15
        why.append("celular no Maps")
    c = _num(r.get("reclamacoes_atendimento"), int)
    if c:
        s += 20 if c >= 3 else 10
        why.append(f"{c} reclamaç{'ões' if c > 1 else 'ão'} de atendimento")
    rating = _num(r.get("review_rating"))
    if 0 < rating < 4.3 and n >= 20:
        s += 5
        why.append(f"nota {rating:.1f}".replace(".", ","))
    if atend and atend != NENHUM:
        why.append(f"já usa {atend}")
    return min(s, 100), " · ".join(why)


def enrich(r, radar=True):
    """Acrescenta à linha as colunas de telefone e, com radar, reclamações, score_ia e motivo."""
    r.update(phone_fields(r))
    if radar:
        r["reclamacoes_atendimento"] = str(complaints(r.get("user_reviews"))) if r.get("user_reviews") else ""
        r["score_ia"], r["motivo"] = score(r)
    return r
