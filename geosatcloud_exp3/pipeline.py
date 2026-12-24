"""Scientific processing rules preserved from the archived experiment scripts."""
import hashlib
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling

NODATA=-9999.0

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
    return h.hexdigest()

def resolve(root,relative):
    p=Path(relative)
    if p.is_absolute():raise ValueError("Manifest paths must be relative to --data-root")
    root=root.resolve();p=(root/p).resolve()
    if not p.is_relative_to(root):raise ValueError("Manifest path escapes --data-root")
    if not p.is_file():raise FileNotFoundError(p)
    return p

def header(path):
    with rasterio.open(path) as ds:
        if ds.crs is None:raise ValueError(f"Missing CRS: {path.name}")
        return dict(width=ds.width,height=ds.height,count=ds.count,crs=ds.crs,transform=ds.transform)

def same_grid(a,b):
    return all(a[k]==b[k] for k in ("width","height","crs","transform"))

def validate(cases,root,output,reference):
    if output.exists():raise FileExistsError("Output exists; choose a new directory")
    root=root.resolve();output=output.resolve()
    if root.is_relative_to(output):raise ValueError("Output cannot contain the input root")
    records=[]
    for name,c in cases.items():
        if name not in ("water","vegetation"):raise ValueError("Unknown experiment case")
        if c["geology1"]["level"]!="L4" or c["sentinel2"]["level"]!="L2A":
            raise ValueError("Inputs must be Geology-1 L4 and Sentinel-2 L2A")
        expected=("B5","B13") if name=="water" else ("B8","B14")
        g=c["geology1"]
        if (g["visible_band"],g["nir_band"])!=expected:raise ValueError("Unexpected Geology-1 band mapping")
        if g["date"].replace("-","") not in g["scene_id"]:
            raise ValueError("Geology-1 date does not match its scene identifier")
        s=c["sentinel2"]
        if s["visible_band"]!=("B03" if name=="water" else "B04") or s["nir_band"]!="B08":
            raise ValueError("Unexpected Sentinel-2 band mapping")
        if not np.isfinite(s["offset"]) or not np.isfinite(s["divisor"]) or s["divisor"]<=0:
            raise ValueError("Invalid reflectance conversion parameters")
        if c["threshold"]!=(0 if name=="water" else .2):raise ValueError("Manuscript thresholds are fixed")
        h=[]
        for role in ("visible","nir"):
            path=resolve(root,g[role]);hh=header(path)
            if hh["count"]!=1:raise ValueError("Geology-1 inputs must be single band")
            if g["scene_id"] not in path.name or not path.stem.endswith("_"+g[role+"_band"]):
                raise ValueError("Geology-1 filename does not match manifest scene/band")
            h.append(hh)
        if not same_grid(*h):raise ValueError("Geology-1 bands must be co-registered")
        tiles=c["sentinel2"]["tiles"]
        if len(tiles)!=(2 if name=="water" else 1):raise ValueError("Unexpected number of Sentinel-2 crops")
        ref=None;tile_records=[]
        for t in sorted(tiles,key=lambda t:t["scene_id"]):
            stac=json.loads(resolve(root,t["stac"]).read_text(encoding="utf-8"))
            if stac["id"]!=t["scene_id"]:raise ValueError("STAC ID mismatch")
            if not stac["properties"]["datetime"].startswith(c["sentinel2"]["date"]):
                raise ValueError("STAC acquisition date mismatch")
            for role in ("visible","nir","scl"):
                path=resolve(root,t[role])
                band=s["visible_band"] if role=="visible" else ("B08" if role=="nir" else "SCL")
                if not path.name.startswith(band+"_"):
                    raise ValueError("Sentinel-2 role does not match crop filename")
                hh=header(path)
                if hh["count"]!=2:raise ValueError("S2 crops must contain values + alpha band")
                if ref is None:ref=hh
                if not same_grid(ref,hh):raise ValueError("S2 crops must share the same grid")
            tile_records.append(dict(scene_id=stac["id"],datetime=stac["properties"]["datetime"],
                processing_baseline=stac["properties"].get("s2:processing_baseline")))
        if ref["crs"].to_epsg()!=4326:
            raise ValueError("Archived figure axes require the supplied EPSG:4326 comparison crops")
        transform=ref["transform"]
        if transform.b!=0 or transform.d!=0 or transform.a<=0 or transform.e>=0:
            raise ValueError("Manuscript plots require a north-up, unrotated comparison grid")
        if reference:
            for role in ("geology1_index","sentinel2_index","metrics","figure_png"):
                resolve(root,c["reference"][role])
            if c["reference"].get("common_mask"):resolve(root,c["reference"]["common_mask"])
        records.append(dict(case=name,geology1_scene=g["scene_id"],geology1_date=g["date"],
            sentinel2=tile_records,width=ref["width"],height=ref["height"],
            crs=str(ref["crs"]),transform=list(ref["transform"])[:6],
            reflectance_offset=c["sentinel2"]["offset"],reflectance_divisor=c["sentinel2"]["divisor"]))
    return records

