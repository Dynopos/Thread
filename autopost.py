"""Auto post Threads: AI tulis ayat, kemudian post ke akaun Threads sendiri.

Dijalankan oleh GitHub Actions ikut jadual (lihat .github/workflows/autopost.yml).

Pembolehubah persekitaran:
  ANTHROPIC_API_KEY     kunci API Claude
  THREADS_ACCESS_TOKEN  token akses Threads (long-lived)
  DRY_RUN=true          jana ayat dan papar sahaja, tak post ke Threads
"""

import json
import os
import sys
import time
from pathlib import Path

import anthropic
import requests
import yaml

ROOT = Path(__file__).parent
CONFIG_FILE = ROOT / "config.yml"
HISTORY_FILE = ROOT / "history.json"

MODEL = "claude-opus-5-5"
THREADS_API = "https://graph.threads.net/v1.0"
MAX_CHARS = 500  # had Threads untuk satu post
HISTORY_KEEP = 60
HISTORY_IN_PROMPT = 15

SYSTEM_PROMPT = """You write organic posts for the user's own Threads account in Malaysia.

Rules:
- Write in the language and tone the user describes. Sound like a real person, not an ad.
- Hard limit: the post must be under {max_chars} characters, including spaces and emoji. Aim for 150-350.
- Output only the post text itself: no quotes, no labels, no explanation.
- Do not put any URL in the post unless the instructions say to include the link.
- Honesty: only describe personal experience that appears in "pengalaman_sebenar". Never invent
  testimonials, customer stories, sales numbers, results or statistics. If there is no real
  experience given, talk about the product's features or the reader's situation instead.
- Do not repeat the opening line, hook or angle of any recent post listed.
"""


def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_history():
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8") or "[]")
    return []


def save_history(history):
    HISTORY_FILE.write_text(
        json.dumps(history[-HISTORY_KEEP:], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def pick_next(cfg, history):
    """Gilir jenis post dan produk ikut post terakhir."""
    types = cfg["jenis_post"]
    products = cfg.get("produk") or []
    last = history[-1] if history else {}

    type_idx = (last.get("jenis_idx", -1) + 1) % len(types)
    post_type = types[type_idx]

    product_idx = last.get("produk_idx", -1)
    product = None
    if post_type.get("guna_produk") and products:
        product_idx = (product_idx + 1) % len(products)
        product = products[product_idx]
    return type_idx, post_type, product_idx, product


def build_prompt(cfg, post_type, product, history, link_in_post):
    profil = cfg["profil"]
    parts = [
        f"Niche akaun: {profil['niche']}",
        f"Sasaran pembaca: {profil['sasaran']}",
        f"Gaya bahasa: {profil['gaya_bahasa'].strip()}",
        "",
        f"Jenis post kali ini: {post_type['arahan']}",
    ]
    if product:
        parts += [
            "",
            "Produk:",
            yaml.safe_dump(
                {k: product.get(k) for k in ("nama", "harga", "kelebihan", "pengalaman_sebenar")},
                allow_unicode=True,
                sort_keys=False,
            ),
        ]
        if link_in_post:
            parts.append(f"Masukkan link ini sekali di hujung post: {product['link']}")
        else:
            parts.append("Jangan masukkan link dalam post.")
    rules = cfg.get("peraturan_tambahan") or []
    if rules:
        parts += ["", "Peraturan tambahan:"] + [f"- {r}" for r in rules]
    recent = [h["teks"] for h in history[-HISTORY_IN_PROMPT:] if h.get("teks")]
    if recent:
        parts += ["", "Post terkini (jangan ulang ayat pembuka atau idea yang sama):"]
        parts += [f"---\n{t}" for t in recent]
    parts += ["", "Tulis satu post sekarang."]
    return "\n".join(parts)


def generate_post(client, prompt):
    messages = [{"role": "user", "content": prompt}]
    for attempt in range(3):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT.format(max_chars=MAX_CHARS),
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=messages,
        )
        if response.stop_reason == "refusal":
            sys.exit(f"AI menolak permintaan: {response.stop_details}")
        text = "".join(b.text for b in response.content if b.type == "text").strip().strip('"')
        if text and len(text) <= MAX_CHARS:
            return text
        print(f"Cubaan {attempt + 1}: ayat {len(text)} aksara, minta AI pendekkan.")
        messages += [
            {"role": "assistant", "content": response.content},
            {
                "role": "user",
                "content": f"Terlalu panjang ({len(text)} aksara). Tulis semula di bawah "
                f"{MAX_CHARS - 50} aksara. Beri teks post sahaja.",
            },
        ]
    sys.exit("AI gagal tulis post yang cukup pendek selepas 3 cubaan.")


def threads_call(path, token, **params):
    resp = requests.post(
        f"{THREADS_API}/{path}", data={**params, "access_token": token}, timeout=60
    )
    if not resp.ok:
        sys.exit(f"Threads API ralat {resp.status_code} di {path}: {resp.text}")
    return resp.json()


def publish_text(token, text, reply_to_id=None):
    params = {"media_type": "TEXT", "text": text}
    if reply_to_id:
        params["reply_to_id"] = reply_to_id
    container = threads_call("me/threads", token, **params)
    time.sleep(5)  # beri masa Threads proses bekas sebelum publish
    published = threads_call("me/threads_publish", token, creation_id=container["id"])
    return published["id"]


def main():
    dry_run = os.environ.get("DRY_RUN", "").lower() in ("1", "true", "yes")
    cfg = load_config()
    history = load_history()

    type_idx, post_type, product_idx, product = pick_next(cfg, history)
    link_mode = (cfg.get("link") or {}).get("letak_di", "tiada")
    has_link = bool(product and product.get("link"))
    link_in_post = has_link and link_mode == "post"
    link_in_reply = has_link and link_mode == "komen"

    client = anthropic.Anthropic()
    text = generate_post(client, build_prompt(cfg, post_type, product, history, link_in_post))

    print("=" * 40)
    print(text)
    print("=" * 40)
    print(f"{len(text)} aksara | jenis #{type_idx + 1} | produk: {product['nama'] if product else '-'}")

    reply_text = None
    if link_in_reply:
        reply_text = f"{cfg['link'].get('ayat_komen', '').strip()} {product['link']}".strip()
        print(f"Komen: {reply_text}")

    if dry_run:
        print("DRY RUN: tidak post ke Threads.")
        return

    token = os.environ["THREADS_ACCESS_TOKEN"]
    post_id = publish_text(token, text)
    print(f"Berjaya post: {post_id}")

    reply_id = None
    if reply_text:
        time.sleep(10)
        reply_id = publish_text(token, reply_text, reply_to_id=post_id)
        print(f"Berjaya letak link dalam komen: {reply_id}")

    history.append(
        {
            "masa": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + " UTC",
            "jenis_idx": type_idx,
            "produk_idx": product_idx,
            "produk": product["nama"] if product else None,
            "post_id": post_id,
            "reply_id": reply_id,
            "teks": text,
        }
    )
    save_history(history)


if __name__ == "__main__":
    main()
