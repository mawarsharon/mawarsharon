"""Robot posting Instagram & Facebook untuk foto papan Mawar Sharon.

Dijalankan oleh GitHub Actions (.github/workflows/posting-sosmed.yml) setiap sosmed/antrian.json berubah.
- antrian.json   : [{"src": "wedding-1.jpg", "waktu": "...", "story": true}]   (diisi editor; story = ikut story IG & Halaman FB)
- terposting.json: {"wedding-1.jpg": {"ig": "...", "fb": "...", "waktu": "..."}}
- status.json    : hasil percobaan terakhir (untuk ditampilkan editor)
Kunci: secret META_PAGE_TOKEN (kunci Halaman, atau kunci pengguna sistem dari Business Settings; keduanya bisa). ID halaman & IG dicari otomatis.
Pakai lokal untuk uji: python posting_sosmed.py <folder web> --uji   (tidak mengirim apa pun)
"""
import re
import os, sys, json, time, datetime, subprocess, urllib.request, urllib.parse
from PIL import Image

WEB = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
UJI = '--uji' in sys.argv
OWNER_REPO = os.environ.get('GITHUB_REPOSITORY', 'mawarsharon/mawarsharon')
RAW = f'https://raw.githubusercontent.com/{OWNER_REPO}/main/'
SITE = 'https://mawarsharon.github.io/mawarsharon/'
WA = '0819-9099-0711'  # diganti otomatis dari index.html (const WA) saat robot jalan
GRAPH = 'https://graph.facebook.com/'
SOS = os.path.join(WEB, 'sosmed')
TAGS = {
    'ucapan-duka': '#papanbungadukacita #papanbungaduka',
    'ucapan-pernikahan': '#papanbungawedding #papanbungapernikahan #happywedding',
    'ucapan-pelantikan': '#papanbungaselamat #papanbungapelantikan #selamatdansukses',
    'ucapan-buka-toko': '#papanbungagrandopening #papanbungaselamat #grandopening',
    'ucapan-ulang-tahun': '#standingbunga #papanbungaHUT',
    'ucapan-wisuda': '#papanbungawisuda #buketwisuda',
    'ucapan-syukuran': '#papanbungaselamat',
    'ucapan-lain': '#papanbunga',
}
BASE_TAGS = '#mawarsharon #floristlamongan #papanbungalamongan #tokobungalamongan #lamongan'


def baca(nama, bawaan):
    p = os.path.join(SOS, nama)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else bawaan


