from types import SimpleNamespace
from unittest.mock import patch, Mock
import dbus
from elantouch.daemon import Device, GLib

yes, no = dbus.Boolean(True), dbus.Boolean(False)
allowed = dbus.Struct((yes,no,dbus.Dictionary({},signature='ss')))
cases = {
    'approved': [allowed], 'denied': [(no,no,{})], 'challenge': [(no,yes,{})],
    'malformed': [('yes',no,{})], 'empty': [()], 'timeout': ['timeout',allowed],
    'error': ['error',allowed], 'stale': ['release',allowed],
    'late': [allowed,'timeout','error'], 'offline': [], 'contradiction': [(yes,yes,{})]
}
for action,prompt in [('verify',False),('verify',True),('enroll',False),('enroll',True)]:
    for case, events in cases.items():
        device=SimpleNamespace(bus=Mock(), claim_token=object(), POLKIT_TIMEOUT=2)
        if case=='offline':
            device.bus.get_object.side_effect=dbus.DBusException('offline')
        results=[]
        with patch.object(GLib,'timeout_add') as timer, patch.object(dbus,'Interface') as iface:
            Device._polkit(device,':1.42','net.reactivated.fprint.device.'+action,
                           lambda:results.append(True),lambda:results.append(False),prompt=prompt)
            if events:
                interactive = prompt and action=='enroll'
                assert iface.return_value.CheckAuthorization.call_args.args[3]==int(interactive)
                assert timer.call_args.args[0]==(20000 if interactive else 2000)
                kwargs=iface.return_value.CheckAuthorization.call_args.kwargs
            for event in events:
                if event=='release': device.claim_token=object()
                elif event=='timeout': timer.call_args.args[1]()
                elif event=='error': kwargs['error_handler'](Exception())
                else: kwargs['reply_handler'](event)
            timer.call_args.args[1]()
            assert results==[case in ('approved','late')], (case,results)
print('44 authorization cases passed')
d=Mock(owner=':1.42',user='test',claim_token=object(),bus=Mock(),POLKIT_TIMEOUT=2)
d._polkit=lambda *a,**kw: Device._polkit(d,*a,**kw)
reply,error=Mock(),Mock()
with patch.object(GLib,'timeout_add'),patch.object(dbus,'Interface') as iface:
    Device.EnrollStart(d,'right-index-finger',sender=d.owner,reply=reply,error=error)
    call=iface.return_value.CheckAuthorization.call_args
    assert call.args[3]==1
    Device.EnrollStop(d,sender=d.owner)
    call.kwargs['reply_handler'](allowed)
    error.assert_called_once()
    d._start.assert_not_called()
print('Enrollment cancellation passed')
from elantouch.daemon import FprintError
d._caller.return_value=(1000,'test')
with patch('elantouch.daemon.store.fingers',return_value=['right-index-finger']) as fingers:
    assert Device.ListEnrolledFingers(d,'',sender=d.owner)==['right-index-finger']
    fingers.assert_called_once_with('test')
    try:
        Device.ListEnrolledFingers(d,'other',sender=d.owner)
    except FprintError:
        pass
    else:
        raise AssertionError('cross-account read')
    assert fingers.call_count==1
print('Account isolation passed')
