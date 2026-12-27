"""Build offline relief from cached GeoTIFFs and Natural Earth. Build-time only.

Run python -m scripts.build_relief CACHE [THEATRE ...] with NumPy, Pillow and
pyshp installed. See assets/terrain/relief/CREDITS.txt for sources and cache
layout. No downloads or projection work are required by the packaged app.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter

from tti.core import ROOT
from tti.navigation import MAPS, latlon, AIRFIELDS

OUT = ROOT/'assets/terrain/relief'
MARGIN = 260_000
TILE = 512


def bounds(theatre):
    fields = list(AIRFIELDS[theatre])
    if theatre == 'MarianaIslands':
        fields.extend(AIRFIELDS['MarianaIslandsWWII'])
    xs, ys = zip(*(a[2:4] for a in fields))
    def extent(values):
        return (math.floor((min(values)-MARGIN)/50000)*50000,
                math.ceil((max(values)+MARGIN)/50000)*50000)
    return *extent(xs), *extent(ys)


def mercator(theatre, north, east, zoom):
    lat, lon = latlon(theatre, (north, east))
    return ((lon+180)/360*2**zoom,
            (1-math.asinh(math.tan(math.radians(lat)))/math.pi)*2**(zoom-1))


def rings(cache):
    # Geographic paths in normalized Web Mercator. Draw outer rings before holes.
    for dataset in ('land','lakes'):
        paths = []
        with shapefile.Reader(str(cache/(dataset+'.zip'))) as source:
            for feature in source.iterShapes():
                starts = [*feature.parts,len(feature.points)]
                for start,end in zip(starts,starts[1:]):
                    coords = np.array(feature.points[start:end],dtype=float)
                    u,v = coords.T
                    u[:] = (u+180)/360
                    v[:] = (1-np.arcsinh(np.tan(np.deg2rad(np.clip(v,-85,85))))/np.pi)*.5
                    area = np.dot(u[:-1],v[1:])-np.dot(v[:-1],u[1:])
                    bounds = (u.min(),v.min(),u.max(),v.max())
                    paths.append((abs(area),bounds,coords,255 if (area>0)==(dataset=='land') else 0))
        yield dataset, sorted(paths,key=lambda ring:-ring[0])


def geographic_mask(paths, zoom, x, y, w, h, default):
    # Use actual shorelines. Elevation alone confuses water with low ground.
    scale = 2
    bitmap = Image.new('L',(w*scale,h*scale),default)
    draw = ImageDraw.Draw(bitmap)
    n = 2**zoom
    for _,(u,v,u2,v2),coords,value in paths:
        if u2*n<x or v2*n<y or u*n>x+w/TILE or v*n>y+h/TILE:
            continue
        pts = ((coords*n-(x,y))*TILE*scale).round().astype('i').ravel().tolist()
        draw.polygon(pts,fill=value)
    return np.asarray(bitmap)


def sample(data,u,v):
    i,j = u.astype('i'),v.astype('i')
    a,b = u-i,v-j
    return ((1-b)*((1-a)*data[j,i]+a*data[j,i+1])
            +b*((1-a)*data[j+1,i]+a*data[j+1,i+1]))


def project(cache,paths,theatre,step):
    zoom = 6 if theatre=='Kola' else 7
    bottom,top,left,right = bounds(theatre)
    width,height = (right-left)//step,(top-bottom)//step
    # Interpolate the inverse projection on a fine mesh using the same WGS84
    # transform as the live cursor. Coordinates refer to pixel centers.
    spacing = 5000
    mesh = np.array([[mercator(theatre,x,y,zoom) for y in range(left,right+1,spacing)]
                     for x in range(top,bottom-1,-spacing)])
    x0,y0 = np.floor(mesh.min(axis=(0,1))-.01).astype(int)
    x1,y1 = np.ceil(mesh.max(axis=(0,1))+.01).astype(int)
    dem = np.full(((y1-y0)*TILE,(x1-x0)*TILE),np.nan,dtype='f')
    for x in range(x0,x1):
        for y in range(y0,y1):
            path = cache/f'{zoom}-{x}-{y}.tif'
            if not path.exists():
                continue
            i,j = (x-x0)*TILE,(y-y0)*TILE
            with Image.open(path) as tile:
                dem[j:j+TILE,i:i+TILE] = np.asarray(tile)
    size = (zoom,x0,y0,dem.shape[1],dem.shape[0])
    mask = geographic_mask(paths['land'],*size,0)
    lakes = geographic_mask(paths['lakes'],*size,255)
    elev = np.empty((height,width),dtype='f')
    land = np.empty((height,width),dtype='uint8')
    cols = (np.arange(width)+.5)*step/spacing
    for j in range(0,height,192):
        rows = (np.arange(j,min(height,j+192))[:,None]+.5)*step/spacing
        u = (sample(mesh[:,:,0],cols,rows)-x0)*TILE
        v = (sample(mesh[:,:,1],cols,rows)-y0)*TILE
        elev[j:j+192] = sample(dem,u-.5,v-.5)
        # Generalized coastlines omit small islands, peninsulas and fjords.
        # Resolve above-sea-level detail from the DEM, excluding inland lakes.
        shore = sample(mask,2*u-.5,2*v-.5)
        dry = np.clip((elev[j:j+192]-.5)*170,0,255)
        inland = sample(lakes,2*u-.5,2*v-.5)
        land[j:j+192] = np.minimum(np.maximum(shore,dry),inland)
    if not np.isfinite(elev).all():
        raise ValueError(f'Missing elevation tiles for {theatre}')
    return elev,land


def shade(elev,mask,step):
    height,width = elev.shape
    image = np.empty((height,width,3),dtype='uint8')
    edge = Image.fromarray(mask)
    coast = (np.asarray(edge.filter(ImageFilter.MaxFilter(3))) -
             np.asarray(edge.filter(ImageFilter.MinFilter(3))))
    # Northwest light and the color ramp from the Strong Relief map study.
    south,east = np.gradient(elev)
    for start in range(0,height,256):
        band = slice(start,start+256)
        z = elev[band]
        f = np.clip(z/3150,0,1)
        slope = np.tanh((south[band]+east[band])*(1200/(460*step)))
        light = 1.32*(35*slope+27*f)
        t = np.clip(1+z/2100,0,1)
        land = mask[band]/np.float32(255)
        line = coast[band]/np.float32(1050)
        for c,(base,high,deep,shoal,ink) in enumerate(
                [(43,28,13,8,150),(66,10,36,26,192),(62,9,54,29,187)]):
            rgb = (base+light+high*f)*land+(deep+t*shoal)*(1-land)
            image[band,:,c] = np.clip(rgb*(1-line)+ink*line,0,255)
    return Image.fromarray(image)


def build(cache, requested):
    OUT.mkdir(parents=True,exist_ok=True)
    paths = dict(rings(cache))
    index = OUT/'index.json'
    meta = json.loads(index.read_text()) if index.exists() else {}
    for theatre in requested or MAPS:
        if theatre=='MarianaIslandsWWII':
            continue
        step = 400 if theatre in ('Caucasus','Normandy','TheChannel','MarianaIslands') else 500
        elev,land = project(cache,paths,theatre,step)
        if land.max()==0:
            raise ValueError(f'Empty land mask for {theatre}')
        image = shade(elev,land,step)
        dest = OUT/(theatre+'.webp')
        image.save(dest,quality=83,method=4)
        bottom,top,left,right = bounds(theatre)
        meta[theatre] = dict(north=top, west=left, meters=step, width=image.width, height=image.height)
        print(theatre, image.size, dest.stat().st_size,round(land.mean()/255,3),flush=True)
        del image,elev,land
    index.write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n',encoding='utf8')


if __name__=='__main__':
    build(Path(sys.argv[1]),sys.argv[2:])
