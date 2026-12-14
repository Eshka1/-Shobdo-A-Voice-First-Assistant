from datetime import datetime

import pytest

from app.services.bangla_datetime import TZ
from app.services.confirmation import ConfirmationService, InMemoryPendingStore, classify_reply
from app.services.intent import interpret
from app.services.voice_service import handle_voice_command

NOW = datetime(2026, 12, 14, 20, 30, tzinfo=TZ)


@pytest.mark.parametrize('text,hour,minute', [
    ('Kalke shokale amake 7tay uthaia dio', 7, 0),
    ('Amr klk xm ase 7tay daika dio sokale', 7, 0),
    ('Kalke morning e 7tay alarm set kore dao', 7, 0),
    ('kal sokal sare 7tay alarm dao', 7, 30),
    ('kal sokal pone 8ta alarm dao', 7, 45),
    ('kal sokal sowa 9tay alarm dao', 9, 15),
    ('কাল সকাল পৌনে আটটায় ডেকে দিও', 7, 45),
    ('Tomorrow morning wake me up at seven am', 7, 0),
])
def test_alarm_times(text, hour, minute):
    out = interpret(text, now=NOW)
    assert out['status'] == 'ok', out
    at = out['remind_at']
    assert (at.day, at.hour, at.minute) == (15, hour, minute)


def test_ambiguous_hour_is_asked():
    assert interpret('Kal 7tay alarm dao', now=NOW)['code'] == 'need_period'


@pytest.mark.parametrize('text,verdict', [
    ('Hae', 'yes'), ('hae dao', 'yes'), ('thik ache', 'yes'), ('accha', 'yes'),
    ('na', 'no'), ('lagbe na', 'no'), ('bad dao', 'no'), ('hae na', 'unclear'),
])
def test_replies(text, verdict):
    assert classify_reply(text) == verdict


def test_offer_then_correction_keeps_date_and_period():
    svc = ConfirmationService(InMemoryPendingStore())
    say = lambda text, **kw: handle_voice_command(svc, 'u1', text, now=NOW, **kw)[0]
    offer = say('Amar kalke exam ase')
    assert offer['code'] == 'offer_reminder' and offer['task'] == 'পরীক্ষা'
    first = say('sokal 7tay ' + offer['day'], task=offer['task'])
    fixed = say('Na sare 6tay', pending_id=first['pending_id'])
    assert fixed['status'] == 'confirm'
    assert fixed['reminder']['remind_at'].startswith('2026-12-15T06:30')
    assert svc.confirm('u1', first['pending_id'], now=NOW)['result'] != 'execute'