def load(path):
    with rasterio.open(path) as ds:
        return ds.read(),ds.profile.copy()

def write_raster(path,array,profile,mask=False,common=False):
    profile=profile.copy()
    profile.update(driver="GTiff",count=1,dtype="uint8" if mask else "float32",
                   nodata=None if common else (255 if mask else NODATA),
                   compress="deflate",predictor=1 if mask else 3)
    with rasterio.open(path,"w",**profile) as ds:
        ds.write(array.astype(profile["dtype"]),1)

def warp(array,source,target,dst_nodata):
    result=np.full((target["height"],target["width"]),dst_nodata,np.float32)
    reproject(source=array,destination=result,src_transform=source["transform"],
       src_crs=source["crs"],src_nodata=0,dst_transform=target["transform"],
       dst_crs=target["crs"],dst_nodata=dst_nodata,resampling=Resampling.average)
    return result

def sentinel_index(name,c,root):
    tiles=sorted(c["sentinel2"]["tiles"],key=lambda t:t["scene_id"])
    ref=header(resolve(root,tiles[0]["visible"]))
    shape=(ref["height"],ref["width"])
    visible=np.full(shape,np.nan,np.float32);nir=visible.copy();scl=np.zeros(shape,np.uint8)
    for t in tiles:
        a,profile=load(resolve(root,t["visible"]));b,_=load(resolve(root,t["nir"]));cl,_=load(resolve(root,t["scl"]))
        sel=(a[1]>0)&(b[1]>0)&(cl[1]>0)&(a[0]>0)&(b[0]>0)&~np.isfinite(visible)
        # Preserve first-valid-tile mosaic ordering before the SCL filter.
        offset=c["sentinel2"]["offset"];scale=c["sentinel2"]["divisor"]
        visible[sel]=(a[0,sel].astype(np.float32)+offset)/scale
        nir[sel]=(b[0,sel].astype(np.float32)+offset)/scale
        scl[sel]=cl[0,sel]
    valid=np.isin(scl,[4,5,6,7])&(visible>=0)&(nir>=0)&((visible+nir)>.001)
    index=np.full(shape,NODATA,np.float32)
    numerator=visible-nir if name=="water" else nir-visible
    index[valid]=numerator[valid]/(visible[valid]+nir[valid])
    return index,valid,profile

def metrics(name,a,b,valid,threshold):
    ac=a[valid]>threshold if name=="water" else a[valid]>=threshold
    bc=b[valid]>threshold if name=="water" else b[valid]>=threshold
    intersection=int(np.count_nonzero(ac&bc));union=int(np.count_nonzero(ac|bc))
    return dict(case=name,common_valid_pixels=int(valid.sum()),
        geology1_positive_pixels=int(ac.sum()),sentinel2_positive_pixels=int(bc.sum()),
        intersection_pixels=intersection,union_pixels=union,
        iou=intersection/union if union else None,
        recall_relative_to_sentinel2=intersection/int(bc.sum()) if bc.sum() else None,
        pearson_r=float(np.corrcoef(a[valid],b[valid])[0,1]),
        geology1_median=float(np.median(a[valid])),sentinel2_median=float(np.median(b[valid])),
        mean_absolute_difference=float(np.mean(np.abs(a[valid]-b[valid]))))

