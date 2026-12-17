"""Versioned, bounded, checksummed binary snapshots with atomic publication."""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
from pgf.domain.runtime import Snapshot
from pgf.domain.model import Frame, Size, ACTIVE_SIZE
from pgf.domain.world import World, WorldSpec, Terrain

MAGIC = b'PGFW\x01'
MAX_BYTES = 5 + 2 + 8 * 3 + 128 * 128 + 32


def encode(snapshot: Snapshot) -> bytes:
    w = snapshot.world
    body = MAGIC + bytes((w.spec.width, w.spec.height)) + w.spec.seed.to_bytes(8, 'little') + snapshot.tick.to_bytes(8, 'little') + snapshot.revision.to_bytes(8, 'little') + bytes(w.tiles)
    return body + sha256(body).digest()


def decode(raw: bytes) -> Snapshot:
    if type(raw) is not bytes or not 64 <= len(raw) <= MAX_BYTES or raw[:5] != MAGIC or sha256(raw[:-32]).digest() != raw[-32:]:
        raise ValueError('Invalid world snapshot envelope')
    width, height = raw[5:7]
    spec = WorldSpec(width, height, int.from_bytes(raw[7:15], 'little'))
    if len(raw) != 31 + width * height + 32:
        raise ValueError('Invalid world payload length')
    world = World(spec, tuple(Terrain(v) for v in raw[31:-32]))
    return Snapshot(world, int.from_bytes(raw[15:23], 'little'), int.from_bytes(raw[23:31], 'little'))

def atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix='.pgf-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

class FileWorldStore:
    def save(self, path: Path, snapshot: Snapshot) -> None:
        atomic_write(path,encode(snapshot))

    def load(self, path: Path) -> Snapshot:
        with path.open('rb') as handle:
            return decode(handle.read(MAX_BYTES + 1))

class BoundWorldStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.store = FileWorldStore()

    def save_snapshot(self, snapshot: Snapshot) -> None:
        self.store.save(self.path,snapshot)

    def load_snapshot(self) -> Snapshot:
        return self.store.load(self.path)


FRAME_MAGIC = b'PGFA\x01'
FRAME_BYTES = 5 + 2 + 12*int(ACTIVE_SIZE)**2 + 32


def encode_frame(frame: Frame) -> bytes:
    if frame.size is not ACTIVE_SIZE:
        raise ValueError('Unsupported native asset resolution')
    return FRAME_MAGIC + int(frame.size).to_bytes(2,'little') + frame.rgba + frame.region + frame.material + frame.layer + frame.value + frame.protected + frame.instance + bytes.fromhex(frame.digest)


def decode_frame(raw: bytes) -> Frame:
    if type(raw) is not bytes or len(raw)!=FRAME_BYTES or raw[:5]!=FRAME_MAGIC:
        raise ValueError('Invalid asset envelope')
    size=Size(int.from_bytes(raw[5:7],'little'))
    if size is not ACTIVE_SIZE:
        raise ValueError('Unsupported native asset resolution')
    n=int(size)**2
    buffers: list[bytes]=[]
    cursor=7
    for count in (4,1,1,2,1,1,2):
        buffers.append(raw[cursor:cursor+count*n])
        cursor+=count*n
    frame=Frame(size,buffers[0],buffers[1],buffers[2],buffers[3],buffers[4],buffers[5],buffers[6])
    if bytes.fromhex(frame.digest)!=raw[-32:]:
        raise ValueError('Asset digest mismatch')
    return frame

class FileFrameStore:
    def __init__(self, directory: Path) -> None:
        self.directory=directory

    def path(self, digest: str) -> Path:
        if type(digest) is not str or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Invalid content address')
        return self.directory/(digest+'.pgfa')

    def put(self, frame: Frame) -> str:
        address=frame.digest
        path=self.path(address)
        if path.exists():
            if self.get(address)!=frame:
                raise ValueError('Existing asset does not match content address')
        else:
            atomic_write(path,encode_frame(frame))
        return address

    def get(self, digest: str) -> Frame:
        with self.path(digest).open('rb') as handle:
            frame=decode_frame(handle.read(FRAME_BYTES+1))
        if frame.digest!=digest:
            raise ValueError('Asset stored under incorrect address')
        return frame
