"""Offline only. No bus connection or device access."""
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import os, numpy as np
from elantouch import daemon as d, store
with TemporaryDirectory() as root:
    os.umask(0o022)
    store.ROOT=root
    os.environ["CREDENTIALS_DIRECTORY"]=root
    key=Path(root)/"elan-key"
    key.write_bytes(os.urandom(32))
    key.chmod(0o600)
    store.USERS=root+'/users'
    store.SENSOR=root+'/sensor'
    os.mkdir(store.USERS,0o700)
    os.mkdir(store.SENSOR,0o700)
    data=np.ones((80,80),dtype='f')
    t=store.Template('test','right-index-finger')
    t.add(data)
    t.save()
    c=store.Calibration()
    c.save_maps(data,data,data)
    c.save_background(data)
    for p in sorted(Path(root).rglob('*')):
        assert p.stat().st_mode&0o777 == (0o700 if p.is_dir() else 0o600)
    assert np.array_equal(store.Calibration.load().background,data)
    from cryptography.exceptions import InvalidTag
    path=Path(t.path)
    first=path.read_bytes()
    t.save()
    original=path.read_bytes()
    assert first[:12]!=original[:12]
    def reject(exc,fn):
        try:
            fn()
        except exc:
            return
        raise AssertionError("expected rejection")
    path.write_bytes(original[:-1]+bytes([original[-1]^1]))
    reject(InvalidTag, lambda: store.Template.load(t.user,t.finger))
    path.write_bytes(original)
    other=path.with_name("other.npz")
    other.write_bytes(original)
    reject(InvalidTag, lambda: store.Template.load(t.user,"other"))
    other.unlink()
    oldkey=key.read_bytes()
    key.write_bytes(os.urandom(32))
    reject(InvalidTag, lambda: store.Template.load(t.user,t.finger))
    key.unlink()
    reject(FileNotFoundError,t.save)
    assert path.read_bytes()==original
    key.write_bytes(oldkey)
    print("Encryption, permissions, nonce, key and integrity checks passed")
    assert Path(t.path).stat().st_mode&0o777==0o600
    assert Path(t.path).parent.stat().st_mode&0o777==0o700
    assert np.array_equal(store.Template.load(t.user,t.finger).views[0],data)
    store.delete(t.user)
    assert not Path(t.path).exists()
state=SimpleNamespace(failed_prompts=0,lockouts=0,locked_until=0)
with patch.object(d.time,'time',return_value=1000):
    for i in range(6):
        for j in range(d.LOCKOUT_AFTER):
            d.Device._prompt_failed(state)
        assert state.locked_until==1000+min(d.LOCKOUT_MAX,d.LOCKOUT_SECONDS*2**i)
print('Storage round trip and cooldown calculations passed')

from threading import Event
from unittest.mock import Mock
for mode in ('current','cancelled','replaced','disconnect','stop'):
    old=Event()
    device=SimpleNamespace(cancel=old,owner=':1.2',user='test',worker=None,
                           _set=Mock(),claim_token=object())
    device._stop_worker=lambda:d.Device._stop_worker(device)
    device._require_claim=lambda name:d.Device._require_claim(device,name)
    callback=Mock()
    with patch.object(d.GLib,'idle_add') as idle:
        d.Device._queue(device,old,callback,'result')
        if mode=='cancelled': old.set()
        if mode=='replaced': device.cancel=Event()
        if mode=='disconnect': d.Device._name_owner_changed(device,device.owner,device.owner,'')
        if mode=='stop': d.Device.VerifyStop(device,sender=device.owner)
        assert idle.call_args.args[0]() is False
        assert callback.call_count==int(mode=='current')
print('Queued result lifecycle checks passed')