def tulis(nama, isi):
    os.makedirs(SOS, exist_ok=True)
    json.dump(isi, open(os.path.join(SOS, nama), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)


def data_web():
    global WA
    h = open(os.path.join(WEB, 'index.html'), encoding='utf-8').read()
    m = re.search(r"const WA='(\d+)'", h)
    if m:
        l = '0' + m.group(1)[2:]; WA = f'{l[:4]}-{l[4:8]}-{l[8:]}'
    return json.loads(h.split('/*DATA-MULAI*/')[1].split('/*DATA-SELESAI*/')[0])


def rp(n):
    return 'Rp ' + f'{n:,}'.replace(',', '.')


def judul(u):
    acara = u['name'].split(' /')[0].strip()
    return acara if re.search(r'papan|buket|bunga|standing|bouquet', acara, re.I) else 'Papan Bunga ' + acara


def caption(u, f):
    harga = rp(f['price']) if f.get('price') else 'Tanya harga lewat WhatsApp'
    return (f"{judul(u)} · {f['cap']}\n"
            f"{harga} · Diantar ke Lamongan dan sekitarnya\n\n"
            f"Pesan lewat WhatsApp {WA}\n"
            f"Lihat contoh lainnya: {SITE}\n\n"
            f"Mawar Sharon · Toko Bunga Lamongan sejak 2013\n"
            f"Jl. Soewoko No. 45, Jetis, Lamongan\n\n"
            f"{BASE_TAGS} {TAGS.get(u['k'], '')}").strip()


def foto_ig(src, u=None, f=None):
    """Gambar feed 4:5 (1080x1350) berdesain: kepala logo, foto papan, acara, keterangan, harga, kaki WA.
    Hasil: sosmed/img/<src>."""
    from PIL import ImageDraw
    W, H, MERAH = 1080, 1350, (146, 0, 19)
    im = Image.open(os.path.join(WEB, src)).convert('RGB')
    c = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(c)

    def tengah(teks, y, fnt, isi):
        w = d.textlength(teks, font=fnt); d.text(((W - w) / 2, y), teks, font=fnt, fill=isi)

    def pas(teks, jenis, ukuran, lebar):
        while ukuran > 22 and d.textlength(teks, font=font(jenis, ukuran)) > lebar: ukuran -= 2
        return font(jenis, ukuran)

    # kepala: logo bulat + nama toko
    logo_p = os.path.join(WEB, 'icon-192.png')
    if os.path.exists(logo_p):
        lg = Image.open(logo_p).convert('RGBA').resize((92, 92), Image.LANCZOS)
        m = Image.new('L', (92, 92), 0); ImageDraw.Draw(m).ellipse((0, 0, 91, 91), fill=255)
        d.ellipse((56, 40, 156, 140), fill=(240, 228, 230)); c.paste(lg, (60, 44), m)
    d.text((178, 46), 'MAWAR SHARON', font=font('bold', 42), fill=MERAH)
    d.text((178, 100), 'Toko Bunga Lamongan · sejak 2013', font=font('semi', 27), fill=(110, 110, 110))
    d.rectangle((56, 172, W - 56, 174), fill=(240, 228, 230))

    # kaki: tombol WA merah selebar gambar
    d.rectangle((0, 1218, W, H), fill=MERAH)
    tengah(f'Pesan lewat WA {WA}', 1240, font('bold', 42), (255, 255, 255))
    tengah('mawarsharon.github.io/mawarsharon', 1298, font('semi', 26), (255, 214, 220))

    # tengah: foto + teks, diratakan di antara kepala dan kaki
    tag = judul(u) if u else 'Papan Bunga'
    cap = (f or {}).get('cap', '')
    harga = rp(f['price']) if f and f.get('price') else 'Tanya harga lewat WA'
    TEKS = 64 + 22 + 48 + 14 + 66
    ph = im.copy(); ph.thumbnail((968, 1196 - 196 - TEKS - 34), Image.LANCZOS)
    top = 196 + max(0, (1196 - 196 - (ph.height + 34 + TEKS)) // 2)
    x = (W - ph.width) // 2
    d.rounded_rectangle((x - 3, top - 3, x + ph.width + 3, top + ph.height + 3), 30, fill=(236, 226, 228))
    m = Image.new('L', ph.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ph.width - 1, ph.height - 1), 28, fill=255)
    c.paste(ph, (x, top), m)
    y = top + ph.height + 34
    ft = pas(tag.upper(), 'bold', 30, 900); tw = d.textlength(tag.upper(), font=ft)
    d.rounded_rectangle(((W - tw) / 2 - 30, y, (W + tw) / 2 + 30, y + 60), 30, fill=MERAH)
    tengah(tag.upper(), y + 13, ft, (255, 255, 255))
    if cap: tengah(cap, y + 86, pas(cap, 'semi', 38, 960), (45, 45, 45))
    tengah(harga, y + 148, font('bold', 60 if f and f.get('price') else 50), MERAH)

    os.makedirs(os.path.join(SOS, 'img'), exist_ok=True)
    c.save(os.path.join(SOS, 'img', src), quality=90, optimize=True, progressive=True)
    return 'sosmed/img/' + src


FONT_CARI = {
    'bold': ['/usr/share/fonts/truetype/montserrat/Montserrat-Bold.ttf', '/usr/share/fonts/opentype/montserrat/Montserrat-Bold.otf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
    'semi': ['/usr/share/fonts/truetype/montserrat/Montserrat-SemiBold.ttf', '/usr/share/fonts/opentype/montserrat/Montserrat-SemiBold.otf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 'C:/Windows/Fonts/seguisb.ttf', 'C:/Windows/Fonts/arial.ttf'],
}


def font(jenis, ukuran):
    from PIL import ImageFont
    for p in FONT_CARI[jenis]:
        if os.path.exists(p):
            return ImageFont.truetype(p, ukuran)
    return ImageFont.load_default(ukuran)


def foto_story(u, f, src):
    """Gambar story tegak 1080x1920: latar foto buram, foto papan di tengah, logo, acara, harga, nomor WA.
    Hasil: sosmed/story/<src>."""
    from PIL import ImageDraw, ImageFilter, ImageEnhance
    W, H, MERAH = 1080, 1920, (146, 0, 19)
    im = Image.open(os.path.join(WEB, src)).convert('RGB')
    # latar: foto diperbesar, dibuat buram & gelap
    sc = max(W / im.width, H / im.height)
    bg = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(40))).enhance(0.45)
    c = bg.copy(); d = ImageDraw.Draw(c)

    def tengah(teks, y, fnt, isi=(255, 255, 255)):
        w = d.textlength(teks, font=fnt); d.text(((W - w) / 2, y), teks, font=fnt, fill=isi)

    def pas(teks, jenis, ukuran, lebar):
        while ukuran > 26 and d.textlength(teks, font=font(jenis, ukuran)) > lebar: ukuran -= 2
        return font(jenis, ukuran)

    # Instagram menutupi ±250 px atas (nama akun) dan ±260 px bawah (kotak balas): isi diletakkan di antaranya.
    # kepala: logo + nama toko, satu baris
    f1, f2 = font('bold', 44), font('semi', 28)
    t1, t2 = 'MAWAR SHARON', 'Toko Bunga Lamongan · sejak 2013'
    lw = max(d.textlength(t1, font=f1), d.textlength(t2, font=f2))
    x0, y0 = (W - (104 + 24 + lw)) / 2, 236
    logo_p = os.path.join(WEB, 'icon-192.png')
    if os.path.exists(logo_p):
        lg = Image.open(logo_p).convert('RGBA').resize((96, 96), Image.LANCZOS)
        m = Image.new('L', (96, 96), 0); ImageDraw.Draw(m).ellipse((0, 0, 95, 95), fill=255)
        d.ellipse((x0, y0, x0 + 104, y0 + 104), fill=(255, 255, 255)); c.paste(lg, (int(x0) + 4, y0 + 4), m)
    d.text((x0 + 128, y0 + 6), t1, font=f1, fill=(255, 255, 255))
    d.text((x0 + 128, y0 + 60), t2, font=f2, fill=(245, 225, 228))

    # foto papan + teks, ditaruh di tengah area aman
    TEKS = 315
    ph = im.copy(); ph.thumbnail((940, 900), Image.LANCZOS)
    pad = 12
    grup = ph.height + 2 * pad + 44 + TEKS
    top = 380 + max(0, (1660 - 380 - grup) // 2)
    x, y = (W - ph.width) // 2, top + pad
    d.rounded_rectangle((x - pad, y - pad, x + ph.width + pad, y + ph.height + pad), 34, fill=(255, 255, 255))
    m = Image.new('L', ph.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, ph.width - 1, ph.height - 1), 24, fill=255)
    c.paste(ph, (x, y), m)

    acara = u['name'].split(' /')[0]
    yb = y + ph.height + pad + 44
    tengah(judul(u), yb, pas(judul(u), 'bold', 58, 980))
    tengah(f['cap'], yb + 78, pas(f['cap'], 'semi', 34, 980), (245, 225, 228))
    harga = rp(f['price']) if f.get('price') else 'Tanya harga lewat WA'
    tengah(harga, yb + 132, font('bold', 52), (255, 214, 102))
    t = f'Pesan lewat WA {WA}'; fw = font('bold', 42); tw = d.textlength(t, font=fw)
    bx0, by0 = (W - tw) / 2 - 48, yb + 219
    d.rounded_rectangle((bx0, by0, bx0 + tw + 96, by0 + 96), 48, fill=MERAH)
    d.text((bx0 + 48, by0 + 22), t, font=fw, fill=(255, 255, 255))

    os.makedirs(os.path.join(SOS, 'story'), exist_ok=True)
    nama = os.path.splitext(src)[0] + '.jpg'
    c.save(os.path.join(SOS, 'story', nama), quality=90, optimize=True, progressive=True)
    return 'sosmed/story/' + nama


def api(path, data=None, token=''):
    params = dict(data or {}); params['access_token'] = token
    body = urllib.parse.urlencode(params).encode()
    if data is None:
        req = urllib.request.Request(GRAPH + path + ('&' if '?' in path else '?') + body.decode())
    else:
        req = urllib.request.Request(GRAPH + path, data=body, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get('error', {}).get('message', str(e))
        except Exception:
            msg = str(e)
        raise RuntimeError(msg)


def cari_halaman(token):
    """Terima kunci Halaman ATAU kunci pengguna/pengguna-sistem.
    Kunci pengguna ditukar otomatis dengan kunci Halaman Mawar Sharon."""
    try:
        me = api('me?fields=id,name,instagram_business_account', token=token)
        if 'instagram_business_account' in me or 'id' in me and api(f"{me['id']}?fields=category", token=token).get('category'):
            return me['id'], (me.get('instagram_business_account') or {}).get('id'), token
    except RuntimeError:
        pass
    hal = api('me/accounts?fields=id,name,access_token,instagram_business_account', token=token).get('data', [])
    if not hal:
        raise RuntimeError('Kunci Meta tidak punya akses ke Halaman Facebook mana pun. Pastikan Halaman Mawar Sharon Lamongan diberikan ke kunci ini.')
    pilih = next((h for h in hal if 'mawar sharon' in h.get('name', '').lower()), hal[0])
    return pilih['id'], (pilih.get('instagram_business_account') or {}).get('id'), pilih.get('access_token') or token


def git(*a):
    return subprocess.run(['git', *a], cwd=WEB, capture_output=True, text=True)


def simpan_git(pesan):
    if UJI: return
    git('add', 'sosmed')
    if git('diff', '--cached', '--quiet').returncode == 0: return
    git('commit', '-q', '-m', pesan)
    for _ in range(3):
        if git('pull', '--rebase', '--autostash', '-q').returncode == 0 and git('push', '-q').returncode == 0: return
        time.sleep(5)
    raise RuntimeError('Gagal menyimpan hasil ke GitHub')


def contoh(srcs):
    """Buat gambar contoh feed + story tanpa memposting (untuk dicek dulu)."""
    D = data_web()
    cari = {f['src']: (u, f) for u in D['ucapan'] for f in u.get('photos', [])}
    for s in srcs:
        u, f = cari[s]
        print(foto_ig(s, u, f), foto_story(u, f, s))


def main():
    if '--contoh' in sys.argv:
        return contoh(sys.argv[sys.argv.index('--contoh') + 1:])
    antri = baca('antrian.json', [])
    sudah = baca('terposting.json', {})
    antri = [a for a in antri if a.get('src') and a['src'] not in sudah]
    if not antri:
        print('Antrian kosong.')
        token = os.environ.get('META_PAGE_TOKEN', '').strip()
        if token and not UJI:  # tes sambungan kunci, tanpa memposting
            waktu = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime('%d-%m-%Y %H:%M')
            try:
                page_id, ig_id, ptok = cari_halaman(token)
                nama = api(f'{page_id}?fields=name', token=ptok).get('name', page_id)
                ig = api(f'{ig_id}?fields=username', token=ptok).get('username') if ig_id else None
                ok = bool(ig_id)
                pesan = f'Kunci Meta tersambung: Halaman {nama}' + (f' dan Instagram @{ig}.' if ig else '. Instagram BELUM tersambung ke Halaman ini.')
            except Exception as e:
                ok, pesan = False, f'Kunci Meta bermasalah: {e}'
            print(pesan)
            tulis('status.json', {'waktu': waktu, 'ok': ok, 'pesan': pesan, 'antre': 0})
            simpan_git('Cek kunci Meta [otomatis]')
        return
    D = data_web()
    cari = {f['src']: (u, f) for u in D['ucapan'] for f in u.get('photos', [])}
    token = os.environ.get('META_PAGE_TOKEN', '').strip()
    now = lambda: datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime('%d-%m-%Y %H:%M')

    siap = []
    for a in antri:
        if a['src'] not in cari: print('Lewati (foto sudah dihapus dari web):', a['src']); continue
        u, f = cari[a['src']]
        siap.append((a, u, f, foto_ig(a['src'], u, f), caption(u, f), foto_story(u, f, a['src']) if a.get('story') else None))
    if UJI:
        for a, u, f, img, cap, sty in siap: print('---', a['src'], '->', img, '| story:', sty or '-', '\n' + cap)
        return
    if not token:
        tulis('status.json', {'waktu': now(), 'ok': False, 'pesan': 'Kunci Meta (META_PAGE_TOKEN) belum dipasang. Foto tetap mengantre.', 'antre': len(siap)})
        simpan_git('Status posting [otomatis]'); print('META_PAGE_TOKEN belum ada, antrian disimpan.'); return
    simpan_git('Foto untuk Instagram [otomatis]')  # foto IG harus sudah online sebelum dikirim ke Meta
    time.sleep(10)

    page_id, ig_id, token = cari_halaman(token)
    hasil, gagal = [], []
    for a, u, f, img, cap, sty in siap:
        url = RAW + urllib.parse.quote(img)
        rec = {'waktu': now()}
        try:
            fb = api(f'{page_id}/photos', {'url': url, 'message': cap}, token)
            rec['fb'] = fb.get('post_id') or fb.get('id')
        except Exception as e:
            rec['fb_error'] = str(e)
        if ig_id:
            try:
                c = api(f'{ig_id}/media', {'image_url': url, 'caption': cap}, token)['id']
                for _ in range(20):
                    st = api(f'{c}?fields=status_code', token=token).get('status_code')
                    if st == 'FINISHED': break
                    if st == 'ERROR': raise RuntimeError('Instagram menolak foto ini')
                    time.sleep(3)
                rec['ig'] = api(f'{ig_id}/media_publish', {'creation_id': c}, token)['id']
            except Exception as e:
                rec['ig_error'] = str(e)
        else:
            rec['ig_error'] = 'Instagram belum tersambung ke Halaman Facebook'
        if sty:  # story IG + story Halaman Facebook (gambar tegak yang sama)
            surl = RAW + urllib.parse.quote(sty)
            if ig_id:
                try:
                    c = api(f'{ig_id}/media', {'image_url': surl, 'media_type': 'STORIES'}, token)['id']
                    for _ in range(20):
                        st = api(f'{c}?fields=status_code', token=token).get('status_code')
                        if st == 'FINISHED': break
                        if st == 'ERROR': raise RuntimeError('Instagram menolak gambar story ini')
                        time.sleep(3)
                    rec['ig_story'] = api(f'{ig_id}/media_publish', {'creation_id': c}, token)['id']
                except Exception as e:
                    rec['ig_story_error'] = str(e)
            try:
                ph = api(f'{page_id}/photos', {'url': surl, 'published': 'false'}, token)['id']
                fs = api(f'{page_id}/photo_stories', {'photo_id': ph}, token)
                rec['fb_story'] = fs.get('post_id') or fs.get('id') or True
            except Exception as e:
                rec['fb_story_error'] = str(e)
        if 'fb' in rec or 'ig' in rec:
            sudah[a['src']] = rec; hasil.append(a['src'])
        else:
            gagal.append(f"{a['src']}: {rec.get('ig_error') or rec.get('fb_error')}")
        print(a['src'], rec)
    gsrc = [x.split(':')[0] for x in gagal]
    sisa = []
    for a in baca('antrian.json', []):  # yang gagal dicoba lagi lain kali, maksimal 3 kali
        if a['src'] in sudah: continue
        if a['src'] in gsrc: a['coba'] = a.get('coba', 0) + 1
        if a.get('coba', 0) < 3: sisa.append(a)
    tulis('antrian.json', sisa)
    tulis('terposting.json', sudah)
    errs = [f"{s}: {lbl} {sudah[s].get(k)}" for s in hasil for k, lbl in
            (('ig_error', 'IG'), ('fb_error', 'FB'), ('ig_story_error', 'story IG'), ('fb_story_error', 'story FB')) if sudah[s].get(k)]
    nstory = sum(1 for s in hasil if sudah[s].get('ig_story') or sudah[s].get('fb_story'))
    tulis('status.json', {'waktu': now(), 'ok': not gagal and not errs, 'terposting': hasil, 'gagal': gagal + errs,
                          'pesan': (f'{len(hasil)} foto terposting' + (f', {nstory} juga masuk story' if nstory else '') + '.' if hasil else 'Tidak ada foto yang terposting.') + (' Ada masalah: ' + '; '.join(gagal + errs) if gagal or errs else '')})
    simpan_git('Hasil posting IG & Facebook [otomatis]')
    if gagal: sys.exit(1)


if __name__ == '__main__':
    main()
