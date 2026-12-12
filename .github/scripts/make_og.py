# Buat p/<nama>.html (halaman foto: pratinjau WA + bisa diindeks Google) + p/<nama>.jpg kecil
# untuk tiap foto papan di index.html, lalu tulis ulang sitemap.xml (halaman utama + semua halaman foto).
# Pakai: python make_og.py "<folder Web Mawar Sharon>"
import sys, io, os, html, datetime
from PIL import Image
d = sys.argv[1]; base = 'https://mawarsharon.github.io/mawarsharon/'
h = io.open(os.path.join(d, 'index.html'), encoding='utf-8').read()
def _wa_tampil(h):
    import re
    m = re.search(r"const WA='(\d+)'", h)
    d = m.group(1) if m else '6281990990711'
    l = '0' + d[2:]
    return f'{l[:4]}-{l[4:8]}-{l[8:]}'
WA_TAMPIL = _wa_tampil(h)
os.makedirs(os.path.join(d, 'p'), exist_ok=True)
today = datetime.date.today().isoformat()

# data foto diambil dari blok DATA di index.html (ditulis oleh editor)
import json
D = json.loads(h.split('/*DATA-MULAI*/')[1].split('/*DATA-SELESAI*/')[0])
foto = [(u['k'], u['name'], f['src'], f['cap'], f.get('price')) for u in D['ucapan'] for f in u.get('photos', [])]
keep = {f[2][:-4] for f in foto}
for fn in os.listdir(os.path.join(d, 'p')):  # buang halaman foto yang sudah dihapus
    if os.path.splitext(fn)[0] not in keep: os.remove(os.path.join(d, 'p', fn))

urls = []
for k, acara, src, cap, price in foto:
    n = src[:-4]; im = Image.open(os.path.join(d, src)).convert('RGB'); im.thumbnail((800, 800))
    im.save(os.path.join(d, 'p', n + '.jpg'), quality=72, optimize=True, progressive=True)
    w, hh = im.size
    acara1 = acara.split(' /')[0]
    harga = f"Rp {price:,}".replace(',', '.') if price else 'tanya harga lewat WhatsApp'
    title = html.escape(f'Papan Bunga {acara1} Lamongan · {cap} | Mawar Sharon')
    desc = html.escape(f'Contoh papan bunga {acara1.lower()} ({cap}) hasil kerja asli Mawar Sharon, toko bunga Lamongan sejak 2013. Harga {harga}. Pesan lewat WhatsApp {WA_TAMPIL}, diantar ke Lamongan dan sekitarnya.')
    url = f'{base}p/{n}.html'; urls.append((url, f'{base}{src}', title))
    io.open(os.path.join(d, 'p', n + '.html'), 'w', encoding='utf-8', newline='\n').write(f'''<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Mawar Sharon Lamongan">
<meta property="og:title" content="{title}"><meta property="og:description" content="Foto asli hasil kerja Mawar Sharon, florist Lamongan sejak 2013.">
<meta property="og:image" content="{base}p/{n}.jpg"><meta property="og:image:width" content="{w}"><meta property="og:image:height" content="{hh}">
<meta property="og:url" content="{url}"><meta name="twitter:card" content="summary_large_image">
<style>body{{margin:0;font-family:system-ui,sans-serif;background:#fff;color:#1E1A1B;text-align:center;padding:16px;line-height:1.5}}img{{max-width:100%;height:auto;border-radius:14px}}p{{max-width:640px;margin:8px auto}}a{{display:inline-block;margin:16px 6px 0;padding:14px 24px;border-radius:999px;background:#920013;color:#fff;font-weight:800;text-decoration:none}}</style></head>
<body><h1 style="font-size:22px;margin:8px 0 4px">Papan Bunga {html.escape(acara1)} · Mawar Sharon Lamongan</h1>
<p>{html.escape(cap)} · <b style="color:#920013">{html.escape(harga)}</b></p>
<img src="../{src}" alt="Papan bunga {html.escape(acara1.lower())} {html.escape(cap)} - Mawar Sharon Lamongan" width="{Image.open(os.path.join(d, src)).size[0]}" height="{Image.open(os.path.join(d, src)).size[1]}">
<p>Foto asli hasil kerja Mawar Sharon, toko bunga di Jl. Soewoko No. 45, Jetis, Lamongan, sejak 2013.</p>
<a href="../#{k}">Pesan papan {html.escape(acara1.lower())}</a><a href="../">Lihat web Mawar Sharon</a></body></html>''')
    print(n, os.path.getsize(os.path.join(d, 'p', n + '.jpg')) // 1024, 'KB')

# sitemap: halaman utama + semua halaman foto (dengan gambar untuk Google Gambar)
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
      f'  <url><loc>{base}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>']
for url, img, title in urls:
    sm.append(f'  <url><loc>{url}</loc><lastmod>{today}</lastmod><priority>0.6</priority><image:image><image:loc>{img}</image:loc></image:image></url>')
sm.append('</urlset>')
io.open(os.path.join(d, 'sitemap.xml'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sm) + '\n')
print('sitemap:', len(urls) + 1, 'halaman')
