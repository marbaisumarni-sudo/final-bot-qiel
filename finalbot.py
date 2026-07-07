from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import requests
import subprocess
import os
import re
import io
import base64
from PIL import Image, ImageEnhance

# ============ TOKEN BOT ============
TOKEN = "8696101851:AAFxtbvMgcF1GFFqeLeJjOhAKAquJ0XQ89s"

# ============ FUNGSI UMUM ============
def detect_platform(url):
    if "tiktok.com" in url:
        return "tiktok"
    elif "youtube.com" in url or "youtu.be" in url:
        return "youtube"
    return None

# ============ IP LOOKUP ============
def lookup_ip(ip: str) -> dict | None:
    try:
        api_url = f"http://ip-api.com/json/{ip}?fields=status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,query"
        resp = requests.get(api_url, timeout=10)
        data = resp.json()
        if data.get("status") == "success":
            return data
        return None
    except:
        return None

def format_ip_result(data: dict) -> str:
    return f"""
🌍 *IP LOOKUP SUPER AKURAT* 🌍

📌 *IP:* `{data['query']}`
🏙️ *Kota:* {data['city']}
🏘️ *Wilayah:* {data['regionName']} ({data['region']})
🌐 *Negara:* {data['country']} {data['countryCode']}
📮 *Kode Pos:* {data['zip']}
🗺️ *Koordinat:* {data['lat']}, {data['lon']}
⏰ *Zona Waktu:* {data['timezone']}

📡 *ISP:* {data['isp']}
🏢 *Organisasi:* {data['org']}
🔢 *ASN:* {data['as']} ({data['asname']})

✅ *Akurat • Anti nyasar • Data lengkap!*
"""

# ============ DOWNLOADER ============
async def download_tiktok(url: str):
    try:
        api_url = f"https://www.tikwm.com/api/?url={url}"
        resp = requests.get(api_url, timeout=15).json()
        if resp.get("code") == 0:
            return resp["data"]["play"], None
        return None, "Gagal mengambil video TikTok."
    except:
        return None, "Error download TikTok."

async def download_youtube(url: str):
    filename = "yt_video.mp4"
    if os.path.exists(filename):
        os.remove(filename)

    cmd = [
        "yt-dlp",
        "-f", "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]",
        "-o", filename,
        "--no-check-certificate",
        "--merge-output-format", "mp4",
        "--no-warnings",
        url
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)
        if os.path.exists(filename):
            size_mb = os.path.getsize(filename) / (1024 * 1024)
            if size_mb > 50:
                os.remove(filename)
                return None, f"Video kebesaran ({size_mb:.1f} MB). Maksimal 50 MB."
            return filename, None
        return None, "Gagal mengunduh video."
    except subprocess.TimeoutExpired:
        return None, "Download timeout (terlalu lama)."
    except subprocess.CalledProcessError:
        return None, "Error download. Link mungkin tidak valid."
    except Exception as e:
        return None, f"Error: {str(e)}"

# ============ SPOTIFY SEARCH & DOWNLOAD ============
def search_spotify(query: str) -> dict | None:
    """Cari lagu di Spotify via API gratis"""
    try:
        # Pakai API spotifydown.com untuk search
        resp = requests.get(
            f"https://api.spotifydown.com/search?query={query}",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )
        data = resp.json()
        if data.get("success") and data.get("data"):
            return data["data"][0]  # Ambil hasil pertama
        return None
    except:
        return None

def download_spotify(track_id: str) -> str | None:
    """Download lagu Spotify via API gratis"""
    try:
        # Pakai API spotifydown.com untuk download
        resp = requests.get(
            f"https://api.spotifydown.com/download/{track_id}",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )
        data = resp.json()
        if data.get("success") and data.get("data"):
            return data["data"]["url"]
        return None
    except:
        return None

