"""
Slack Digest — Resumen diario/semanal con Claude AI
Envía un resumen compacto por email a nazareno.rapisardi@mercadolibre.com

Uso:
  python slack_digest.py --mode daily    # Resumen del día (lun-vie 20hs)
  python slack_digest.py --mode weekly   # Resumen de la semana (viernes 20hs)
"""

import os
import re
import sys
import time
import argparse
import smtplib
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from collections import defaultdict
from pathlib import Path

# Load .env from script directory before reading env vars
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ[_k.strip()] = _v.strip()

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import anthropic

# ─── CONFIGURACIÓN ─────────────────────────────────────────────────────────────
SLACK_TOKEN   = os.environ.get("SLACK_TOKEN", "")
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

EMAIL_TO      = "nazareno.rapisardi@mercadolibre.com"
EMAIL_FROM    = os.environ.get("EMAIL_FROM", "")       # tu Gmail
EMAIL_PASS    = os.environ.get("EMAIL_APP_PASS", "")   # app password de Gmail

MAX_CHANNEL_MEMBERS = 50    # canales con más de esto se ignoran
MAX_MESSAGES_PER_CH = 300   # límite de mensajes por canal a procesar

# ─── CANAL FIJO — siempre incluido (aunque supere MAX_CHANNEL_MEMBERS) ─────────
CHANNELS_ALWAYS_INCLUDE = {
    "claude-code",
}

# ─── CANALES EXCLUIDOS — nunca aparecen en el digest ───────────────────────────
CHANNELS_EXCLUDE = {
    "anuncios",
    "bdc-mlm-scorenohit",
    "bvs-base-full",
    "cm-friends-and-family-linea-sellers",
    "co-working-day-city-bell-",
    "competitive_newsletter",
    "credits-assets",
    "fintech-query-builder",
    "help-fintech",
    "liceo",
    "meli-games-blackk",
    "meli-id-cross-sponsors",
    "meli_id_vision_negocio",
    "mkt-news-competitors",
    "mpmx-wbr",
    "orquestador-historias-negocio",
    "tech-websec",
    "wr-comunicaciones-producto",
}
# ───────────────────────────────────────────────────────────────────────────────


