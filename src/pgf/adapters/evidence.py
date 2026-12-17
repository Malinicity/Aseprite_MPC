"""Output adapter. A batch is published only after every asset is written."""
from dataclasses import dataclass
from typing import TypedDict
from pathlib import Path
from tempfile import mkdtemp
from uuid import uuid4
from hashlib import sha256
import json
import shutil
import wave
from collections.abc import Iterator
from contextlib import contextmanager
from pgf.domain.assets import Bundle, NativeAsset
from pgf.domain.audio import Audio
from pgf.domain.asset_review import assess_asset
from pgf.domain.model import Frame
import numpy as np
from PIL import Image, ImageDraw
from pgf.domain.model import Artifact, Request
from pgf.domain.review import assess
from pgf.domain.composition_review import measure_composition
from pgf.application.publication import Publication

class DesignEntry(TypedDict):
    role: str
    hair_style: str
    expression: str
    heads: float
    shoulder: float
    skin: str
    hair: str
    cloth: str
    trousers: str
    leather: str
    accent: str

class RequestEntry(TypedDict):
    design: DesignEntry
    size: int
    cluster_cleanup: bool


def request_entry(request: Request) -> RequestEntry:
    d=request.design
    return {'design': {'role':d.role.value,'hair_style':d.hair_style.value,'expression':d.expression.value,
                       'heads':d.heads,'shoulder':d.shoulder,'skin':d.skin,'hair':d.hair,'cloth':d.cloth,
                       'trousers':d.trousers,'leather':d.leather,'accent':d.accent},
            'size':int(request.size),'cluster_cleanup':request.cluster_cleanup}

class ObservationEntry(TypedDict):
    rule: str
    metric: str
    bound: str
    limit: float
    observed: float
    passes: bool

class ManifestEntry(TypedDict):
    name: str
    frame_sha256: str
    png_sha256: str
    request: RequestEntry
    techniques: list[str]
    state: str
    selected_candidate: int
    candidate_count: int
    diagnostic_score: int
    findings: dict[str, int]
    opaque_height: int
    advisory: list[ObservationEntry]
    composition_study: dict[str, float | int]
    exploration: list[dict[str, str | int]]