async def download_spotify_mp3(url: str, judul: str) -> tuple[str | None, str | None]:
    """Download MP3 dari URL Spotify langsung"""
    filename = f"{judul.replace(' ', '_')}.mp3"
    filename = re.sub(r'[^\w\-_\.]', '', filename)
    
    if os.path.exists(filename):
        os.remove(filename)
    
    cmd = [
        "yt-dlp",
        "-x", "--audio-format", "mp3",
        "--audio-quality", "128K",
        "-o", filename,
        "--no-check-certificate",
        "--no-warnings",
        url
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
        if os.path.exists(filename):
            size_mb = os.path.getsize(filename) / (1024 * 1024)
            if size_mb > 50:
                os.remove(filename)
                return None, f"File kebesaran ({size_mb:.1f} MB). Maksimal 50 MB."
            return filename, None
        return None, "Gagal mengunduh lagu."
    except subprocess.TimeoutExpired:
        return None, "Download timeout (terlalu lama)."
    except subprocess.CalledProcessError:
        return None, "Error download. Coba lagu lain."
    except Exception as e:
        return None, f"Error: {str(e)}"

# ============ UPLOAD GAMBAR ============
def upload_to_imgbb(image_bytes: bytes, filename="image.jpg") -> str | None:
    try:
        encoded = base64.b64encode(image_bytes).decode("utf-8")
        resp = requests.post(
            "https://api.imgbb.com/1/upload",
            data={"image": encoded},
            timeout=30
        )
        data = resp.json()
        if data.get("success"):
            return data["data"]["url"]
        return None
    except Exception as e:
        print(f"Upload error: {e}")
        return None

def upscale_image(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes))
    w, h = img.size
    max_size = 4000
    if w * 2 > max_size or h * 2 > max_size:
        scale = min(max_size / w, max_size / h)
        new_w, new_h = int(w * scale), int(h * scale)
    else:
        new_w, new_h = w * 2, h * 2
    
    img = img.resize((new_w, new_h), Image.LANCZOS)
    enhancer = ImageEnhance.Sharpness(img)
    img = enhancer.enhance(2.0)
    output = io.BytesIO()
    img.save(output, format="JPEG", quality=95)
    output.seek(0)
    return output.read()