def get_time_range(mode: str) -> tuple[float, float]:
    """Devuelve (since_ts, until_ts) en epoch según el modo."""
    now = datetime.datetime.now()
    if mode == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    else:  # weekly
        # Lunes de la semana actual
        start = now - datetime.timedelta(days=now.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.timestamp(), now.timestamp()


def get_my_user_id(client: WebClient) -> str:
    resp = client.auth_test()
    return resp["user_id"]


def slack_api_call_with_retry(fn, **kwargs):
    """Llama a una función de Slack con reintentos en caso de rate limit. Máx 3 intentos."""
    for attempt in range(3):
        try:
            return fn(**kwargs)
        except SlackApiError as e:
            if e.response.get("error") == "ratelimited":
                wait = int(e.response.headers.get("Retry-After", 60))
                wait = min(wait, 90)  # máx 90s de espera
                print(f"  Rate limited, esperando {wait}s... (intento {attempt+1}/3)")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Rate limit persistente tras 3 intentos. Intentá más tarde.")


def get_relevant_channels(client: WebClient, my_user_id: str) -> list[dict]:
    """Devuelve canales donde el usuario es miembro.

    Reglas:
    - CHANNELS_ALWAYS_INCLUDE: siempre presentes (ignorar límite de miembros, DMs excluidos).
    - CHANNELS_EXCLUDE: nunca aparecen.
    - DMs (is_im=True): excluidos.
    - Canales con > MAX_CHANNEL_MEMBERS miembros: excluidos (salvo always_include).
    """
    channels = []
    cursor = None
    while True:
        resp = slack_api_call_with_retry(
            client.users_conversations,
            user=my_user_id,
            types="public_channel,private_channel,im",
            limit=200,
            cursor=cursor,
            exclude_archived=True,
        )
        for ch in resp["channels"]:
            is_im = ch.get("is_im", False)
            name = ch.get("name") or ch.get("user") or ch["id"]
            member_count = ch.get("num_members", 0)

            # DMs siempre excluidos
            if is_im:
                continue

            # Canales en lista de exclusión → skip
            if name in CHANNELS_EXCLUDE:
                continue

            # Canales always_include → agregar sin importar miembros
            if name in CHANNELS_ALWAYS_INCLUDE:
                channels.append({
                    "id": ch["id"],
                    "name": name,
                    "is_im": False,
                    "members": member_count,
                })
                continue

            # Filtro normal por cantidad de miembros
            if member_count > MAX_CHANNEL_MEMBERS:
                continue

            channels.append({
                "id": ch["id"],
                "name": name,
                "is_im": False,
                "members": member_count,
            })
        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    return channels


def fetch_messages(client: WebClient, channel_id: str, oldest: float, latest: float) -> list[dict]:
    """Trae todos los mensajes de un canal en el rango dado."""
    messages = []
    cursor = None
    while True:
        try:
            resp = slack_api_call_with_retry(
                client.conversations_history,
                channel=channel_id,
                oldest=str(oldest),
                latest=str(latest),
                limit=200,
                cursor=cursor,
            )
        except SlackApiError as e:
            if e.response["error"] in ("channel_not_found", "not_in_channel", "missing_scope"):
                break
            raise
        messages.extend(resp.get("messages", []))
        if not resp.get("has_more") or len(messages) >= MAX_MESSAGES_PER_CH:
            break
        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
        time.sleep(0.5)  # rate limit
    return messages[:MAX_MESSAGES_PER_CH]


def resolve_users(client: WebClient, messages: list[dict]) -> dict[str, str]:
    """Devuelve {user_id: display_name} para los usuarios encontrados."""
    user_ids = {m.get("user") for m in messages if m.get("user")}
    names = {}
    for uid in user_ids:
        try:
            info = client.users_info(user=uid)
            profile = info["user"]["profile"]
            names[uid] = profile.get("display_name") or profile.get("real_name") or uid
        except SlackApiError:
            names[uid] = uid
        time.sleep(0.3)
    return names


def format_messages(messages: list[dict], user_names: dict[str, str]) -> str:
    """Convierte lista de mensajes a texto plano."""
    lines = []
    for m in reversed(messages):  # cronológico
        if m.get("subtype") in ("channel_join", "channel_leave", "bot_message"):
            continue
        text = m.get("text", "").strip()
        if not text:
            continue
        # Remover menciones y formateo Slack
        text = re.sub(r"<@[A-Z0-9]+>", lambda x: "@" + user_names.get(x.group()[2:-1], "?"), text)
        text = re.sub(r"<#[A-Z0-9]+\|([^>]+)>", r"#\1", text)
        text = re.sub(r"<https?://[^|>]+\|([^>]+)>", r"\1", text)
        text = re.sub(r"<https?://[^>]+>", "[link]", text)
        author = user_names.get(m.get("user", ""), "?")
        ts = datetime.datetime.fromtimestamp(float(m["ts"])).strftime("%H:%M")
        lines.append(f"[{ts}] {author}: {text}")
    return "\n".join(lines)


def summarize_channel(client_ai: anthropic.Anthropic, channel_name: str, content: str, mode: str) -> str:
    """Llama a Claude para resumir un canal."""
    period = "el día de hoy" if mode == "daily" else "esta semana"
    prompt = f"""Sos un asistente que resume conversaciones de Slack para un manager de producto de Mercado Pago.

Canal: #{channel_name}
Período: {period}

Conversación:
{content}

Generá un resumen ULTRA compacto (máximo 4 bullets) con:
- Solo los puntos accionables, decisiones tomadas o alertas importantes
- Ignorá saludos, off-topic y charla sin valor
- Si no hay nada relevante, respondé exactamente: "Sin novedades relevantes."
- Formato: bullet points en español, sin título"""

    resp = client_ai.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()


def generate_global_summary(client_ai: anthropic.Anthropic, channel_summaries: dict[str, str], mode: str) -> str:
    """Genera un resumen ejecutivo global."""
    period = "hoy" if mode == "daily" else "esta semana"
    combined = "\n\n".join(f"#{ch}:\n{s}" for ch, s in channel_summaries.items() if s != "Sin novedades relevantes.")
    if not combined:
        return "No hubo actividad relevante en tus canales."

    prompt = f"""Tenés los resúmenes de los canales de Slack de {period}.

{combined}

Generá un resumen ejecutivo en 3-5 bullets con los puntos MÁS importantes del día.
Sé muy conciso. Solo lo que un manager necesita saber para tomar decisiones o dar seguimiento.
En español."""

    resp = client_ai.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()


def build_html_email(mode: str, global_summary: str, channel_summaries: dict[str, str], date_str: str) -> str:
    mode_label = "Diario" if mode == "daily" else "Semanal"
    channels_html = ""
    for ch, summary in channel_summaries.items():
        if summary == "Sin novedades relevantes.":
            continue
        bullets = summary.replace("\n", "<br>")
        channels_html += f"""
        <div style="margin-bottom:16px;">
          <div style="font-weight:600;color:#333;margin-bottom:4px;">#{ch}</div>
          <div style="color:#555;font-size:14px;line-height:1.6;">{bullets}</div>
        </div>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f4f4f4;padding:24px;">
  <div style="max-width:640px;margin:0 auto;background:#fff;border-radius:8px;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.1);">
    <div style="background:#1264A3;padding:20px 28px;">
      <div style="color:#fff;font-size:20px;font-weight:700;">Slack Digest {mode_label}</div>
      <div style="color:#a8cce0;font-size:13px;margin-top:4px;">{date_str}</div>
    </div>
    <div style="padding:24px 28px;">
      <div style="background:#f0f7ff;border-left:4px solid #1264A3;padding:16px;border-radius:4px;margin-bottom:24px;">
        <div style="font-weight:700;color:#1264A3;margin-bottom:8px;">Resumen Ejecutivo</div>
        <div style="color:#333;font-size:14px;line-height:1.7;">{global_summary.replace(chr(10), '<br>')}</div>
      </div>
      <div style="font-weight:700;color:#333;margin-bottom:12px;font-size:15px;">Por Canal</div>
      {channels_html if channels_html else '<p style="color:#999;">Sin novedades en canales individuales.</p>'}
    </div>
    <div style="background:#f9f9f9;padding:12px 28px;text-align:center;color:#aaa;font-size:12px;">
      Generado automáticamente por Claude · Slack Digest
    </div>
  </div>
</body></html>"""


def send_email(subject: str, html_body: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_FROM, EMAIL_PASS)
        server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["daily", "weekly"], required=True)
    args = parser.parse_args()

    if not SLACK_TOKEN:
        print("ERROR: Falta SLACK_TOKEN en variables de entorno.")
        sys.exit(1)
    if not ANTHROPIC_KEY:
        print("ERROR: Falta ANTHROPIC_API_KEY en variables de entorno.")
        sys.exit(1)
    if not EMAIL_FROM or not EMAIL_PASS:
        print("ERROR: Faltan EMAIL_FROM o EMAIL_APP_PASS en variables de entorno.")
        sys.exit(1)

    print(f"[slack-digest] Modo: {args.mode}")
    slack = WebClient(token=SLACK_TOKEN)
    ai    = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

    oldest, latest = get_time_range(args.mode)
    my_id = get_my_user_id(slack)
    print(f"[slack-digest] Usuario: {my_id}")

    channels = get_relevant_channels(slack, my_id)
    print(f"[slack-digest] Canales relevantes: {len(channels)}")

    channel_summaries = {}
    for ch in channels:
        print(f"  -> #{ch['name']} ({ch['members']} miembros)...")
        msgs = fetch_messages(slack, ch["id"], oldest, latest)
        if not msgs:
            continue
        user_names = resolve_users(slack, msgs)
        text = format_messages(msgs, user_names)
        if len(text) < 50:
            continue
        summary = summarize_channel(ai, ch["name"], text, args.mode)
        channel_summaries[ch["name"]] = summary
        time.sleep(0.3)

    if not channel_summaries:
        print("[slack-digest] Sin actividad relevante. No se envía email.")
        return

    global_summary = generate_global_summary(ai, channel_summaries, args.mode)
    now_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    mode_label = "Diario" if args.mode == "daily" else "Semanal"
    subject = f"Slack Digest {mode_label} — {now_str}"
    html = build_html_email(args.mode, global_summary, channel_summaries, now_str)

    send_email(subject, html)
    print(f"[slack-digest] Email enviado a {EMAIL_TO}")


if __name__ == "__main__":
    main()
