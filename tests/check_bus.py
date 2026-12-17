"""Use dbus-run-session with a private temporary key, no USB or system bus."""
import os,sys,tempfile,subprocess,time,pathlib,dbus
address=os.environ['DBUS_SESSION_BUS_ADDRESS']
assert address.startswith('unix:path=/tmp/') and os.geteuid()!=0
os.environ['DBUS_SYSTEM_BUS_ADDRESS']=address
from elantouch import daemon as d
bus=dbus.SystemBus()
assert not bus.name_has_owner(d.BUS_NAME)
assert not bus.name_has_owner('org.freedesktop.PolicyKit1')
def error(expected,method,*args):
    try: method(*args,timeout=4)
    except dbus.DBusException as exc:
        assert exc.get_dbus_name()=='net.reactivated.Fprint.Error.'+expected,exc
    else: raise AssertionError(expected)
with tempfile.TemporaryDirectory() as cred:
    os.environ['CREDENTIALS_DIRECTORY']=cred
    pathlib.Path(cred,'elan-key').write_bytes(os.urandom(32))
    proc=subprocess.Popen([sys.executable,'-B','-P','tests/private_service.py'])
    try:
        for _ in range(100):
            if bus.name_has_owner(d.BUS_NAME):break
            assert proc.poll() is None
            time.sleep(.04)
        assert bus.name_has_owner(d.BUS_NAME)
        mgr=dbus.Interface(bus.get_object(d.BUS_NAME,d.MANAGER_PATH),d.MANAGER_IFACE)
        path=mgr.GetDefaultDevice()
        assert list(mgr.GetDevices())==[path]
        def client(b):
            return dbus.Interface(b.get_object(d.BUS_NAME,path),d.DEVICE_IFACE)
        a=client(bus)
        error('NoEnrolledPrints',a.ListEnrolledFingers,'')
        error('ClaimDevice',a.VerifyStart,'any')
        b=dbus.bus.BusConnection(address)
        client(b).Claim('')
        error('AlreadyInUse',a.Claim,'')
        b.close()
        time.sleep(.2)
        a.Claim('')
        error('NoEnrolledPrints',a.VerifyStart,'any')
        error('PermissionDenied',a.EnrollStart,'right-index-finger')
        a.Release()
        error('ClaimDevice',a.EnrollStart,'right-index-finger')
        print('Private D-Bus discovery, claim, disconnect, no enrollment, policy denial and release passed')
    finally:
        proc.terminate()
        proc.wait(timeout=4)
