# Kullanım:
#   python astor_guncelle.py                 -> bir kez günceller
#   python astor_guncelle.py --push          -> günceller ve GitHub'a gönderir
#   python astor_guncelle.py 600 --push      -> 10 dk'da bir tekrarlar (Ctrl+C ile durur)
import json, sys, time, urllib.request

API = 'https://map-api.echargo.com/api/app/list'
BODY = {"pageNumber": 1, "count": 10000, "isActive": None, "displayName": None,
        "connectorType": None, "cityId": None, "countyId": None}
HDR = {'Content-Type': 'application/json', 'Accept': 'application/json',
       'Origin': 'https://astorsarj.com.tr', 'Referer': 'https://astorsarj.com.tr/',
       'X-Requested-With': 'XMLHttpRequest', 'User-Agent': 'Mozilla/5.0'}

def fetch():
    req = urllib.request.Request(API, json.dumps(BODY).encode(), HDR, method='POST')
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def convert(data):
    items = data if isinstance(data, list) else (
        (data.get('result') or {}).get('items') if isinstance(data.get('result'), dict)
        else data.get('result')) or data.get('items') or []
    out = {}
    for s in items:
        try:
            lat = float(s.get('latitude', s.get('lat'))); lon = float(s.get('longitude', s.get('lon', s.get('lng'))))
        except (TypeError, ValueError):
            continue
        sid = s.get('locationId') or s.get('id') or f'{lat},{lon}'
        st = out.setdefault(sid, {'id': sid, 'name': s.get('locationName') or s.get('displayName') or s.get('name') or 'Astor Şarj',
                                  'lat': lat, 'lon': lon, 'address': s.get('address') or '', 'connectors': [], 'isAstor': True})
        cons = s.get('connectors') or []
        for c in cons:
            st['connectors'].append({'power': c.get('power'), 'status': c.get('connectorChargingStateDisplayName') or c.get('status') or '',
                                     'transaction': c.get('transaction')})
        if not cons and (s.get('connectorChargingStateDisplayName') or s.get('power')):
            st['connectors'].append({'power': s.get('power'), 'status': s.get('connectorChargingStateDisplayName') or '',
                                     'transaction': s.get('transaction')})
    return sorted(out.values(), key=lambda x: x['name'])

def run(path='astor_stations.js'):
    lst = convert(fetch())
    if len(lst) < 20:
        raise RuntimeError(f'Beklenmeyen yanıt: {len(lst)} istasyon')
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(f'const ASTOR_UPDATED = {int(time.time()*1000)};\n')
        f.write('const ASTOR_STATIONS = ' + json.dumps(lst, ensure_ascii=False, indent=2) + ';\n')
    import os; os.replace(tmp, path)   # yarım dosya okunmasın
    print(time.strftime('%H:%M:%S'), len(lst), 'istasyon yazıldı')

def push(path='astor_stations.js'):
    import subprocess
    git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True)
    git('add', path)
    if git('diff', '--cached', '--quiet').returncode == 0:
        return print('GitHub: değişiklik yok')
    c = git('commit', '-m', 'astor güncelle')
    p = git('push')
    print('GitHub: gönderildi' if p.returncode == 0 else 'GitHub hatası: ' + (p.stderr or c.stderr).strip())

if __name__ == '__main__':
    args = sys.argv[1:]
    do_push = '--push' in args
    nums = [a for a in args if a.isdigit()]
    every = int(nums[0]) if nums else 0
    while True:
        try:
            run()
            if do_push: push()
        except Exception as e: print('Hata:', e)
        if not every: break
        time.sleep(every)