def process(name,c,root,out):
    out.mkdir()
    s2,sv,profile=sentinel_index(name,c,root)
    visible,vp=load(resolve(root,c["geology1"]["visible"]))
    nir,npf=load(resolve(root,c["geology1"]["nir"]))
    if name=="water":
        a=visible[0].astype(np.float64);b=nir[0].astype(np.float64)
        invalid=(a==0)|(b==0);den=a+b;den[den==0]=.0001
        native=np.clip((a-b)/den,-1,1);native[invalid]=0
        # The historical water warp treats native index zero as fill.
        dz=warp(native.astype(np.float32),vp,profile,NODATA)
        common=sv&np.isfinite(dz)&(dz!=NODATA)
    else:
        a=visible[0].astype(np.float32);b=nir[0].astype(np.float32)
        a[(a==0)|(a==65535)]=0;b[(b==0)|(b==65535)]=0
        a=warp(a,vp,profile,0);b=warp(b,npf,profile,0)
        common=sv&(a>0)&(b>0)&((a+b)>1)
        dz=np.full(a.shape,NODATA,np.float32)
        dz[common]=(b[common]-a[common])/(b[common]+a[common])
        s2[~common]=NODATA
    if common.sum()<1000:raise ValueError("Too few common valid pixels")
    idx="ndwi" if name=="water" else "ndvi"
    for sensor,values in (("geology1",dz),("sentinel2",s2)):
        write_raster(out/f"{sensor}_{idx}.tif",values,profile)
        positive=values>c["threshold"] if name=="water" else values>=c["threshold"]
        mask=np.where(common,positive.astype(np.uint8),255).astype(np.uint8)
        write_raster(out/f"{sensor}_{name}_mask.tif",mask,profile,mask=True)
    write_raster(out/"common_valid_mask.tif",common.astype(np.uint8),profile,mask=True,common=True)
    m=metrics(name,dz,s2,common,c["threshold"]);write_json(out/"metrics.json",m)
    gt=profile["transform"].to_gdal()
    extent=(gt[0],gt[0]+profile["width"]*gt[1],gt[3]+profile["height"]*gt[5],gt[3])
    pm=dict(dz_date=c["geology1"]["date"],sentinel_date=c["sentinel2"]["date"],
       grid_geotransform=gt,common_valid_pixels=int(common.sum()))
    paths=[c["geology1"]["visible"],c["geology1"]["nir"]]+[
        t[r] for t in c["sentinel2"]["tiles"] for r in ("visible","nir","scl","stac")]
    write_json(out/"input_checksums.json",[dict(file=q,sha256=sha(resolve(root,q))) for q in paths])
    return dict(geology1=dz,sentinel2=s2,common=common,profile=profile,
                metrics=m,extent=extent,plot_metadata=pm)

def verify_reference(name,c,root,result,figure):
    checks=[];reference=c["reference"];common=result["common"]
    for sensor,role in (("geology1","geology1_index"),("sentinel2","sentinel2_index")):
        old,p=load(resolve(root,reference[role]));values=result[sensor]
        if not same_grid(p,result["profile"]):raise ValueError("Reference grid mismatch")
        delta=np.abs(old[0,common].astype(np.float64)-values[common].astype(np.float64))
        checks.append(dict(check=sensor+"_index_exact_on_common",passed=bool(np.all(delta==0)),
                           max_absolute_difference=float(delta.max())))
    if reference.get("common_mask"):
        mask,_=load(resolve(root,reference["common_mask"]))
        oldcommon=mask[0]==1
    else:
        a,_=load(resolve(root,reference["geology1_index"]));b,_=load(resolve(root,reference["sentinel2_index"]))
        oldcommon=np.isfinite(a[0])&np.isfinite(b[0])&(a[0]!=NODATA)&(b[0]!=NODATA)
    checks.append(dict(check="common_mask_exact",passed=bool(np.array_equal(oldcommon,common))))
    old=json.loads(resolve(root,reference["metrics"]).read_text(encoding="utf-8"))
    keys=({"common_valid_pixels":"common_valid_pixels","iou":"iou","geology1_positive_pixels":"dz_water_pixels",
           "sentinel2_positive_pixels":"s2_water_pixels","intersection_pixels":"intersection_pixels","union_pixels":"union_pixels"}
          if name=="water" else {"common_valid_pixels":"common_pixels","iou":"vegetation_iou",
           "pearson_r":"pearson_r","geology1_positive_pixels":"dz_vegetation_pixels",
           "sentinel2_positive_pixels":"s2_vegetation_pixels",
           "intersection_pixels":"vegetation_intersection_pixels","union_pixels":"vegetation_union_pixels"})
    for key,oldkey in keys.items():
        actual=result["metrics"][key];target=old[oldkey]
        checks.append(dict(check=key,actual=actual,expected=target,passed=bool(abs(actual-target)<=1e-10)))
    for key,target in c["expected_manuscript"].items():
        v=result["metrics"][key]
        v=round(v*100,1) if key=="recall_relative_to_sentinel2" else (
            round(v,3) if key in ("iou","pearson_r") else v)
        checks.append(dict(check="manuscript_"+key,actual=v,expected=target,passed=bool(v==target)))
    checks.append(dict(check="figure_layout_and_content_at_original_dpi",
                       passed=figure["original_240dpi_pixel_identical"]))
    return checks
