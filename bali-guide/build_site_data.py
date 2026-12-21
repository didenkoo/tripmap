import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(name): return json.loads((ROOT/name).read_text(encoding='utf8'))
def camel(key): return re.sub('_([a-z])',lambda m:m[1].upper(),key)
def load_places():
    rows=[]
    for f in read('places.geojson')['features']:
        lon,lat=f['geometry']['coordinates']
        p={camel(k):v for k,v in f['properties'].items()}
        rows.append(dict(p,lng=lon,lat=lat,episodes=[1]))
    video=read('episode-2.json')['videoId']
    def link(t): return dict(label='Часть 2',time=t,timecode=f'{t//60:02}:{t%60:02}',url=f'https://www.youtube.com/watch?v={video}&t={t}s')
    b,=[p for p in rows if 'батур' in p['name'].lower() and 'озеро' not in p['name'].lower()]
    b['episodes'].append(2); b['links'].append(link(1145)); b['kind']+=' · Обе части'
    def add(i,name,local,x,y,t,theme,desc,source,precision='approximate_locality'):
        l=link(t)
        rows.append(dict(id=i,name=name,nameLocal=local,lng=x,lat=y,time=t,timecode=l['timecode'],links=[l],videoUrl=l['url'],episodes=[2],scope='context',order=None,kind='Часть 2 · Восток',theme=theme,description=desc,quote='',primaryCue=None,geoSource=source,geoPrecision=precision))
    add('sidemen','Сидеман','Sidemen',115.4452,-8.4842,1425,'nature','Ориентир района рисовых полей.','https://mapcarta.com/15600202')
    add('amed','Амед','Amed',115.6409,-8.3346,2115,'coast','Побережье, не место погружения.','https://mapcarta.com/Amed')
    info={'lake-batur':('Danau Batur','nature','Центр озера, не подъезд к источникам.'),'virgin-beach':('Pantai Pasir Putih','coast','Пляж у Пераси, не парковка.'),'usat-liberty':('USAT Liberty','experience','Место погружения у Туламбена, не автомобильная остановка.')}
    for f in read('east.geojson')['features']:
        a=f['properties']; i=a['id']; local,theme,desc=info[i]
        add(i,a['name'],local,*f['geometry']['coordinates'],int(a['video_url'].split('t=')[-1]),theme,desc,a['geo_source'],a['geo_precision'])
    if len(rows)!=31 or len({p['id'] for p in rows})!=31 or sum(2 in p['episodes'] for p in rows)!=6: raise ValueError('Проверьте состав выпусков и ID')
    return rows
def load_routes():
    return [dict({camel(k):v for k,v in f['properties'].items()},coordinates=[[y,x] for x,y in f['geometry']['coordinates']]) for f in read('routes.geojson')['features']]
def main():
    themes={'nature':('Природа','#2c6f58'),'culture':('Культура','#a44c31'),'coast':('Побережье','#236f86'),'stay':('Жильё','#805f27'),'experience':('Впечатления','#6f4c8c'),'context':('Вне маршрута','#737b7a')}
    meta=dict(videoId='rYwbqscWr_I',title='Бали · Север и восток',author='Эльдар Казбаев',videoUrl='https://www.youtube.com/watch?v=rYwbqscWr_I',durationSeconds=3465,sourceSrt='../Бали, о котором вы не знали. Большой выпуск, часть 1 [rYwbqscWr_I, ru] — субтитры.srt',themes={k:dict(label=v,color=c) for k,(v,c) in themes.items()})
    data=dict(meta=meta,places=load_places(),routes=load_routes())
    (ROOT/'data.js').write_text('window.BALI_GUIDE = '+json.dumps(data,ensure_ascii=False,indent=2).replace('</','<\\/')+';\n',encoding='utf8')
if __name__=='__main__': main()
