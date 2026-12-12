"""Robot posting Instagram & Facebook untuk foto papan Mawar Sharon.

Dijalankan oleh GitHub Actions (.github/workflows/posting-sosmed.yml) setiap sosmed/antrian.json berubah.
- antrian.json   : [{"src": "wedding-1.jpg", "waktu": "..."}]   (diisi editor)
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


def caption(u, f):
    acara = u['name'].split(' /')[0]
    harga = rp(f['price']) if f.get('price') else 'Tanya harga lewat WhatsApp'
    return (f"Papan Bunga {acara} · {f['cap']}\n"
            f"{harga} · Diantar ke Lamongan dan sekitarnya\n\n"
            f"Pesan lewat WhatsApp {WA}\n"
            f"Lihat contoh lainnya: {SITE}\n\n"
            f"Mawar Sharon · Toko Bunga Lamongan sejak 2013\n"
            f"Jl. Soewoko No. 45, Jetis, Lamongan\n\n"
            f"{BASE_TAGS} {TAGS.get(u['k'], '')}").strip()


def foto_ig(src):
    """Instagram hanya menerima rasio 4:5 s/d 1.91:1 -> beri tepi putih kalau perlu. Hasil: sosmed/img/<src>."""
    im = Image.open(os.path.join(WEB, src)).convert('RGB')
    im.thumbnail((1440, 1440), Image.LANCZOS)
    w, h = im.size
    if h / w > 1.25:  # terlalu tinggi -> lebarkan jadi 4:5
        W, H = round(h * 0.8), h
    elif w / h > 1.91:  # terlalu lebar -> tinggikan
        W, H = w, round(w / 1.91)
    else:
        W, H = w, h
    c = Image.new('RGB', (W, H), 'white'); c.paste(im, ((W - w) // 2, (H - h) // 2))
    os.makedirs(os.path.join(SOS, 'img'), exist_ok=True)
    out = os.path.join(SOS, 'img', src)
    c.save(out, quality=90, optimize=True, progressive=True)
    return 'sosmed/img/' + src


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


def main():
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
        siap.append((a, u, f, foto_ig(a['src']), caption(u, f)))
    if UJI:
        for a, u, f, img, cap in siap: print('---', a['src'], '->', img, '\n' + cap)
        return
    if not token:
        tulis('status.json', {'waktu': now(), 'ok': False, 'pesan': 'Kunci Meta (META_PAGE_TOKEN) belum dipasang. Foto tetap mengantre.', 'antre': len(siap)})
        simpan_git('Status posting [otomatis]'); print('META_PAGE_TOKEN belum ada, antrian disimpan.'); return
    simpan_git('Foto untuk Instagram [otomatis]')  # foto IG harus sudah online sebelum dikirim ke Meta
    time.sleep(10)

    page_id, ig_id, token = cari_halaman(token)
    hasil, gagal = [], []
    for a, u, f, img, cap in siap:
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
    errs = [f"{s}: IG {sudah[s].get('ig_error')}" for s in hasil if sudah[s].get('ig_error')] + \
           [f"{s}: FB {sudah[s].get('fb_error')}" for s in hasil if sudah[s].get('fb_error')]
    tulis('status.json', {'waktu': now(), 'ok': not gagal and not errs, 'terposting': hasil, 'gagal': gagal + errs,
                          'pesan': (f'{len(hasil)} foto terposting.' if hasil else 'Tidak ada foto yang terposting.') + (' Ada masalah: ' + '; '.join(gagal + errs) if gagal or errs else '')})
    simpan_git('Hasil posting IG & Facebook [otomatis]')
    if gagal: sys.exit(1)


if __name__ == '__main__':
    main()