@dataclass(frozen=True, slots=True)
class FileEvidence:
    root: Path

    def publish(self, artifacts: tuple[Artifact, ...]) -> Publication:
        if not artifacts or type(artifacts) is not tuple or not all(isinstance(a, Artifact) for a in artifacts):
            raise ValueError('Expected non-empty immutable artifact batch')
        entries: list[ManifestEntry]=[]
        with publication_stage(self.root,'run') as (tmp,dest):
            w=max(int(a.frame.size) for a in artifacts)*3+24
            h=w+22
            cols=min(4,len(artifacts))
            sheet=Image.new('RGB',(cols*w,((len(artifacts)+cols-1)//cols)*h),'#646b70')
            native=Image.new('RGB',(cols*w//3,((len(artifacts)+cols-1)//cols)*(h//3+16)),'#646b70')
            labels=ImageDraw.Draw(sheet); native_labels=ImageDraw.Draw(native)
            for i,a in enumerate(artifacts):
                f=a.frame; n=int(f.size); stem=f'{i+1:02}-{a.plan.request.design.role.value}-{n}'
                im=write_frame(tmp,stem,f)
                if a.alternatives:
                    cw=n*3+12; ch=n*3+24
                    candidates=Image.new('RGB',(cw*len(a.alternatives),ch),'#646b70')
                    candidate_labels=ImageDraw.Draw(candidates)
                    for j,(alternative,record) in enumerate(zip(a.alternatives,a.exploration)):
                        native_candidate=Image.frombytes('RGBA',(n,n),alternative.rgba)
                        enlarged=native_candidate.resize((n*3,n*3),Image.Resampling.NEAREST)
                        candidates.paste(enlarged,(j*cw+6,2),enlarged)
                        selected=' selected' if record.index==a.plan.selected else ''
                        candidate_labels.text((j*cw+4,ch-17),f'{record.index}: penalty {record.penalty}{selected}',fill='white')
                    candidates.save(tmp/(stem+'-candidates.png'))
                diagnostic=assess(a.plan,f)
                if any(item.count for item in diagnostic.findings):
                    raise ValueError('Artifact failed independent native pixel lint')
                silhouette=Image.new('RGBA',im.size,(28,30,39,255)); silhouette.putalpha(im.getchannel('A'))
                silhouette.save(tmp/(stem+'-silhouette.png'))
                values=im.convert('L').convert('RGBA'); values.putalpha(im.getchannel('A')); values.save(tmp/(stem+'-values.png'))
                bounds=im.getchannel('A').getbbox()
                if bounds is None: raise ValueError('Empty artifact')
                z=im.resize((n*3,n*3),Image.Resampling.NEAREST); x=(i%cols)*w; y=(i//cols)*h
                sheet.paste(z,(x+(w-z.width)//2,y+4),z); labels.text((x+5,y+h-17),stem,fill='white')
                x=(i%cols)*(w//3); y=(i//cols)*(h//3+16)
                native.paste(im,(x+(w//3-n)//2,y+2),im); native_labels.text((x+2,y+h//3),stem,fill='white')
                advisory: list[ObservationEntry] = [
                    {'rule': item.guidance.rule, 'metric': item.guidance.metric.value, 'bound': item.guidance.bound.value,
                     'limit': item.guidance.limit, 'observed': item.observed, 'passes': item.passes}
                    for item in diagnostic.observations]
                study = measure_composition(f)
                composition: dict[str, float | int] = {'support_offset': study.support_offset, 'core_center_x': study.core_center_x, 'support_left_x': study.support_left_x, 'support_right_x': study.support_right_x, 'face_highlight_share': study.face_highlight_share, 'body_highlight_share': study.body_highlight_share}
                entries.append({'name':stem,'frame_sha256':f.digest,'png_sha256':sha256((tmp/(stem+'.png')).read_bytes()).hexdigest(),'request':request_entry(a.plan.request),'techniques':[t.value for t in a.plan.techniques],'state':a.state.value,'selected_candidate':a.plan.selected,'candidate_count':len(a.plan.candidates),'diagnostic_score':diagnostic.score,'findings':{item.category.value:item.count for item in diagnostic.findings},'opaque_height':bounds[3]-bounds[1],'advisory':advisory,'composition_study':composition,'exploration':[{'index':r.index,'digest':r.digest,'penalty':r.penalty} for r in a.exploration]})
            sheet.save(tmp/'gallery.png'); native.save(tmp/'native.png')
            (tmp/'manifest.json').write_text(json.dumps({'schema':1,'technical_lint_pass':True,'artistic_approval':False,'assets':entries},indent=2),encoding='utf-8')
        return Publication(str(dest.resolve()),tuple(a.frame.digest for a in artifacts))

def write_frame(directory: Path,stem: str,f: Frame) -> Image.Image:
    """One PNG + semantic archive codec shared by both evidence publishers."""
    n=int(f.size)
    im=Image.frombytes('RGBA',(n,n),f.rgba)
    png=directory/(stem+'.png')
    im.save(png)
    with Image.open(png) as recovered:
        if recovered.mode!='RGBA' or recovered.size!=(n,n) or recovered.tobytes()!=f.rgba:
            raise ValueError('Native PNG roundtrip failed')
    fields={'region':(f.region,np.dtype('u1')),'material':(f.material,np.dtype('u1')),
            'layer':(f.layer,np.dtype('<u2')),'value':(f.value,np.dtype('i1')),
            'protected':(f.protected,np.dtype('?')),'instance':(f.instance,np.dtype('<u2'))}
    archive=directory/(stem+'.npz')
    np.savez_compressed(archive,**{name:np.frombuffer(raw,dtype=dtype).reshape(n,n) for name,(raw,dtype) in fields.items()})
    with np.load(archive,allow_pickle=False) as recovered:
        if set(recovered.files)!=set(fields) or any(recovered[name].tobytes()!=raw for name,(raw,_) in fields.items()):
            raise ValueError('Semantic archive roundtrip failed')
    return im

@contextmanager
def publication_stage(root: Path,prefix: str) -> Iterator[tuple[Path,Path]]:
    root.mkdir(parents=True,exist_ok=True)
    tmp=Path(mkdtemp(prefix='.staged-',dir=root))
    dest=root/(prefix+'-'+uuid4().hex[:12])
    try:
        yield tmp,dest
        tmp.rename(dest)
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise

@dataclass(frozen=True,slots=True)
class FileProduction:
    root: Path
    def publish_bundle(self,bundle: Bundle,audio: tuple[Audio,...]) -> str:
        with publication_stage(self.root,'production') as (tmp,dest):
            frames=tmp/'frames';frames.mkdir()
            written: set[str]=set()
            def store(asset: NativeAsset) -> str:
                digest=asset.frame.digest
                if not assess_asset(asset).passed:
                    raise ValueError('Independent production QA failed')
                if digest not in written:
                    write_frame(frames,digest,asset.frame)
                    written.add(digest)
                return digest
            entries=[{'family':a.spec.family.value,'role':a.spec.design.role.value,'seed':a.spec.seed,'digest':store(a)} for a in bundle.assets]
            clips=[]
            for i,clip in enumerate(bundle.clips):
                name=f'{i:02}-{clip.frames[0].spec.family.value}-{clip.motion.value}'
                sheet=Image.new('RGBA',(96*len(clip.frames),96))
                digests=[]
                for j,asset in enumerate(clip.frames):
                    digests.append(store(asset))
                    sheet.paste(Image.frombytes('RGBA',(96,96),asset.frame.rgba),(96*j,0))
                sheet.save(tmp/(name+'.png'))
                clips.append({'name':name,'ticks_per_frame':clip.ticks_per_frame,'frames':digests})
            scene=Image.frombytes('RGBA',(bundle.scene.width,bundle.scene.height),bundle.scene.rgba)
            scene.save(tmp/'scene.png')
            with Image.open(tmp/'scene.png') as check:
                if check.tobytes()!=bundle.scene.rgba:
                    raise ValueError('Scene roundtrip failed')
            columns=4;rows=(len(bundle.assets)+columns-1)//columns
            gallery=Image.new('RGB',(columns*96,rows*112),'#646b70')
            labels=ImageDraw.Draw(gallery)
            for i,a in enumerate(bundle.assets):
                image=Image.frombytes('RGBA',(96,96),a.frame.rgba)
                x,y=i%columns*96,i//columns*112
                gallery.paste(image,(x,y),image)
                labels.text((x+2,y+97),a.spec.family.value,fill='white')
            gallery.save(tmp/'native.png')
            gallery.resize((gallery.width*3,gallery.height*3),Image.Resampling.NEAREST).save(tmp/'gallery.png')
            sounds=[]
            for item in audio:
                path=tmp/(item.spec.kind.value+'.wav')
                with wave.open(str(path),'wb') as writer:
                    writer.setnchannels(1);writer.setsampwidth(2);writer.setframerate(item.spec.rate);writer.writeframes(item.pcm)
                with wave.open(str(path),'rb') as reader:
                    if reader.readframes(reader.getnframes())!=item.pcm or reader.getframerate()!=item.spec.rate:
                        raise ValueError('Audio roundtrip failed')
                sounds.append({'name':path.name,'sha256':sha256(path.read_bytes()).hexdigest()})
            manifest={'schema':1,'technical_qa':True,'pixel_premium':False,'assets':entries,'clips':clips,'scene':bundle.scene.digest,
                      'world':bundle.world_digest,'audio':sounds,'unique_frames':len(written)}
            (tmp/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        return str(dest.resolve())