def convert_to_jpg(image_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    output = io.BytesIO()
    img.save(output, format="JPEG", quality=90)
    output.seek(0)
    return output.read()

# ============ CEK NOMOR HP ============
def cek_nomor(nomor: str) -> dict | None:
    try:
        nomor = nomor.replace(" ", "").replace("-", "").replace("+", "").replace("+62", "0")
        if nomor.startswith("62"):
            nomor = "0" + nomor[2:]
        
        providers = {
            "TELKOMSEL": ["0811", "0812", "0813", "0821", "0822", "0823", "0852", "0853", "0851"],
            "INDOSAT": ["0814", "0815", "0816", "0855", "0856", "0857", "0858"],
            "XL": ["0817", "0818", "0819", "0859", "0877", "0878"],
            "TRI": ["0895", "0896", "0897", "0898", "0899"],
            "SMARTFREN": ["0881", "0882", "0883", "0884", "0885", "0886", "0887", "0888"],
            "AXIS": ["0831", "0832", "0833", "0838"],
        }
        
        prefix4 = nomor[:4] if len(nomor) >= 4 else ""
        prefix3 = nomor[:3] if len(nomor) >= 3 else ""
        
        provider = "Tidak diketahui"
        tipe = "Prabayar/Umum"
        
        for p, prefixes in providers.items():
            if prefix4 in prefixes or prefix3 in prefixes:
                provider = p
                break
        
        if provider == "TELKOMSEL":
            tipe = "KartuHalo (Pascabayar)" if prefix4 in ["0811", "0812", "0813"] else "Simpati / AS"
        elif provider == "INDOSAT":
            tipe = "IM3 / Mentari"
        elif provider == "XL":
            tipe = "XL Prabayar / Prioritas"
        elif provider == "TRI":
            tipe = "Tri (3) / AlwaysOn"
        elif provider == "SMARTFREN":
            tipe = "Smartfren / By.U"
        elif provider == "AXIS":
            tipe = "Axis Prabayar"
        
        lokasi_map = {
            "0811": "Jakarta", "0812": "Jakarta", "0813": "Jakarta",
            "0821": "Jawa Barat", "0822": "Jawa Barat", "0823": "Jawa Barat",
            "0852": "Jawa Tengah", "0853": "Jawa Tengah",
            "0851": "Jawa Timur",
            "0814": "Jakarta", "0815": "Jakarta", "0816": "Jakarta",
            "0855": "Jakarta", "0856": "Jawa Barat", "0857": "Jawa Tengah", "0858": "Jawa Timur",
            "0817": "Jakarta", "0818": "Jakarta", "0819": "Jakarta",
            "0859": "Jawa Barat", "0877": "Jawa Tengah", "0878": "Jawa Timur",
            "0895": "Jakarta", "0896": "Jawa Barat", "0897": "Jawa Tengah", "0898": "Jawa Timur", "0899": "Jawa Timur",
            "0881": "Jakarta", "0882": "Jawa Barat", "0883": "Jawa Tengah", "0884": "Jawa Timur",
            "0885": "Sumatera", "0886": "Kalimantan", "0887": "Sulawesi", "0888": "Sumatera",
            "0831": "Jakarta", "0832": "Jawa Barat", "0833": "Jawa Tengah", "0838": "Sumatera"
        }
        
        lokasi = lokasi_map.get(prefix4, "Indonesia")
        
        return {"nomor": nomor, "provider": provider, "tipe": tipe, "lokasi": lokasi, "prefix": prefix4}
    except:
        return None

def format_hasil_cek(data: dict) -> str:
    return f"""
📱 *CEK NOMOR HP* 📱

🔢 *Nomor:* {data['nomor']}
📡 *Provider:* {data['provider']}
💳 *Tipe Kartu:* {data['tipe']}
📍 *Perkiraan Lokasi:* {data['lokasi']}
🔍 *Prefix:* {data['prefix']}

⚠️ *Lokasi hanya perkiraan berdasarkan prefix.*
"""

# ============ CEK BERITA (FIXED) ============
def get_berita() -> list:
    """Ambil berita dari berbagai sumber"""
    try:
        # Coba API pertama
        resp = requests.get("https://api-berita-indonesia.vercel.app/cnn/nasional/", timeout=10)
        data = resp.json()
        if data.get("success"):
            return data.get("data", {}).get("posts", [])[:5]
    except:
        pass
    
    try:
        # Fallback ke API kedua
        resp = requests.get("https://berita-indo-api.vercel.app/v1/cnn/nasional", timeout=10)
        data = resp.json()
        if data.get("success"):
            return data.get("data", [])[:5]
    except:
        pass
    
    try:
        # Fallback ke API ketiga (antaranews)
        resp = requests.get("https://api-berita-indonesia.vercel.app/antara/terkini/", timeout=10)
        data = resp.json()
        if data.get("success"):
            return data.get("data", {}).get("posts", [])[:5]
    except:
        pass
    
    return []

def format_berita(berita_list: list) -> str:
    if not berita_list:
        return "❌ Gagal mengambil berita. Coba lagi nanti."
    
    result = "📰 *BERITA TERKINI INDONESIA* 📰\n\n"
    for i, berita in enumerate(berita_list, 1):
        judul = berita.get("title", berita.get("judul", "No title"))
        link = berita.get("link", berita.get("url", "#"))
        result += f"{i}. [{judul[:100]}]({link})\n\n"
    
    result += "✅ *Update real-time*"
    return result

# ============ CEK CUACA ============
def get_cuaca(kota: str) -> dict | None:
    try:
        resp = requests.get(f"https://wttr.in/{kota}?format=j1", timeout=10)
        data = resp.json()
        current = data.get("current_condition", [{}])[0]
        weather = current.get("weatherDesc", [{}])[0].get("value", "Tidak diketahui")
        temp = current.get("temp_C", "?")
        humidity = current.get("humidity", "?")
        wind = current.get("windspeedKmph", "?")
        feels_like = current.get("FeelsLikeC", "?")
        
        return {
            "kota": kota.title(),
            "cuaca": weather,
            "suhu": temp,
            "terasa": feels_like,
            "kelembaban": humidity,
            "angin": wind
        }
    except:
        try:
            resp = requests.get(f"https://wttr.in/{kota}?format=%C|%t|%h|%w", timeout=10)
            parts = resp.text.strip().split("|")
            return {
                "kota": kota.title(),
                "cuaca": parts[0] if len(parts) > 0 else "Tidak diketahui",
                "suhu": parts[1] if len(parts) > 1 else "?",
                "kelembaban": parts[2] if len(parts) > 2 else "?",
                "angin": parts[3] if len(parts) > 3 else "?",
                "terasa": "?"
            }
        except:
            return None

def format_cuaca(data: dict) -> str:
    emoji_map = {
        "sunny": "☀️", "clear": "☀️",
        "partly cloudy": "⛅", "cloudy": "☁️",
        "overcast": "☁️", "rain": "🌧️",
        "light rain": "🌦️", "drizzle": "🌦️",
        "heavy rain": "⛈️", "thunder": "⛈️",
        "mist": "🌫️", "fog": "🌫️", "snow": "❄️"
    }
    
    cuaca = data['cuaca'].lower()
    emoji = "🌤️"
    for key, val in emoji_map.items():
        if key in cuaca:
            emoji = val
            break
    
    return f"""
{emoji} *CUACA SAAT INI* {emoji}

📍 *Kota:* {data['kota']}
🌡️ *Suhu:* {data['suhu']}°C (Terasa {data['terasa']}°C)
🌧️ *Kondisi:* {data['cuaca']}
💧 *Kelembaban:* {data['kelembaban']}%
💨 *Angin:* {data['angin']} km/jam

✅ *Data real-time • Update akurat*
"""

# ============ COMMAND HANDLERS ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔥 *BOT PRIBADI MILIK QIEL* 🔥\n\n"
        "*FITUR OTOMATIS (kirim langsung):*\n"
        "🖼️ Kirim *gambar* → auto HD\n"
        "🖼️ Kirim *gambar + caption 'jpg'* → link JPG\n"
        "🔗 Kirim *link TikTok/YT* → download\n"
        "🌍 Kirim *IP* → lacak lokasi\n"
        "📱 Kirim *nomor HP (08xx)* → cek provider\n\n"
        "*COMMAND:*\n"
        "/hd - Upscale foto (balas foto)\n"
        "/jpg - Link JPG (balas foto)\n"
        "/ip <alamat> - Lacak IP\n"
        "/lagu <judul lagu> - Cari & download lagu Spotify\n"
        "/ceknomor <08xxx> - Cek provider HP\n"
        "/berita - Berita terkini\n"
        "/cuaca <kota> - Cek cuaca\n"
        "/tiktok <link> - Download TikTok\n"
        "/yt <link> - Download YouTube\n"
        "/calc <ekspresi> - Kalkulator",
        parse_mode="Markdown"
    )

async def lagu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan judul lagu.\nContoh: `/lagu iqro raim laode`", parse_mode="Markdown")
        return
    
    query = " ".join(context.args)
    await update.message.reply_text(f"🔍 Mencari lagu: *{query}*...", parse_mode="Markdown")
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_audio")
    
    try:
        # Coba download langsung dari YouTube Music
        search_query = query.replace(" ", "+")
        # Pakai yt-dlp buat search & download audio
        filename = f"lagu_{query.replace(' ', '_')}.mp3"
        filename = re.sub(r'[^\w\-_\.]', '', filename)
        
        if os.path.exists(filename):
            os.remove(filename)
        
        # Search & download dari YouTube (sebagai sumber lagu)
        cmd = [
            "yt-dlp",
            f"ytsearch1:{query} official audio",
            "-x", "--audio-format", "mp3",
            "--audio-quality", "128K",
            "-o", filename,
            "--no-check-certificate",
            "--no-warnings",
            "--max-filesize", "50m"
        ]
        
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
        
        # Cari file hasil download
        if os.path.exists(filename):
            size_mb = os.path.getsize(filename) / (1024 * 1024)
            if size_mb > 50:
                os.remove(filename)
                await update.message.reply_text("❌ Lagu kebesaran (>50 MB). Coba lagu lain.")
                return
            
            with open(filename, "rb") as f:
                await update.message.reply_audio(
                    audio=f,
                    title=query,
                    performer="Bot Downloader",
                    caption=f"🎵 *{query}*\n✅ Download sukses!",
                    parse_mode="Markdown"
                )
            os.remove(filename)
        else:
            await update.message.reply_text("❌ Lagu tidak ditemukan. Coba judul yang lebih spesifik.")
    
    except subprocess.TimeoutExpired:
        await update.message.reply_text("❌ Download timeout (terlalu lama).")
    except subprocess.CalledProcessError:
        await update.message.reply_text("❌ Gagal download. Coba judul lain.")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def hd_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("❌ Balas foto dengan /hd untuk upscale resolusi.")
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_photo")
    try:
        file = await update.message.reply_to_message.photo[-1].get_file()
        img_bytes = await file.download_as_bytearray()
        upscaled = upscale_image(img_bytes)
        await update.message.reply_photo(photo=upscaled, caption="✅ *Gambar HD (Upscale + Sharpen)*", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def jpg_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("❌ Balas foto dengan /jpg untuk dapat link JPG.")
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_document")
    try:
        file = await update.message.reply_to_message.photo[-1].get_file()
        img_bytes = await file.download_as_bytearray()
        jpg_bytes = convert_to_jpg(img_bytes)
        url = upload_to_imgbb(jpg_bytes)
        
        if url:
            await update.message.reply_text(f"✅ *Link JPG:*\n{url}", parse_mode="Markdown", disable_web_page_preview=False)
        else:
            await update.message.reply_document(document=jpg_bytes, filename="converted.jpg", caption="✅ Gambar JPG (upload gagal, ini file langsung)")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def ip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan IP. Contoh: /ip 8.8.8.8")
        return
    ip = context.args[0]
    if not re.match(r'^(\d{1,3}\.){3}\d{1,3}$', ip) and not re.match(r'^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$', ip):
        await update.message.reply_text("❌ Format IP tidak valid.")
        return
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    data = lookup_ip(ip)
    if data:
        await update.message.reply_text(format_ip_result(data), parse_mode="Markdown")
    else:
        await update.message.reply_text("😔 IP tidak ditemukan.")

async def tiktok_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan link TikTok.")
        return
    await update.message.reply_text("⏳ Download TikTok...")
    video_url, error = await download_tiktok(context.args[0])
    if error:
        await update.message.reply_text(f"❌ {error}")
    else:
        await update.message.reply_video(video=video_url, caption="✅ TikTok tanpa watermark")

async def yt_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan link YouTube.")
        return
    await update.message.reply_text("⏳ Download YouTube...")
    filepath, error = await download_youtube(context.args[0])
    if error:
        await update.message.reply_text(f"❌ {error}")
    else:
        with open(filepath, "rb") as f:
            await update.message.reply_video(video=f, caption="✅ YouTube 720p")
        os.remove(filepath)

async def ceknomor_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan nomor HP.\nContoh: `/ceknomor 08123456789`", parse_mode="Markdown")
        return
    
    nomor = context.args[0].strip()
    nomor_clean = nomor.replace(" ", "").replace("-", "").replace("+", "").replace("+62", "0")
    if nomor_clean.startswith("62"):
        nomor_clean = "0" + nomor_clean[2:]
    
    if not nomor_clean.isdigit() or len(nomor_clean) < 10 or len(nomor_clean) > 13:
        await update.message.reply_text("❌ Nomor HP tidak valid. Masukkan 10-13 digit angka.")
        return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    data = cek_nomor(nomor_clean)
    
    if data:
        await update.message.reply_text(format_hasil_cek(data), parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Gagal mengecek nomor. Coba lagi.")

async def berita_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    berita_list = get_berita()
    await update.message.reply_text(format_berita(berita_list), parse_mode="Markdown", disable_web_page_preview=True)

async def cuaca_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Masukkan nama kota.\nContoh: `/cuaca jakarta`", parse_mode="Markdown")
        return
    
    kota = " ".join(context.args)
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    data = get_cuaca(kota)
    
    if data:
        await update.message.reply_text(format_cuaca(data), parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Gagal mengambil data cuaca untuk *{kota}*.\nCoba periksa ejaan atau coba kota lain.", parse_mode="Markdown")

async def calc_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Contoh: /calc 2+3*4")
        return
    expr = " ".join(context.args)
    allowed = re.compile(r'^[\d\+\-\*\/\.\(\) ]+$')
    if not allowed.match(expr):
        await update.message.reply_text("❌ Ekspresi tidak valid.")
        return
    try:
        result = eval(expr, {"__builtins__": {}}, {})
        await update.message.reply_text(f"🧮 {expr} = {result}")
    except:
        await update.message.reply_text("❌ Error hitung.")

# ============ AUTO DETECT MESSAGE ============
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.photo:
        caption = update.message.caption or ""
        
        if "jpg" in caption.lower():
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_document")
            try:
                file = await update.message.photo[-1].get_file()
                img_bytes = await file.download_as_bytearray()
                jpg_bytes = convert_to_jpg(img_bytes)
                url = upload_to_imgbb(jpg_bytes)
                if url:
                    await update.message.reply_text(f"✅ *Link JPG:*\n{url}", parse_mode="Markdown", disable_web_page_preview=False)
                else:
                    await update.message.reply_document(document=jpg_bytes, filename="converted.jpg", caption="✅ Gambar JPG")
            except:
                await update.message.reply_text("❌ Gagal upload gambar.")
        else:
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="upload_photo")
            try:
                file = await update.message.photo[-1].get_file()
                img_bytes = await file.download_as_bytearray()
                upscaled = upscale_image(img_bytes)
                await update.message.reply_photo(photo=upscaled, caption="✅ *Auto HD*\n\nKetik 'jpg' di caption untuk link JPG.", parse_mode="Markdown")
            except:
                await update.message.reply_text("❌ Gagal upscale gambar.")
        return

    text = update.message.text.strip() if update.message.text else ""
    if not text:
        return

    hp_pattern = r'^(\+62|62|0)8[1-9][0-9]{6,10}$'
    if re.match(hp_pattern, text.replace(" ", "").replace("-", "")):
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        data = cek_nomor(text)
        if data:
            await update.message.reply_text(format_hasil_cek(data), parse_mode="Markdown")
        else:
            await update.message.reply_text("❌ Gagal mengecek nomor.")
        return

    ipv4_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    ipv6_pattern = r'^([0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}$'
    if re.match(ipv4_pattern, text) or re.match(ipv6_pattern, text):
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        data = lookup_ip(text)
        if data:
            await update.message.reply_text(format_ip_result(data), parse_mode="Markdown")
        else:
            await update.message.reply_text("😔 IP tidak ditemukan.")
        return

    platform = detect_platform(text)
    if platform:
        await update.message.reply_text(f"⏳ Download {platform}...")
        if platform == "tiktok":
            video_url, error = await download_tiktok(text)
            if error:
                await update.message.reply_text(f"❌ {error}")
            else:
                await update.message.reply_video(video=video_url, caption="✅ TikTok tanpa watermark")
        elif platform == "youtube":
            filepath, error = await download_youtube(text)
            if error:
                await update.message.reply_text(f"❌ {error}")
            else:
                with open(filepath, "rb") as f:
                    await update.message.reply_video(video=f, caption="✅ YouTube 720p")
                os.remove(filepath)
        return

    await update.message.reply_text(
        "❌ Teks tidak dikenali.\n\n"
        "Kirim:\n"
        "• *Gambar* → auto HD\n"
        "• *IP* → lacak lokasi\n"
        "• *Link TikTok/YT* → download\n"
        "• *Nomor HP (08xx)* → cek provider\n\n"
        "Ketik /start untuk bantuan lengkap.",
        parse_mode="Markdown"
    )

# ============ MAIN ============
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("hd", hd_command))
    app.add_handler(CommandHandler("jpg", jpg_command))
    app.add_handler(CommandHandler("lagu", lagu_command))
    app.add_handler(CommandHandler("ip", ip_command))
    app.add_handler(CommandHandler("tiktok", tiktok_command))
    app.add_handler(CommandHandler("yt", yt_command))
    app.add_handler(CommandHandler("ceknomor", ceknomor_command))
    app.add_handler(CommandHandler("berita", berita_command))
    app.add_handler(CommandHandler("cuaca", cuaca_command))
    app.add_handler(CommandHandler("calc", calc_command))

    app.add_handler(MessageHandler(filters.PHOTO | (filters.TEXT & ~filters.COMMAND), handle_message))

    print("🤖 Bot MULTIFUNGSI LENGKAP berjalan...")
    print("✅ IP Lookup | Downloader | HD | JPG | Lagu | Cek Nomor | Berita | Cuaca | Kalkulator")
    app.run_polling()

if __name__ == "__main__":
    main()
